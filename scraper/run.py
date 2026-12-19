import json
import hashlib
import logging
import os
import re
import sys
import time
import traceback
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlsplit

import requests

from .sources import SOURCES
from .fetchers import FETCHERS, fetch_detail, parse_date
from .classify import (CLASSIFIER_VERSION, TIERS, kind_of, topics_of, desc_topics, tier_of, keep, eligibility,
                       region_of)

log = logging.getLogger("run")
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "docs", "data")
JOBS_PATH = os.path.join(DATA_DIR, "jobs.json")
STATUS_PATH = os.path.join(DATA_DIR, "status.json")
OFFTOPIC_PATH = os.path.join(DATA_DIR, "offtopic.json")   # ids judged irrelevant, so they aren't re-downloaded
PROFILE = "formal-methods+genai"   # data written for another goal is ignored instead of being merged

MAX_DETAILS_PER_SOURCE = int(os.environ.get("MAX_DETAILS", "80"))
DETAIL_WORKERS = 8
_dead_hosts = set()   # hosts that don't accept connections: one timeout is enough


def _id(url):
    return hashlib.sha1(url.encode()).hexdigest()[:12]


def _load(path):
    """Previous output file, or {} if missing / unreadable / produced for another profile."""
    try:
        with open(path) as f:
            data = json.load(f)
        return data if data.get("profile") == PROFILE else {}
    except (OSError, ValueError, AttributeError):
        return {}


def _run_source(cfg):
    """Fetch one source and apply the title-level filter. Returns (status, [(job, raw)])."""
    t0 = time.time()
    status = {"company": cfg["company"], "group": cfg["group"], "type": cfg["type"],
              "ok": False, "raw": 0, "kept": 0, "note": "", "error": ""}
    out = []
    try:
        raw, note = FETCHERS[cfg["type"]](cfg)
        status["note"] = note
        status["raw"] = len(raw)
        seen = set()
        for r in raw:
            if not r.get("url") or not r.get("title") or r["url"] in seen:
                continue
            kind = kind_of(r["title"], r.get("kind_hint") or cfg.get("kind_hint"))
            if not kind:
                continue
            seen.add(r["url"])
            if cfg.get("assume") and re.search(cfg.get("assume_title", ""), r["title"]):
                r["_assume"] = cfg["assume"]
            company = cfg["company"]
            if r.get("company_override"):
                company = f"{cfg['company']} · {r['company_override']}"
            out.append(({
                "id": _id(r["url"]),
                "company": company,
                "group": cfg["group"],
                "title": r["title"][:220],
                "location": (r.get("location") or cfg.get("default_location") or "")[:140],
                "url": r["url"],
                "posted": parse_date(r.get("posted")),
                "kind": kind,
                "tags": topics_of(r["title"]),
                "via": cfg["type"],
            }, r))
        status["ok"] = True
    except Exception as e:  # noqa: BLE001
        status["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        log.warning("%s failed: %s", cfg["company"], status["error"])
        log.debug(traceback.format_exc())
    status["seconds"] = round(time.time() - t0, 1)
    return status, out


_VAGUE_LOC = re.compile(r"^\s*(\d+ locations?|multiple (cities|locations)|in-office|various)?\s*$", re.I)


def _enrich(job, raw, prev):
    """Description-based fields: eligibility, extra topics, better location and posting date."""
    p = prev.get(job["id"])
    if p:
        # keep the earliest known posting date and the most precise location
        job["posted"] = parse_date(p.get("posted")) or job["posted"]
        if _VAGUE_LOC.match(job["location"] or "") and p.get("location") and not _VAGUE_LOC.match(p["location"]):
            job["location"] = p["location"]
    if p and p.get("v") == CLASSIFIER_VERSION and p.get("elig_why") != "description not available":
        for k in ("elig", "elig_why", "dtags", "tier", "desc_len"):
            job[k] = p.get(k)
        return job, False
    desc = raw.get("desc") or ""
    fetched = False
    if len(desc) < 200 and raw.get("_allow_fetch") and urlsplit(job["url"]).netloc not in _dead_hosts:
        try:
            d = fetch_detail(raw)
            desc = d["desc"] or desc
            if d["location"] and (_VAGUE_LOC.match(job["location"] or "") or len(d["location"]) > len(job["location"])):
                job["location"] = d["location"][:140]
            job["posted"] = job["posted"] or d["posted"]
            fetched = True
        except Exception as e:  # noqa: BLE001
            if isinstance(e, requests.ConnectTimeout):
                _dead_hosts.add(urlsplit(job["url"]).netloc)
            log.info("detail failed for %s: %s", job["url"], e)
    desc = f"{desc} {raw.get('about') or ''}".strip()   # what a curated board says about the posting
    job["elig"], job["elig_why"] = eligibility(job["kind"], job["title"], desc)
    job["elig_why"] = (job["elig_why"] or "")[:200]
    job["dtags"] = desc_topics(desc, job["tags"], curated="about" in raw)
    if job["kind"] != "team":
        job["dtags"] += [t for t in raw.get("_assume", []) if t not in job["tags"] + job["dtags"]]
    job["tier"] = tier_of(job["tags"], job["dtags"])
    job["desc_len"] = len(desc)
    return job, fetched


def _drop_board_copies(jobs, boards):
    """Remove from the community boards what we already have from the company's own site under another URL."""
    def words(t):
        return " ".join(re.findall(r"\w+", t.lower()))
    direct = [(words(j["company"]), words(j["title"])) for j in jobs.values() if j["company"].split(" · ")[0] not in boards]
    for jid, j in list(jobs.items()):
        board, _, company = j["company"].partition(" · ")
        first = (words(company).split() or [""])[0]
        if board in boards and first and any(first in c.split() and t == words(j["title"]) for c, t in direct):
            del jobs[jid]


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    os.makedirs(DATA_DIR, exist_ok=True)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    prev_file = _load(JOBS_PATH)
    prev = {j["id"]: j for j in prev_file.get("jobs", [])}
    # first day of tracking: postings without a publication date seen that day have an unknown age
    started = prev_file.get("started") or today
    off_file = _load(OFFTOPIC_PATH)
    offtopic = off_file.get("ids", {}) if off_file.get("v") == CLASSIFIER_VERSION else {}

    only = os.environ.get("ONLY")  # comma-separated company names, for debugging
    sources = [s for s in SOURCES if not only or s["company"] in only.split(",")]
    cfg_by_name = {s["company"]: s for s in sources}

    statuses, pairs = [], []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(_run_source, s): s for s in sources}
        for fut in as_completed(futs):
            status, out = fut.result()
            statuses.append(status)
            # cap the number of description downloads per source (cached ones don't count)
            budget = cfg_by_name[status["company"]].get("max_details", MAX_DETAILS_PER_SOURCE)
            for job, raw in sorted(out, key=lambda jr: jr[0]["kind"] == "team"):   # internships first
                if job["id"] in offtopic:
                    offtopic[job["id"]] = today
                    continue
                cached = job["id"] in prev and prev[job["id"]].get("v") == CLASSIFIER_VERSION
                raw["_allow_fetch"] = (not cached) and budget > 0
                if raw["_allow_fetch"] and len(raw.get("desc") or "") < 200:
                    budget -= 1
                pairs.append((job, raw))

    log.info("enriching %d postings", len(pairs))
    all_jobs, n_fetched = {}, 0
    with ThreadPoolExecutor(max_workers=DETAIL_WORKERS) as ex:
        for job, fetched in ex.map(lambda jr: _enrich(jr[0], jr[1], prev), pairs):
            n_fetched += fetched
            cfg = cfg_by_name.get(job["company"].split(" · ")[0], {})
            if not keep(job["kind"], job["tier"], job["title"]):
                if job.get("desc_len"):   # judged with its description: no need to look again
                    offtopic[job["id"]] = today
                continue
            job["region"], job["country"] = region_of(job["location"])
            if not job["region"] and cfg.get("default_region"):
                job["region"] = cfg["default_region"]
            p = prev.get(job["id"])
            job["first_seen"] = p["first_seen"] if p else today
            job["last_seen"] = today
            job["v"] = CLASSIFIER_VERSION
            other = all_jobs.get(job["id"])
            if other and cfg.get("group") == "board":
                continue   # already there from the company's own site
            all_jobs[job["id"]] = job
    log.info("descriptions downloaded: %d", n_fetched)

    _drop_board_copies(all_jobs, {s["company"] for s in sources if s["group"] == "board"})

    for s in statuses:
        s["kept"] = sum(1 for j in all_jobs.values() if j["company"].split(" · ")[0] == s["company"])

    # Keep postings from sources that FAILED today (don't drop data because of a transient error).
    failed = {s["company"] for s in statuses if not s["ok"]}
    for jid, j in prev.items():
        if j["company"].split(" · ")[0] in failed and jid not in all_jobs:
            all_jobs[jid] = j

    statuses.sort(key=lambda s: (s["ok"], s["company"]))
    jobs_list = sorted(all_jobs.values(), key=lambda j: (TIERS.index(j["tier"]), j["company"], j["title"]))

    with open(JOBS_PATH, "w") as f:
        json.dump({"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "profile": PROFILE, "started": started,
                   "count": len(jobs_list), "jobs": jobs_list}, f, indent=1, ensure_ascii=False)
    # forget off-topic ids not seen for 30 days
    cutoff = datetime.fromtimestamp(time.time() - 30 * 86400, timezone.utc).strftime("%Y-%m-%d")
    with open(OFFTOPIC_PATH, "w") as f:
        json.dump({"profile": PROFILE, "v": CLASSIFIER_VERSION,
                   "ids": {k: v for k, v in offtopic.items() if v >= cutoff}}, f)
    with open(STATUS_PATH, "w") as f:
        json.dump({"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "sources": statuses}, f, indent=1, ensure_ascii=False)

    ok = sum(1 for s in statuses if s["ok"])
    print(f"\n=== {ok}/{len(statuses)} sources ok, {len(jobs_list)} postings ===")
    for s in statuses:
        flag = "OK " if s["ok"] else "ERR"
        print(f"{flag} {s['company']:<34} {s['type']:<14} raw={s['raw']:<5} kept={s['kept']:<4} {s['note']} {s['error']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

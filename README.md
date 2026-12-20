# Formal methods × generative models — internship tracker

Fetches internships every morning from ~50 companies, labs and community boards, and publishes them as a filterable
table on GitHub Pages. It looks for teams that use **formal methods together with generative models**: LLMs that write
proofs, verified code generation, formal feedback in the training loop. **Formal methods applied to security and
cryptography** are tracked as a second category. It is written for somebody who is
**currently a PhD student**.

## What it shows

- **Fit**, best first:
  - `★ formal + AI` (`match`): formal methods and generative models / ML in the same posting
  - `formal + security` (`security`): formal methods applied to security or cryptography. A `match` that is also about
    security is listed under both
  - `formal`: formal methods only
  - `reasoning`: LLMs for code or maths, reinforcement learning, reward models
  - `genai`: any other internship on generative models (hidden by default)
  - `hardware`: verification of chip designs (hidden by default)
- **Position**: internship · fellowship / residency · *job*. Jobs are kept only when they are a full match on formal
  methods + AI or security, and are hidden by default: they tell which teams exist and are worth an email.
  PhD positions, postdocs and apprenticeships are dropped.
- **PhD student?**: `yes` / `enrolled` / `no` (bachelor or master only) / `unclear`, with the matched phrase on hover.
- **hide** at the end of a row removes a posting from the list; *Show hidden / Hide hidden* brings the hidden ones back,
  greyed out, with an *unhide* button. The list is kept in the browser (`localStorage`), not shared between devices.

## How it works

```
GitHub Actions (cron) -> python -m scraper -> docs/data/*.json -> git commit -> GitHub Pages
```

- `scraper/sources.py` — where to look, and with which backend.
- `scraper/fetchers.py` — one fetcher per backend (Greenhouse, Lever, Ashby, Workable, Amazon, Google, IBM, generic
  `link_scan`, the FVjobs and IACR boards, Discourse forums), plus `fetch_detail()` for descriptions.
- `scraper/classify.py` — keyword rules for position, topics, fit, eligibility and region.
- `scraper/run.py` — runs the sources in parallel, classifies, drops what is off topic, removes duplicates between
  boards and company sites, and keeps old postings from sources that failed today.

[FVjobs](https://github.com/typetheoryforall/FVjobs), a curated formal-verification job board, releases its data under CC0.

## Known limitations

- Rules are keyword based: expect some wrong labels and always open the posting.
- Workday career sites (NVIDIA, Intel, Thales...) answer bots with a captcha, so they are not scraped. Their
  formal-methods postings usually arrive through FVjobs; the others are in *Check by hand*.
- For AI labs an internship is assumed to be about generative models even when the text doesn't say so (`assume`).

## Run locally

```
pip install -r requirements.txt
python -m scraper
python -m unittest tests.test_classify
ONLY="Mistral AI,FVjobs" python -m scraper   # a subset, for debugging: overwrites docs/data with only these
```

## Customising

- **Add a company**: append an entry to `scraper/sources.py`.
- **Change keywords**: edit the pattern lists in `classify.py` and bump `CLASSIFIER_VERSION`, otherwise postings already
  seen keep their old labels.

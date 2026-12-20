"""Sources: teams working on formal methods and / or generative models that take interns.

group:   prover | ailab | sec | fm | big | research | board
type:    one of scraper.fetchers.FETCHERS
Optional per-source keys:
  default_location / default_region   used when the posting has no location
  max_details     cap on description downloads per run (default 80)
  max_age_days    (forums) ignore older threads
  assume          topics given to every internship / fellowship of the source, for places where they are
                  implied and the text doesn't spell them out ("Expression of interest: 2027 internships")
  assume_title    regex: restrict "assume" to these titles
Fields like slug / site / host accept a list of candidates; the first working one is used.

Every posting goes through classify.tier_of(): what has nothing to do with formal methods or
generative models is dropped, so no per-source topic filter is needed.

Workday career sites (NVIDIA, Intel ...) now answer bots with a captcha, so they are not
listed here: their formal-methods postings still arrive through FVjobs.
"""


def _s(company, group, type_, slug, **kw):
    return {"company": company, "group": group, "type": type_, "slug": [slug], **kw}


SOURCES = [
    # ------------------------------------------------- AI for proofs / verified code
    _s("Axiom Math", "prover", "ashby", "axiommath", assume=["formal", "genai"]),
    _s("Harmonic", "prover", "ashby", "harmonic", assume=["formal", "genai"]),
    _s("Code Metal", "prover", "ashby", "code-metal", assume=["formal", "genai"]),
    _s("Logical Intelligence", "prover", "greenhouse", "logicalintelligence", assume=["formal", "genai"]),
    _s("Normal Computing", "prover", "ashby", "normalcomputing", assume=["genai"]),
    _s("&Truth", "prover", "ashby", "andtruth", assume=["formal", "genai"]),
    _s("Atalanta", "prover", "ashby", "atalanta", assume=["formal", "genai"]),
    _s("Axiomatic AI", "prover", "greenhouse", "axiomaticai", assume=["formal", "genai"]),
    {"company": "Theorem", "group": "prover", "type": "link_scan", "default_location": "San Francisco, USA",
     "url": "https://theorem.dev/careers/", "href": r"prefill_Applying", "keep_query": True,
     "assume": ["formal", "genai"]},

    # ------------------------------------------------- AI labs (LLM training, reasoning, code, safety)
    _s("Mistral AI", "ailab", "ashby", "mistral.ai", assume=["genai"]),
    _s("Anthropic", "ailab", "greenhouse", "anthropic", assume=["genai"]),
    _s("OpenAI", "ailab", "ashby", "openai", assume=["genai"]),
    _s("Cohere", "ailab", "ashby", "cohere", assume=["genai"]),
    _s("H Company", "ailab", "ashby", "hcompany", assume=["genai"]),
    _s("poolside", "ailab", "ashby", "poolside", assume=["genai"]),
    _s("Reflection AI", "ailab", "ashby", "reflectionai", assume=["genai"]),
    _s("Cognition", "ailab", "ashby", "cognition", assume=["genai"]),
    _s("Prime Intellect", "ailab", "ashby", "primeintellect", assume=["genai"]),
    _s("Thinking Machines", "ailab", "ashby", "thinkingmachines", assume=["genai"]),
    _s("Together AI", "ailab", "greenhouse", "togetherai", assume=["genai"]),
    _s("Perplexity", "ailab", "ashby", "perplexity", assume=["genai"]),
    _s("Scale AI", "ailab", "greenhouse", "scaleai", assume=["genai"]),
    _s("Hugging Face", "ailab", "workable", "huggingface", assume=["genai"]),
    _s("LawZero", "ailab", "greenhouse", "lawzero", assume=["genai"]),
    _s("Goodfire", "ailab", "greenhouse", "goodfire", assume=["genai"]),
    _s("Redwood Research", "ailab", "ashby", "redwoodresearch", assume=["genai"]),
    _s("Apollo Research", "ailab", "lever", "apolloresearch", assume=["genai"]),
    _s("FAR.AI", "ailab", "lever", "far-ai", assume=["genai"]),
    _s("METR", "ailab", "lever", "metr", assume=["genai"]),
    _s("UK AI Security Institute", "ailab", "greenhouse", "aisi", assume=["genai"]),
    _s("Haize Labs", "ailab", "greenhouse", "haizelabs", assume=["genai"]),
    _s("Elicit", "ailab", "ashby", "elicit", assume=["genai"]),
    _s("Imbue", "ailab", "greenhouse", "imbue", assume=["genai"]),

    # ------------------------------------------------- Security / cryptography with formal methods
    _s("Galois", "sec", "workable", "galois"),
    _s("Trail of Bits", "sec", "workable", "trailofbits"),
    _s("Cantina", "sec", "ashby", "cantina"),
    _s("CertiK", "sec", "lever", "certik"),
    _s("PQShield", "sec", "greenhouse", "pqshield"),
    _s("SandboxAQ", "sec", "ashby", "sandboxaq"),
    _s("Ledger", "sec", "ashby", "ledger"),
    {"company": "Certora", "group": "sec", "type": "link_scan", "url": "https://careers.certora.com/jobs",
     "href": r"/jobs/\d+-"},
    {"company": "Veridise", "group": "sec", "type": "link_scan", "url": "https://veridise.com/careers/",
     "href": r"/careers/[a-z0-9-]+/?$"},

    # ------------------------------------------------- Formal methods / program analysis companies
    _s("Jane Street", "fm", "greenhouse", "janestreet"),
    _s("Semgrep", "fm", "ashby", "semgrep"),
    _s("Antithesis", "fm", "ashby", "antithesis"),
    _s("SonarSource", "fm", "lever", "sonarsource"),
    _s("JetBrains", "fm", "greenhouse", "jetbrains"),

    # ------------------------------------------------- Big tech
    {"company": "Amazon / AWS", "group": "big", "type": "amazon",
     "queries": ["automated reasoning intern", "formal verification intern", "applied scientist internship",
                 "automated reasoning generative AI"], "sort": "relevant", "max_pages": 1},
    {"company": "Google / DeepMind", "group": "big", "type": "google", "max_pages": 2,
     "assume": ["genai"], "assume_title": r"(?i)student researcher|research intern",
     "queries": ["student researcher", "research intern", "formal verification", "theorem proving", "program synthesis"]},
    {"company": "IBM", "group": "big", "type": "ibm", "queries": ["research intern", "formal verification"]},
    {"company": "Microsoft Research", "group": "big", "type": "link_scan",
     "url": "https://www.microsoft.com/en-us/research/careers/open-positions/",
     "href": r"careers\.microsoft\.com/careers/job/\d+"},

    # ------------------------------------------------- Research institutes
    {"company": "Inria", "group": "research", "type": "link_scan", "default_region": "europe",
     "default_location": "France", "url": "https://jobs.inria.fr/public/classic/en/offres", "href": r"/offres/\d{4}-\d+"},
    {"company": "CEA", "group": "research", "type": "link_scan", "default_region": "europe", "default_location": "France",
     "url": "https://www.emploi.cea.fr/offre-de-emploi/liste-offres.aspx?keywords={q}&mode=list",
     "href": r"/offre-de-emploi/emploi-.*_\d+\.aspx", "queries": ["formelle", "formal", "LLM", "Frama-C", "stage preuve", "cryptographie", "vulnérabilités"]},
    {"company": "IMDEA Software", "group": "research", "type": "link_scan", "default_location": "Madrid, Spain",
     "url": "https://software.imdea.org/careers/", "href": r"^https://software\.imdea\.org/careers/\d{4}-"},
    {"company": "CISPA", "group": "research", "type": "link_scan", "default_location": "Saarbrücken, Germany",
     "url": "https://career.cispa.de/jobs", "href": r"/jobs/(?!page)[a-z0-9-]+-\d+$"},

    # ------------------------------------------------- Community boards
    # Curated formal-verification job board, data released under CC0: https://github.com/typetheoryforall/FVjobs
    {"company": "FVjobs", "group": "board", "type": "fvjobs", "url": "https://jobs.typetheoryforall.com/jobs.json"},
    {"company": "IACR Jobs", "group": "board", "type": "iacr", "url": "https://www.iacr.org/jobs/",
     "assume": ["security"]},
    {"company": "Rocq Discourse", "group": "board", "type": "discourse", "host": "discourse.rocq-prover.org",
     "tag": "jobs", "max_age_days": 270},
]

"""Keyword-based classification.

The goal is to find internships in teams that combine FORMAL METHODS with GENERATIVE MODELS
(proof-producing LLMs, verified code generation, formal feedback in RL training...), for somebody
who is currently doing a PhD. Formal methods applied to SECURITY / CRYPTOGRAPHY are tracked as a second goal.
Four questions are answered for every posting:

1. kind        - internship | fellowship | team (a regular job: shows that the team exists) | None (dropped)
2. topics      - formal / security / genai / reasoning / pl / ml / hardware
3. tier        - how close it is to the goal: match | security | formal | reasoning | genai | hardware | None (dropped)
4. eligibility - can a PhD student apply?  "phd" | "students" | "no" | "unknown"

Topics come from the title (tags) or the description only (dtags). Rules are keyword hints: the
phrase behind an eligibility label is stored next to it, so it can be checked by hand.
"""
import re

CLASSIFIER_VERSION = 7   # bump to force re-classification of cached postings


def _rx(patterns):
    return re.compile("|".join(f"(?:{p})" for p in patterns), re.I)


# ---------------------------------------------------------------------------
# 1. Kind of position
# ---------------------------------------------------------------------------

INTERNSHIP = _rx([
    r"\bintern(ship|ships|s)?\b", r"\bco-?op\b", r"\bstudent researcher", r"\bresearch student\b",
    r"\bsummer (research|school project|associate)", r"\bstagiaire\b", r"\bstages?\b", r"\btirocin", r"\bstagista\b",
    r"\bpraktik(um|ant)", r"\bpr[aá]cticas\b", r"\bplacement\b", r"\bvisiting (phd|ph\.d|doctoral|student|researcher)",
])
FELLOWSHIP = _rx([
    r"\bresiden(t|ts|cy)\b", r"\bfellows?\b", r"\bfellowship", r"\bscholars? program", r"\bmentorship\b",
])
# "Research Fellow", "Postdoctoral Fellow"... are jobs for people who already have a PhD.
NOT_FELLOWSHIP = _rx([
    r"post-?doc", r"\b(finance|legal|medical|policy|economics|journalism|sales|teaching|senior|principal|distinguished)\b",
    r"\bhuman frontier\b", r"\bverification fellow",
])
# Never relevant, whatever the rest of the title says.
EXCLUDE = _rx([
    r"post-?doc", r"\bprofessor", r"\blecturer\b", r"\btenure", r"\bfaculty\b", r"\bhigh school\b", r"\bschüler",
    r"\bph\.?\s?d\.? (position|studentship|scholarship|thesis|offer|project|programme|program)", r"\bdoctorant", r"\bcifre\b",
    r"^(fully[- ]funded )?ph\.?\s?d\.? (students?|researchers?)\b(?!.*\bintern)",
    r"\bmba\b", r"\bapprenti", r"\balternan(ce|t)\b", r"\bwerkstudent", r"\bworking student",
    r"\b(sales|marketing|recruiter|recruiting (lead|manager|coordinator|operations|and)|talent (partner|lead|sourcer|success)|legal|finance|financial|accounting|payable|purchase|payroll|hr|"
    r"human resources|communications?|content|design intern|product design\w*|event|account executive|"
    r"customer|partnerships?|business development|supply chain|mechanical|mechatronics|electrical)\b",
])
TEAM_EXCLUDE = _rx([r"\bmanager\b", r"\bdirector\b", r"\bhead of\b", r"\bvp\b", r"\bvice president\b", r"\bchief\b"])


def kind_of(title: str, hint: str | None = None) -> str | None:
    """Kind of position, or None when the posting can be dropped from its title alone.

    "team" postings are kept only if they turn out to be a "match" or "security" (see keep())."""
    t = title or ""
    if EXCLUDE.search(t):
        return None
    if hint == "internship" or INTERNSHIP.search(t):
        return "internship"
    if hint == "fellowship" or (FELLOWSHIP.search(t) and not NOT_FELLOWSHIP.search(t)):
        return "fellowship"
    return None if TEAM_EXCLUDE.search(t) else "team"


# ---------------------------------------------------------------------------
# 2. Topics
# ---------------------------------------------------------------------------

# Tools and fields that are formal methods AND security at the same time.
_FORMAL_SECURITY = [
    r"(?-i:\b(ProVerif|Tamarin|CryptoVerif|EasyCrypt|SSProve|Squirrel prover|Jasmin|Binsec|BINSEC|hax)\b)", r"(?-i:\bHACL\*?)",
    r"computer-aided crypto\w+", r"high-assurance crypto\w+", r"verified crypto\w+", r"(security )?protocol verification",
]
_FORMAL = _FORMAL_SECURITY + [
    r"formal(ly)? (methods?|verif\w+|proofs?|reasoning|semantics|specifications?|guarantees?|math\w*|logic|languages? and)",
    r"formally (prov\w+|specif\w+)", r"\bformali[sz](ation|ing) (of )?(math\w*|proofs?)", r"\bauto-?formali[sz]ation",
    r"theorem[- ]prov\w+", r"proof (assistants?|engineer\w*|search|synthesis|automation|checkers?)",
    r"automated (reasoning|theorem|deduction)", r"(?-i:\bLean\s?4?\b)(?! (manufactur|six|start|process|team|management|operation|principle|thinking|certif))",
    r"(?-i:\b(Coq|Rocq|Isabelle|Dafny|Verus|Agda|Idris|TLA\+|Why3|Viper|Creusot|Aeneas|Frama-C|HOL4?|ACL2|Kani|CBMC)\b)",
    r"(?-i:\bF\*)", r"\bmathlib\b", r"\b(?-i:SMT)\b(?! (line|assembly|machine|process|component|manufactur))", r"\b(?-i:SAT) solv\w+",
    r"model[- ]check\w+", r"(program|software|compiler|code|deductive|semantic) verification", r"verified (code|software|compil\w+|systems?)",
    r"refinement types?", r"dependent types?", r"separation logic", r"symbolic execution", r"abstract interpretation",
    r"m[ée]thodes formelles", r"v[ée]rification formelle", r"preuve(s)? (formelles?|de programmes?)", r"assistants? de preuve",
    r"metodi formali", r"verifica formale",
]
_SECURITY = _FORMAL_SECURITY + [
    r"cryptograph\w*", r"\bcryptolog\w+", r"cryptanaly\w+", r"post-?quantum", r"zero-?knowledge", r"\bzk-?(vms?|snarks?|circuits?|proofs?)\b",
    r"multi-?party computation", r"homomorphic encryption", r"(security|cryptographic) (protocols?|propert\w+|proofs?)",
    r"cyber-?s[ée]curit\w+", r"(software|system|hardware|embedded|application|web3|blockchain|binary|memory|protocol) security",
    r"security (research\w*|engineer\w*|audit\w*|analysis|vulnerabilit\w+)", r"vulnerabilit(y|ies)\b", r"\bexploits?\b", r"malware",
    r"side[- ]channels?", r"constant[- ]time", r"\bspectre\b", r"fault injection", r"information[- ]flow", r"non-?interference", r"memory safety",
    r"smart contracts?", r"reverse engineering", r"trusted execution", r"secure (compil\w+|enclaves?|boot|hardware|messaging)",
    r"cryptographie", r"s[ée]curit[ée] (informatique|logicielle|num[ée]rique|des (syst[èe]mes d.information|logiciels))", r"canaux (auxiliaires|cach[ée]s)", r"vuln[ée]rabilit[ée]s?", r"crittografia", r"sicurezza informatica",
]
# Enough in a title, too common in a description ("security clearance", "social security").
# Not the French "sécurité" or the Italian "sicurezza" alone: in railways and avionics they mean safety.
_SECURITY_TITLE = _rx([r"\bsecurity\b", r"\bcrypto\b"])
_GENAI = [
    r"\bllms?\b", r"language models?", r"mod[èe]les? de langage", r"generative (ai|models?)", r"\bgenai\b", r"\bgen ai\b",
    r"foundation models?", r"\bfrontier (ai|models?)", r"agentic", r"\bai (coding )?agents?\b", r"\bpost-?training\b", r"\bpre-?training\b",
    r"diffusion models?", r"transformers?\b", r"\brlhf\b", r"\bia g[ée]n[ée]rative",
]
# Work on LLMs that is a neighbour of formal methods: verifiable rewards, code, maths.
_REASONING = [
    r"program synthesis", r"code (generation|models?|synthesis|llms?)", r"(ai|llms?) for (code|math\w*|software engineering)",
    r"neuro-?symbolic", r"mathematical reasoning", r"\bai4?math\b", r"ai for math\w*", r"verifiable (rewards?|reasoning|ai)",
    r"reward (models?|modell?ing|functions?)", r"reinforcement learning", r"\brl environments?", r"coding agents?",
    r"scalable oversight", r"\bguaranteed[- ]safe", r"reasoning models?",
]
_PL = [
    r"compilers?\b", r"programming languages?", r"static analysis", r"program analysis", r"type systems?", r"\bllvm\b", r"\bmlir\b",
    r"\bfuzzing\b", r"decompil\w+", r"binary analysis", r"(?-i:\bRust\b)", r"\bocaml\b",
]
_ML = [
    r"machine learning", r"deep learning", r"\bml\b", r"\bai\b", r"artificial intelligence", r"neural", r"\bnlp\b",
    r"intelligence artificielle", r"(?-i:\bIA\b)", r"applied scien(ce|tist)",
]
# "Formal verification" also is a routine job in chip design, a different world from proofs about software.
_HARDWARE = [
    r"\brtl\b", r"system ?verilog", r"\bverilog\b", r"\bvhdl\b", r"\buvm\b", r"jasper ?gold", r"\bvc formal\b", r"\basics?\b",
    r"\bsocs?\b", r"\bfpga\b", r"silicon", r"design verification", r"tape-?out", r"\beda\b", r"hardware (ip|design|verification)",
]
_PATTERNS = {"formal": _FORMAL, "security": _SECURITY, "genai": _GENAI, "reasoning": _REASONING, "pl": _PL, "ml": _ML, "hardware": _HARDWARE}
TOPICS = list(_PATTERNS)
_TOPIC_RX = {k: _rx(v) for k, v in _PATTERNS.items()}
# Different terms needed in a description: a single one is usually boilerplate ("automated reasoning" in
# the list of skills of every Amazon internship, "LLM" in every company blurb).
_DESC_MIN = {"formal": 2, "security": 2, "genai": 2, "reasoning": 1, "pl": 2, "ml": 2, "hardware": 2}


def topics_of(title: str) -> list[str]:
    return [t for t in TOPICS if _TOPIC_RX[t].search(title or "")
            or (t == "security" and _SECURITY_TITLE.search(title or ""))]


def desc_topics(desc: str, already: list[str], curated: bool = False) -> list[str]:
    """Topics found only in the description. curated: the posting comes from a formal-methods board,
    so one formal-methods term is enough."""
    return [t for t in TOPICS if t not in already
            and len({m.group().lower().rstrip("s") for m in _TOPIC_RX[t].finditer(desc or "")}) >= (1 if curated and t == "formal" else _DESC_MIN[t])]


# ---------------------------------------------------------------------------
# 3. Tier: how close is it to "formal methods + generative models" (or to "formal methods + security")?
# ---------------------------------------------------------------------------

TIERS = ["match", "security", "formal", "reasoning", "genai", "hardware"]   # best first


def tier_of(tags: list[str], dtags: list[str] | None = None) -> str | None:
    t = set(tags) | set(dtags or [])
    ai = t & {"genai", "reasoning", "ml"}
    if "formal" in t:
        if "hardware" in t and "genai" not in t and "security" not in tags:
            return "hardware"
        # with AI and security it is a match; the page lists it under both
        return "match" if ai else "security" if "security" in t else "formal"
    if "hardware" in t:
        return None
    if "reasoning" in t and t & {"genai", "ml"}:
        return "reasoning"
    if "genai" in t:
        return "genai"
    return None


_RESEARCHY = _rx([r"research", r"scientist", r"technical staff", r"open application", r"mathematic"])


def keep(kind: str, tier: str | None, title: str = "") -> bool:
    """Regular jobs are only useful to discover teams doing exactly this: keep the matches (AI or security) whose
    title is about formal methods or research, not every job of a company that mentions them."""
    if kind != "team":
        return tier is not None
    tags = topics_of(title)
    return tier in ("match", "security") and "hardware" not in tags and ("formal" in tags or bool(_RESEARCHY.search(title)))


# ---------------------------------------------------------------------------
# 4. Eligibility for a current PhD student
# ---------------------------------------------------------------------------

_PHD = r"(ph\.?\s?d\.?s?|doctoral|doctorate|doctorat)"
PHD_OK = _rx([
    rf"(enrolled|enrolment|enrollment|pursuing|studying|registered|working)\b[^.;]{{0,90}}\b{_PHD}",
    rf"\b{_PHD}\W{{0,3}}\s?(students?|candidates?|interns?|internships?)\b",
    rf"(internships?|interns?|stage|researcher)\b[^.;]{{0,40}}\b{_PHD}", rf"current(ly)?\b[^.;]{{0,30}}\b{_PHD}",
    r"graduate students?\b", r"doctorant(e)?s?\b", r"dottorand",
])
NOT_PHD = _rx([
    r"\bbs ?/? ?ms\b", r"\bundergrad(uate)?s? (student|intern|only)", r"\b(bachelor|master)'?s? (student|intern)", r"\bmasters?\b(?=[^\w]*(intern|student|amazon))",
    r"stage de (m1|m2|master|l3|licence|fin d'[ée]tudes)", r"\bm2 internship", r"master'?s? thesis", r"\bmaster internship",
    r"penultimate[- ]year", r"\bnew grad",
])
ENROLLED = _rx([
    r"currently (enrolled|pursuing|studying|attending)", r"(must|should) be (currently )?(enrolled|a student)", r"enrolled (in|at)\b",
    r"returning to (school|university|your (studies|degree|program))", r"convention de stage", r"student status", r"current student",
])


def _snippet(m, text):
    a, b = max(0, m.start() - 50), min(len(text), m.end() + 50)
    return re.sub(r"\s+", " ", text[a:b]).strip()


def eligibility(kind: str, title: str, desc: str) -> tuple[str, str]:
    """Return (eligibility, reason). The title wins over the description."""
    if kind == "team":
        return "unknown", "regular job: ask the team about internships"
    title, desc = title or "", desc or ""
    for label, rx, text in (("phd", PHD_OK, title), ("no", NOT_PHD, title), ("phd", PHD_OK, desc),
                            ("no", NOT_PHD, desc), ("students", ENROLLED, desc)):
        m = rx.search(text)
        if m:
            return label, _snippet(m, text)
    return "unknown", "" if desc else "description not available"


# ---------------------------------------------------------------------------
# 5. Region (for the location filter)
# ---------------------------------------------------------------------------

COUNTRIES = {
    "Italy": r"\bital(y|ia)\b|milan|milano|rome\b|roma\b|turin|torino|bologna|pisa|naples|napoli|genova|genoa|padova|"
             r"trento|florence|firenze|ispra|catania|bari\b|cagliari",
    "France": r"\bfrance\b|paris|lyon|grenoble|sophia|rennes|lille|nantes|toulouse|marseille|\bnice\b|bordeaux|saclay|"
              r"palaiseau|montpellier|strasbourg|biot|lannion|massy|v[ée]lizy|nancy|m[ée]aulte|saint[- ]nazaire|"
              r"[ée]lancourt|brest\b|blagnac|cannes|marignane|valence|limours|gennevilliers|sophia|\bfra\b",
    "Belgium": r"belgi|brussel|bruxelles|leuven|ghent|gent\b|antwerp|li[eè]ge|louvain|mechelen|geel",
    "Netherlands": r"netherlands|nederland|holland|amsterdam|eindhoven|delft|rotterdam|utrecht|the hague|den haag|"
                   r"leiden|groningen|enschede|petten|nijmegen|hengelo|veldhoven|\bnld\b",
    "Portugal": r"portugal|lisbon|lisboa|porto\b|braga|coimbra|aveiro",
    "Spain": r"spain|espa[ñn]a|madrid|barcelona|valencia|seville|sevilla|bilbao|malaga|m[aá]laga",
    "Germany": r"german|deutschland|berlin|munich|m[üu]nchen|hamburg|frankfurt|stuttgart|cologne|k[öo]ln|"
               r"darmstadt|karlsruhe|dresden|aachen|n[üu]rnberg|nuremberg|d[üu]sseldorf|bonn|hannover|gerlingen|"
               r"renningen|reutlingen|ludwigsburg|bremen|ottobrunn|manching|immenstaad|\bdeu\b",
    "Switzerland": r"switzerland|schweiz|suisse|zurich|z[üu]rich|geneva|gen[eè]ve|lausanne|basel|bern\b",
    "Austria": r"austria|[öo]sterreich|vienna|wien|graz|linz|innsbruck",
    "Ireland": r"ireland|dublin|cork|galway|limerick",
    "United Kingdom": r"united kingdom|\buk\b|england|scotland|wales|london|cambridge, uk|oxford|manchester|edinburgh|"
                      r"bristol|glasgow|reading|belfast|crawley|cheadle|broughton|templecombe|filton|stevenage|"
                      r"portsmouth|basingstoke|guildford|bracknell|newport|stockport|swindon|\bgbr\b",
    "Nordics": r"sweden|stockholm|gothenburg|g[öo]teborg|lund|link[öo]ping|kista|finland|helsinki|espoo|tampere|oulu|"
               r"denmark|copenhagen|aarhus|norway|oslo|trondheim|iceland",
    "Central/Eastern Europe": r"poland|warsaw|krak[oó]w|wroc[lł]aw|gda[nń]sk|czech|prague|praha|brno|slovakia|bratislava|"
                              r"hungary|budapest|romania|bucharest|cluj|bulgaria|sofia|greece|athens|croatia|zagreb|"
                              r"slovenia|ljubljana|serbia|belgrade|estonia|tallinn|latvia|riga|lithuania|vilnius|luxembourg|"
                              r"ukraine|kyiv|blaj|timi[sș]oara|ia[sș]i\b",
}
_COUNTRY_RX = [(c, re.compile(p, re.I)) for c, p in COUNTRIES.items()]
_CODES = {"IT": "Italy", "LU": "Central/Eastern Europe", "HU": "Central/Eastern Europe", "SK": "Central/Eastern Europe",
          "BG": "Central/Eastern Europe", "HR": "Central/Eastern Europe", "SI": "Central/Eastern Europe", "UA": "Central/Eastern Europe", "FR": "France", "BE": "Belgium", "NL": "Netherlands", "PT": "Portugal", "ES": "Spain",
          "DE": "Germany", "CH": "Switzerland", "AT": "Austria", "IE": "Ireland", "GB": "United Kingdom",
          "SE": "Nordics", "FI": "Nordics", "DK": "Nordics", "NO": "Nordics", "PL": "Central/Eastern Europe",
          "CZ": "Central/Eastern Europe", "RO": "Central/Eastern Europe", "GR": "Central/Eastern Europe"}
_CODE_RX = re.compile(r"(?:^|[\s,(/-])(" + "|".join(_CODES) + r")(?=$|[\s,)/-])")
# lowercase ISO codes at the end ("Gerlingen, de" - SmartRecruiters) and other countries' codes
_TAIL_CODE = re.compile(r",\s*([a-z]{2})\s*$")
_NON_EU_CODES = re.compile(r"(?:^|[\s,(])(US|USA|CA|IN|CN|JP|SG|SGP|IL|BR|MX|AU|KR|TW|VN|PH|MY|ID|TH|AE|SA|ZA|AR|CL|CO|NZ|CR|PR|EG|MA|TN)(?=$|[\s,)])")
_REMOTE = re.compile(r"remote|anywhere|telework|work from home|distributed|home[- ]?based|t[ée]l[ée]travail", re.I)
_EUROPE_GENERIC = re.compile(r"europe|\bemea\b|\beu\b", re.I)
_NON_EU = re.compile(r"\b(usa|united states|canada|india|china|japan|singapore|israel|brazil|mexico|australia|korea|"
                     r"costa rica|puerto rico|ottawa|kanata|atlanta|chicago|redwood city|ashburn|englewood|santa clara|"
                     r"san jose|hillsboro|silicon valley|yorktown|research triangle|raleigh|tucson|baton rouge|"
                     r"poughkeepsie|maynard|denver|dallas|houston|phoenix|portland|san diego|los angeles|"
                     r"pittsburgh|minneapolis|detroit|ann arbor|madison|columbus|nashville|charlotte|miami|"
                     r"taiwan|vietnam|philippines|egypt|turkey|t[üu]rkiye|uae|dubai|saudi|south africa|argentina|chile|"
                     r"colombia|malaysia|indonesia|thailand|pakistan|nigeria|kenya|morocco|tunisia|new zealand)\b|"
                     r"palo alto|mountain view|berkeley|oakland|washington,? d\.?c|redmond|san francisco|new york|nyc\b|boston hub|qatar|seattle|austin|boston|bangalore|bengaluru|hyderabad|pune|chennai|beijing|"
                     r"shanghai|shenzhen|tokyo|tel aviv|toronto|montreal|vancouver|sydney|s[ãa]o paulo|"
                     r",\s?(AL|AK|AZ|CA|CO|CT|DC|FL|GA|IL|IN|MA|MD|MI|MN|MO|NC|NJ|NY|OH|OR|PA|TX|UT|VA|WA|WI)\b", re.I)


def region_of(location: str) -> tuple[str, str]:
    """Return (region, country). region in {"europe", "remote", "other", ""}."""
    loc = location or ""
    if not loc.strip():
        return "", ""
    for country, rx in _COUNTRY_RX:
        if rx.search(loc):
            return ("remote" if _REMOTE.search(loc) else "europe"), country
    if _NON_EU.search(loc) or _NON_EU_CODES.search(loc):
        return "other", ""
    m = _TAIL_CODE.search(loc)
    if m and m.group(1).upper() in _CODES:
        return ("remote" if _REMOTE.search(loc) else "europe"), _CODES[m.group(1).upper()]
    if m:
        return "other", ""
    m = _CODE_RX.search(loc)
    if m:
        return ("remote" if _REMOTE.search(loc) else "europe"), _CODES[m.group(1)]
    if _REMOTE.search(loc):
        return "remote", ""
    if _EUROPE_GENERIC.search(loc):
        return "europe", ""
    if _NON_EU.search(loc):
        return "other", ""
    return "", ""

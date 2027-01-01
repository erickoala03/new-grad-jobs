#!/usr/bin/env python3
"""Collect entry-level jobs into site/jobs.json: software and manufacturing
anywhere, plus degree jobs of any kind in the cities (METROS) and US industries
(INDUSTRIES) listed below.

Standard library only. Run:  python3 scraper.py
"""
import calendar
import html
import json
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "site" / "jobs.json"
COMPANIES = ROOT / "companies.json"
MAX_AGE_DAYS = 45
WORKDAY_GAP = 4  # seconds between requests to Workday sites
CITY_MAX_AGE_DAYS = 120  # for METROS and INDUSTRIES
BOARD_MAX_AGE_DAYS = 180  # employers' own boards: listed there means still open
DAY = 86400

RAW = "https://raw.githubusercontent.com/"
SIMPLIFY = RAW + "SimplifyJobs/New-Grad-Positions/dev/.github/scripts/listings.json"
VANSH = RAW + "vanshb03/New-Grad-2027/dev/.github/scripts/listings.json"
ZAPPLY = [
    RAW + "zapplyjobs/New-Grad-Jobs-2027/main/README.md",
    RAW + "zapplyjobs/New-Grad-Hardware-Engineering-Jobs-2027/main/README.md",
    RAW + "zapplyjobs/New-Grad-Software-Engineering-Jobs-2027/main/README.md",
]


JOBRIGHT = [RAW + f"jobright-ai/2026-{field}-New-Grad/master/README.md" for field in (
    "Software-Engineer", "Engineering", "Data-Analysis", "Business-Analyst", "Account", "Management", "Marketing",
    "HR", "Consultant", "Design", "Product-Management", "Education", "Public-Sector")]


def rx(pattern):
    return re.compile(pattern, re.I)


# ---------- Filters: edit these to change what the site shows ----------

# The title itself says the job is entry level.
ENTRY = rx(
    r"\b(new[ -]?(college )?grad(uate)?s?|graduates?|recent grad\w*|entry[ -]?level|early[ -]career"
    r"|early talent|junior|jr|associate|university|campus|trainee|apprentice\w*|rotation(al)?"
    r"|(leadership|engineering|graduate) development program|level (1|i)|l1|(engineer|developer|"
    r"technician|programmer|analyst|scientist|designer|machinist|operator|specialist)[ ,]+(1|i))\b(?!\.\d)"
    r"|\b20\d\d ?[-–] ?20\d\d\b|development program|(?<=[a-z] )(i|1)(?=$|\s*[-–,(/])"
)
# Stronger wording that outweighs a stray "Lead" or "Manager" in a title.
GRAD = rx(r"\b(new[ -]?(college )?grad(uate)?s?|graduates?|entry[ -]?level|early[ -]career|junior|trainee)\b")
SENIOR = rx(
    r"^associate,|(investment banking|private equity|leveraged finance) associate|\b(counsel|senior|sr|staff(?! new grad)|principal|lead|manager|mgr|director|head|vp|chief|architect"
    r"|experienced|supervisor|mid[ -]?level|expert|l[2-9])\b"
)
LEVEL_2_UP = rx(r"\b(ii|iii|iv|v|level [2-9]|(engineer|developer|technician|programmer|analyst|scientist"
                r"|designer|machinist|operator|specialist)[ ,]+[2-9])\b")
LEVEL_1 = rx(r"\b(i|1)\b")
NOT_A_JOB = rx(r"\b(intern(ship)?s?|co-?op|sales|recruiter|professor|teacher|part[ -]time student|administrative)\b")
TECHNICAL_STAFF = rx(r"member of technical staff")

SOFTWARE = rx(
    r"\b(software|swe|sde|sdet|developer|programmer|full[ -]?stack|back[ -]?end|front[ -]?end|firmware"
    r"|devops|devsecops|site reliability|(web|mobile|ios|android|cloud|platform|infrastructure|data|ai|ml"
    r"|machine learning|security|cybersecurity|application|applications|forward deployed)( &| and)?( \w+)? engineer(ing)?)\b"
)
MANUFACTURING = rx(
    r"\b(manufacturing|(process|production|quality|industrial|mechanical|tooling|automation"
    r"|materials?|equipment|maintenance|plant|packaging|assembly|welding|npi|supplier|mechatronics?"
    r"|facilities|reliability|metallurgical|additive|supply chain|electro-?mechanical|continuous improvement"
    r")([ -/&]+\w+)? (engineer|engineering|technician|designer|specialist|associate|operator)"
    r"|controls?( \w+)? (engineer|engineering|technician)|machinist|cnc|mechatronics?|fabricat(or|ion)|welder|assembler)\b"
)
NOT_SOFTWARE = rx(r"\b(digital|asic|rtl|soc|analog|silicon) (design|verification)\b")
NOT_MANUFACTURING = rx(r"\b(data|trading|claims|quality assurance analyst|eda|cad automation|network|design automation)\b")


# Industries followed across the whole US: (words in the title, employers).
# A job counts if either matches.
INDUSTRIES = {
    "Clean energy and EVs": (
        rx(r"\b(solar|photovoltaic|wind (energy|power|turbine|farm)|renewables?|clean energy|energy (storage|transition"
           r"|efficiency|engineer|analyst|consult\w+|specialist|market\w*|modeling)|batter(y|ies)|electric vehicles?|evs?"
           r"|(ev|vehicle) charging|power (systems?|grid|distribution|transmission|delivery|plant|generation)|electric power"
           r"|electrical power|microgrid|grid (planning|solutions|modernization|operations)|substations?|nuclear|hydrogen"
           r"|geothermal|decarboni\w+|climate|sustainability|carbon capture)\b"),
        rx(r"\b(first solar|sunrun|sunnova|nextracker|nextpower|enphase|qcells|silfab|silicon ranch|cypress creek|nexamp"
           r"|pivot energy|invenergy|avangrid|orsted|ørsted|edp renewables|clearway|nextera|pattern energy|ge vernova|vestas"
           r"|siemens (energy|gamesa)|fluence|form energy|peak energy|lunar energy|span|energyhub|voltus|gridware|tesla|rivian"
           r"|lucid|harbinger|proterra|chargepoint|evgo|electrify america|terawatt|flo ev|quantumscape|solid power|sila"
           r"|group14|redwood materials|lg energy solution|sk on|panasonic energy|kobold metals|kairos power|oklo|terrapower"
           r"|valar atomics|general matter|helion|commonwealth fusion|x-energy|nuscale|westinghouse|constellation|fervo"
           r"|antora|rondo|twelve|crusoe|base power|veregy|advanced energy|national grid|dominion energy"
           r"|american electric power|duke energy|southern company|iso new england|national renewable energy laboratory|nrel"
           r"|california energy commission|opower|gotion)\b")),
    "Semiconductors": (
        rx(r"\b(semiconductors?|wafers?|fab|asic|vlsi|rtl|silicon|chips?|foundry|(photo)?lithography|etch|thin films?"
           r"|analog|mixed[- ]signal|photonics?|soc|fpga|physical design|design verification|rfic|dram|nand|hbm|process integration"
           r"|yield|pcvd|cvd|integrated circuits?|ics?)\b"),
        rx(r"\b(intel|micron|tsmc|samsung (austin )?semiconductor|globalfoundries|texas instruments|analog devices|microchip"
           r"|onsemi|on semiconductor|wolfspeed|skywater|nxp|infineon|stmicroelectronics|renesas|qorvo|skyworks|marvell"
           r"|broadcom|qualcomm|amd|advanced micro devices|nvidia|applied materials|lam research|kla|asml|tokyo electron"
           r"|axcelis|entegris|onto innovation|teradyne|amkor|cirrus logic|lattice semiconductor|silicon lab(oratorie)?s"
           r"|semtech|navitas|monolithic power|synopsys|cadence design|arm|mediatek|astera labs|lightmatter|psiquantum"
           r"|tenstorrent|cerebras|etched|d-matrix|matx|sambanova|celestial ai|ayar labs|sk hynix|kioxia|western digital"
           r"|seagate|tetramem)\b")),
    "Transportation and infrastructure": (
        rx(r"\b(civil|transportation|transit|bridges?|highways?|roadways?|traffic engineer\w*|rail(road|way)?|structural"
           r"|geotechnical|construction|airports?|water resources|wastewater|stormwater|ports?|marine engineer|surveyor"
           r"|urban planner|field/office engineer|public works)\b"),
        rx(r"\b(aecom|hntb|wsp|kimley[- ]horn|stv|hdr|tylin|parsons|gannett fleming|burns (&|and|\+) mcdonnell|stantec|arup"
           r"|benesch|michael baker|vhb|vanasse hangen|langan|terracon|kiewit|skanska|suffolk|turner construction|mortenson"
           r"|clark construction|granite construction|whitman, requardt|mott macdonald|jacobs|kpff|pennoni|labella|trilon"
           r"|mass\. electric|weeks marine|bnsf|union pacific|norfolk southern|csx|amtrak|alstom|wabtec|siemens mobility"
           r"|department of transportation|transit|metropolitan transportation authority|port authority|caltrans|glydways)\b")),
}
NOT_INFRASTRUCTURE = rx(r"\b(cloud|data|ai|ml|software|it|security)([ -/]+\w+)? infrastructure\b|site reliability|usb|serial")


def industries_of(company, title):
    found = [n for n, (words, firms) in INDUSTRIES.items() if words.search(title) or firms.search(company)]
    return [n for n in found if n != "Transportation and infrastructure" or not NOT_INFRASTRUCTURE.search(title)]


def field_of(title):
    """'software', 'manufacturing', or None when the job is neither."""
    if SOFTWARE.search(title) and not NOT_SOFTWARE.search(title):
        return "software"
    if MANUFACTURING.search(title) and not NOT_MANUFACTURING.search(title):
        return "manufacturing"
    return None


def level_of(title, curated):
    """'stated' if the title says entry level, 'listed' if only a new-grad
    feed says so, None if the job should be dropped."""
    if NOT_A_JOB.search(title):
        return None
    if SENIOR.search(TECHNICAL_STAFF.sub("", title)) and not GRAD.search(title):
        return None
    if LEVEL_2_UP.search(title) and not LEVEL_1.search(title) and not GRAD.search(title):
        return None
    if ENTRY.search(title):
        return "stated"
    return "listed" if curated else None


# Work that normally needs a degree, judged from the title alone.
DEGREE_WORK = rx(r"\b(engineer(ing)?|developer|scientist|geolog\w*|geophysic\w*|geoscien\w*|petrophysic\w*|landman"
                 r"|analyst|accountant|auditor|economist|chemist|biologist|statistician|actuar\w*|underwriter|consultant"
                 r"|attorney|paralegal|trader|trading|finance|registered nurse|social worker|(urban|city|media) planner"
                 r"|(development|graduate|rotational?) program"
                 r"|(tax|audit|assurance|advisory|marketing|communications|public relations|hr|human resources|policy"
                 r"|procurement|consulting|investment|banking)( \w+)? (associate|specialist|coordinator|staff))\b")
NO_DEGREE_WORK = rx(r"\b(technician|operator|assembler|machinist|clerk|assistant|cashier|retail|warehouse|driver"
                    r"|tax preparer)\b")
# A title asking for more than a bachelor's degree, unless it also names one.
PHD = rx(r"\bph\.?d\b")
MASTERS = rx(r"\b(master['’]?s|mba|ms(?=/ph))\b")
BACHELORS = rx(r"\b(bachelor['’]?s?|b\.?s|b\.?a|undergrad(uate)?)\b")
CLEARANCE = rx(r"\b(ts/sci|polygraph|top secret|(security|secret) clearance|ctj)\b")
# How the city jobs outside software and manufacturing are grouped.
SCIENCE = rx(r"\b(engineer(ing)?|scientist|scientific|geo\w+|petro\w+|chemist|biologist|statistic\w*|quantitative|quant"
             r"|data|ai|machine learning|ml|research(er)?|hardware|laboratory|lab|designer)\b")


def advanced_of(title, degrees=()):
    """"PhD" or "Master's" when a bachelor's degree is not enough, else "".
    A feed's own list of accepted degrees outweighs the title."""
    if degrees:
        if {"Bachelor's", "Associate's"} & set(degrees):
            return ""
        return "PhD" if set(degrees) == {"PhD"} else "Master's"
    if BACHELORS.search(title):
        return ""
    return "Master's" if MASTERS.search(title) else "PhD" if PHD.search(title) else ""


# ---------- Locations ----------

# Cities with their suburbs. In these, any entry-level job needing a degree is kept.
METROS = {
    "Houston": rx(r"\b(houston|the woodlands|sugar land|league city|texas city|galveston|baytown|pearland|conroe|tomball"
                  r"|(katy|spring|pasadena|deer park|la porte|webster|stafford|humble|cypress|freeport|channelview)"
                  r",? (tx|texas))\b"),
    "New York": rx(r"\b(nyc|new york city|new york, (ny|new york)|(?<!, )new york, (us|united states)"
                   r"|brooklyn(?! park)|manhattan(?! beach|,? ks|,? kansas)|long island city"
                   r"|staten island|(jersey city|hoboken|newark),? (nj|new jersey))\b|^new york(?=$|[ ,]*[-(])"),
    "Washington DC": rx(r"\bwashington,? *(dc|d\.c\.|district of columbia)|^(washington )?d\.?c\.?$|\bdc[- ]washington\b"
                        r"|\b(arlington|alexandria|mclean|reston|herndon|tysons( corner)?|vienna|fairfax|falls church"
                        r"|chantilly|sterling|ashburn|springfield),? (va|virginia)\b"
                        r"|\b(bethesda|rockville|silver spring|gaithersburg|college park|greenbelt),? (md|maryland)\b"),
    "San Francisco": rx(r"\b(san francisco|south sf|sf bay|bay area|palo alto|menlo park|mountain view|sunnyvale"
                        r"|santa clara|cupertino|redwood city|san mateo|foster city|san jose|milpitas|emeryville"
                        r"|san bruno|burlingame|los gatos|san carlos|(oakland|berkeley|fremont|hayward|pleasanton|livermore"
                        r"|campbell|newark),? (ca|california))\b|^sf\b"),
    "Los Angeles": rx(r"\b(los angeles|santa monica|culver city|el segundo|manhattan beach|long beach|(hawthorne|pasadena|burbank"
                      r"|glendale|torrance|inglewood|gardena|palmdale|venice|playa vista|woodland hills),? (ca|california))\b"
                      r"|^la$"),
    "Chicago": rx(r"\b(chicago|(evanston|naperville|schaumburg|oak ?brook|rosemont|deerfield|northbrook|skokie"
                  r"|lake forest|itasca|lisle|downers grove|lincolnshire|vernon hills|lake zurich|elk grove village),? (il|illinois))\b"),
    "Orange County": rx(r"\b(orange county|irvine|costa mesa|newport beach|anaheim|santa ana|tustin|aliso viejo"
                        r"|huntington beach|seal beach|garden grove|mission viejo|san clemente|fountain valley|buena park"
                        r"|foothill ranch|laguna \w+|(fullerton|brea|cypress|lake forest|orange),? (ca|california))\b"),
    "Atlanta": rx(r"\b(atlanta|alpharetta|sandy springs|dunwoody|norcross|peachtree \w+|kennesaw|johns creek|suwanee"
                  r"|(marietta|duluth|roswell|smyrna|decatur|lawrenceville|cumming|covington|buford|college park),? (ga|georgia))\b"),
    "Raleigh": rx(r"\b(raleigh|research triangle|chapel hill|(durham|cary|morrisville|apex|holly springs|wake forest"
                  r"|garner),? (nc|north carolina))\b"),
    "Charlotte": rx(r"\b((charlotte|concord|huntersville|matthews|mooresville|davidson|gastonia),? (nc|north carolina)"
                    r"|(nc|north carolina)[ -]+charlotte|(fort mill|rock hill),? (sc|south carolina))\b|^charlotte$"),
    "Orlando": rx(r"\b(orlando|lake mary|kissimmee|altamonte springs|lake buena vista"
                  r"|(winter park|maitland|sanford|celebration|oviedo),? (fl|florida))\b"),
    "Tampa": rx(r"\b(tampa|pinellas park|(clearwater|(st\.?|saint) petersburg|largo|brandon|oldsmar|lutz|riverview)"
                r",? (fl|florida))\b"),
}
HOUSTON = METROS["Houston"]


def metros_of(places):
    return [name for name, pattern in METROS.items() if any(pattern.search(p) for p in places)]


STATES = ("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY "
          "NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC").split()
STATE_NAMES = ("Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii"
               "|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan"
               "|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico"
               "|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island"
               "|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia"
               "|Wisconsin|Wyoming|District of Columbia")
CANADA = rx(r"\b(canada|ontario|quebec|british columbia|alberta|manitoba|toronto|vancouver|montreal)\b|, (ON|BC|QC|AB|MB|NS)\b")
UK = rx(r"\b(uk|united kingdom|england|scotland|wales|northern ireland|london)\b")
US = re.compile(r"\b(" + "|".join(STATES) + r"|US|USA|U\.S\.|NYC|SF)\b")
US_NAMES = rx(r"\b(united states|usa|" + STATE_NAMES + r")\b")


def country_of(place):
    if CANADA.search(place):
        return "Canada"
    if metros_of([place]) or US.search(place) or US_NAMES.search(place):
        return "US"
    if UK.search(place):
        return "UK"
    return "Other"


STATE_CODES = {name.lower(): code for name, code in zip(
    STATE_NAMES.split("|"), [c for c in STATES if c != "DC"] + ["DC"])}
SHORT_CITIES = {"nyc": "New York, NY", "sf": "San Francisco, CA"}


def tidy_places(places):
    """One spelling per US city, so "Austin, Texas, United States" and "Austin, TX" count once."""
    out = []
    for p in places:
        p = SHORT_CITIES.get(p.lower(), p)
        parts = [x.strip() for x in p.split(",")]
        if len(parts) > 2 and parts[-1].lower() in ("united states", "usa", "us"):
            parts.pop()
        if len(parts) > 1:
            parts[-1] = STATE_CODES.get(parts[-1].lower(), parts[-1])
        p = ", ".join(parts)
        if p not in out:
            out.append(p)
    return out


# ---------- Helpers ----------

def fetch(url, tries=3, body=None):
    headers = {"User-Agent": "new-grad-job-board/1.0", "Accept": "application/json, text/plain, */*"}
    if body is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(body).encode()
    req = urllib.request.Request(url, data=body, headers=headers)
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8")
        except Exception as e:
            # A missing or forbidden page will not fix itself; do not hammer it.
            if getattr(e, "code", None) in (401, 403, 404, 410, 422, 429) or attempt == tries - 1:
                raise
            time.sleep(2 ** attempt)


def clean(text):
    return re.sub(r"\s+", " ", html.unescape(str(text or ""))).strip()


def clean_url(url):
    p = urlsplit(clean(url))
    if p.scheme not in ("http", "https") or not p.netloc:
        return ""
    query = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not k.lower().startswith("utm_")]
    return urlunsplit((p.scheme, p.netloc, p.path, urlencode(query), p.fragment))


def key_of(company, title):
    company = re.sub(r"\b(inc|llc|ltd|corp|corporation|company|co|the)\b", "", company.lower())
    return re.sub(r"[^a-z0-9+#]+", "", company) + "|" + re.sub(r"[^a-z0-9+#]+", "", title.lower())


def iso_to_epoch(text):
    from datetime import datetime, timezone
    d = datetime.fromisoformat(text.replace("Z", "+00:00"))
    return int((d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp())


def raw_job(company, title, places, url, posted):
    return {"company": clean(company), "title": clean(title),
            "locations": [clean(p) for p in places if clean(p)], "url": clean_url(url), "posted": posted}


# ---------- Sources: each returns a list of raw jobs ----------

VISA = {"U.S. Citizenship is Required": "citizens", "Does Not Offer Sponsorship": "none", "Offers Sponsorship": "offered"}


def parse_listings(text):
    out = []
    for x in json.loads(text):
        if x.get("active") and x.get("is_visible", True):
            j = raw_job(x["company_name"], x["title"], x.get("locations") or [], x["url"], x["date_posted"])
            degrees = x.get("degrees") or []
            if degrees and "Associate's" not in degrees:
                j["degree"] = "listed"  # the feed's own reading of the posting
            if degrees:
                j["advanced"] = advanced_of(j["title"], degrees)
            if x.get("sponsorship") in VISA:
                j["visa"] = VISA[x["sponsorship"]]
            out.append(j)
    return out


ROW = re.compile(r"^\| \*\*(.+?)\*\* \| (.+?) \| (.*?) \| (.*?) \|.*\]\((https?://\S+?)\) \|\s*$", re.M)
AGE = re.compile(r"(\d+)\s*(mo|m|h|d|w)\b")


def parse_zapply(text, now):
    seconds = {"m": 60, "h": 3600, "d": DAY, "w": 7 * DAY, "mo": 30 * DAY}
    jobs = []
    for company, title, place, age, url in ROW.findall(text):
        m = AGE.search(age)
        if m:
            place = place.replace("...", "").strip(" ,-")
            jobs.append(raw_job(company, title, [place], url, now - int(m[1]) * seconds[m[2]]))
    return jobs


JOBRIGHT_ROW = re.compile(r"^\| (?:\*\*\[(.+?)\]\(.*?\)\*\*|↳) \| \*\*\[(.+?)\]\((https://jobright\.ai/\S+?)\)\*\*"
                          r" \| (.*?) \| .*? \| (\w{3} \d{1,2}) \|", re.M)


def parse_jobright(text, now):
    today, company, jobs = time.gmtime(now), "", []
    for name, title, url, place, date in JOBRIGHT_ROW.findall(text):
        company = name or company  # an arrow means "same company as above"
        d = time.strptime(f"{date} 2024", "%b %d %Y")  # the feed gives no year; 2024 allows Feb 29
        year = today.tm_year - ((d.tm_mon, d.tm_mday) > (today.tm_mon, today.tm_mday + 1))
        posted = calendar.timegm((year, d.tm_mon, d.tm_mday, 0, 0, 0))
        jobs.append(raw_job(company, title, [place], url, posted))
    return jobs


def parse_greenhouse(text, name):
    return [raw_job(name, j["title"], re.split(r"\s*[;|]\s*", (j.get("location") or {}).get("name") or ""),
                    j["absolute_url"], iso_to_epoch(j.get("first_published") or j["updated_at"]))
            for j in json.loads(text)["jobs"]]


def parse_lever(text, name):
    return [raw_job(name, j["text"],
                    (j.get("categories") or {}).get("allLocations") or [(j.get("categories") or {}).get("location")],
                    j["hostedUrl"], j["createdAt"] // 1000)
            for j in json.loads(text)]


def parse_ashby(text, name):
    return [raw_job(name, j["title"], [j.get("location")] + [s.get("location") for s in j.get("secondaryLocations") or []],
                    j["jobUrl"], iso_to_epoch(j["publishedAt"]))
            for j in json.loads(text)["jobs"] if j.get("isListed", True)]


def parse_workday(data, site_url, name, now):
    """Houston jobs from one page of a Workday site's search results."""
    out = []
    for p in data["jobPostings"]:
        title, path = clean(p.get("title")), p.get("externalPath") or ""
        place = p.get("locationsText") or ""
        if re.match(r"\d+ loc", place, re.I):  # "13 Locations": the path names the main one
            place = path.split("/")[2].replace("-", " ") if path.count("/") > 2 else ""
        if not title or not HOUSTON.search(place):
            continue
        age = p.get("postedOn") or ""
        days = re.search(r"(\d+)(\+?) day", age, re.I)
        n = int(days[1]) if days else 1 if "yesterday" in age.lower() else 0
        j = raw_job(name, title, ["Houston area, TX"], site_url + path, now - n * DAY)
        j["over30"] = bool(days and days[2])
        out.append(j)
    return out


def load_workday(site_id, name, now):
    """Search results only: Workday puts a bot check on its job description
    pages, so those are left alone, and main() stops at the first refusal."""
    host, site = site_id.split("/")
    root = f"https://{host}.myworkdayjobs.com/"
    out, read = [], 0
    for offset in range(0, 200, 20):
        page = json.loads(fetch(f"{root}wday/cxs/{host.split('.')[0]}/{site}/jobs", tries=1, body={
            "appliedFacets": {}, "limit": 20, "offset": offset, "searchText": "Houston"}))
        out += parse_workday(page, root + site, name, now)
        read += len(page["jobPostings"])
        if len(page["jobPostings"]) < 20:
            break
        time.sleep(WORKDAY_GAP)
    return out, read


BOARDS = {
    "greenhouse": ("https://boards-api.greenhouse.io/v1/boards/{}/jobs", parse_greenhouse),
    "lever": ("https://api.lever.co/v0/postings/{}?mode=json", parse_lever),
    "ashby": ("https://api.ashbyhq.com/posting-api/job-board/{}", parse_ashby),
}


def sources(now):
    """(name, homepage, curated, loader). Earlier sources win when two list the same job."""
    out = []
    for c in json.loads(COMPANIES.read_text()):
        if c["board"] == "link":  # shown on the site, not read
            continue
        if c["board"] == "workday":
            out.append((f"{c['name']} ({c['id'].split('/')[1]})", "", False, lambda i=c["id"], n=c["name"]: load_workday(i, n, now)))
            continue
        url, parse = BOARDS[c["board"]]
        out.append((c["name"], "", False,
                    lambda u=url.format(c["id"]), p=parse, n=c["name"]: p(fetch(u), n)))
    gh = "https://github.com/"
    out.append(("Simplify", gh + "SimplifyJobs/New-Grad-Positions", True, lambda: parse_listings(fetch(SIMPLIFY))))
    out.append(("Zapply", gh + "zapplyjobs/New-Grad-Jobs-2027", True,
                lambda: [j for u in ZAPPLY for j in parse_zapply(fetch(u), now)]))
    out.append(("vanshb03", gh + "vanshb03/New-Grad-2027", True, lambda: parse_listings(fetch(VANSH))))
    # Jobright's lists are broad, so "strict": the title itself must say entry level.
    out.append(("Jobright", gh + "jobright-ai/2026-Engineering-New-Grad", "strict",
                lambda: [j for u in JOBRIGHT for j in parse_jobright(fetch(u), now)]))
    return out


# ---------- Build ----------

def fill_gaps(kept, other):
    for k in ("degree", "advanced", "visa"):
        kept[k] = kept.get(k) or other.get(k, "")


def merge_same_posting(jobs):
    """Two sources can word one posting's title differently; its address gives it away.
    The dropped id stays in "aka" so that a visitor's saved mark still finds the job."""
    by_url, out = {}, {}
    for j in jobs.values():
        kept = by_url.setdefault(j["url"], j)
        if kept is j or kept["source"] == j["source"]:
            out[j["id"]] = j
            continue
        fill_gaps(kept, j)
        kept["aka"] = sorted({*kept.get("aka", []), j["id"], *j.get("aka", [])})
        kept["locations"] += [p for p in j["locations"] if p not in kept["locations"]]
        kept["posted"] = min(kept["posted"], j["posted"])
        if j["level"] == "stated":
            kept["level"] = "stated"
    return out


def build(results, previous, now):
    """results: [(name, homepage, curated, raw jobs or Exception)] -> site data."""
    old_posted = {j["id"]: j["posted"] for j in previous.get("jobs", [])}
    # When this site first listed each job. Data from before this was recorded falls back to the posting date.
    added = {i: j.get("added", j["posted"]) for j in previous.get("jobs", []) for i in [j["id"], *j.get("aka", [])]}
    jobs, report = {}, []
    for name, homepage, curated, found in results:
        read = None
        if isinstance(found, tuple):  # Workday: (jobs kept, postings read)
            found, read = found
        ok = not isinstance(found, Exception) and bool(found if read is None else read)
        if ok:
            candidates = []
            for r in found:
                field, level = field_of(r["title"]), level_of(r["title"], curated is True)
                metros = metros_of(r["locations"])
                degree = r.get("degree", "")
                followed = bool(metros) or (industries_of(r["company"], r["title"]) and
                                            "US" in map(country_of, r["locations"]))
                if followed and not degree and DEGREE_WORK.search(r["title"]) and not NO_DEGREE_WORK.search(r["title"]):
                    degree = "likely"
                if followed and degree:
                    # in these cities and industries, any degree job counts
                    field = field or ("science" if SCIENCE.search(r["title"]) else "business")
                if field and level and r["url"] and r["company"]:
                    candidates.append({"id": key_of(r["company"], r["title"]), **r, "field": field, "level": level,
                                       "degree": degree, "source": name,
                                       "advanced": r.get("advanced", advanced_of(r["title"])),
                                       "visa": r.get("visa") or ("clearance" if CLEARANCE.search(r["title"]) else "")})
        else:
            # Source is down or empty: keep what it gave us last time.
            candidates = [j for j in previous.get("jobs", []) if j["source"] == name]
        for j in candidates:
            # Feeds with rough ages ("1w") would drift daily, so the first date we saw sticks.
            j["posted"] = min(j["posted"], now, old_posted.get(j["id"], now))
            limit = (BOARD_MAX_AGE_DAYS if not curated else
                     CITY_MAX_AGE_DAYS if metros_of(j["locations"]) or industries_of(j["company"], j["title"]) else MAX_AGE_DAYS)
            if now - j["posted"] > limit * DAY:
                continue
            kept = jobs.setdefault(j["id"], j)
            if kept is not j:
                if kept["source"] == j["source"]:  # same role, several cities
                    kept["locations"] += [p for p in j["locations"] if p not in kept["locations"]]
                kept["posted"] = min(kept["posted"], j["posted"])
                fill_gaps(kept, j)
        error = "" if ok else (str(found) if isinstance(found, Exception) else "returned no jobs")
        report.append({"name": name, "url": homepage, "ok": ok, "error": error})
    jobs = merge_same_posting(jobs)
    for j in jobs.values():
        j.pop("houston", None)
        j["added"] = min(added.get(i, now) for i in [j["id"], *j.get("aka", [])])
        j["metros"] = metros_of(j["locations"])
        j["industries"] = industries_of(j["company"], j["title"])
        j["countries"] = sorted({country_of(p) for p in j["locations"]} or {"Other"})
        j["locations"] = tidy_places(j["locations"])
    for r in report:
        r["jobs"] = sum(j["source"] == r["name"] for j in jobs.values())
    return {"updated": now, "sources": report,
            "jobs": sorted(jobs.values(), key=lambda j: (-j["posted"], j["company"], j["title"]))}


def employer_links(companies):
    """Houston employers' own job searches, for the site to link to."""
    links = {}
    for c in companies:
        if c["board"] == "link":
            links.setdefault(c["name"], c["id"])
        elif c["board"] == "workday":
            host, site = c["id"].split("/")
            links.setdefault(c["name"], f"https://{host}.myworkdayjobs.com/{site}?q=Houston")
    return [{"name": n, "url": u} for n, u in sorted(links.items(), key=lambda x: x[0].lower())]


def main():
    now = int(time.time())
    previous = json.loads(OUT.read_text()) if OUT.exists() else {}


    def load(s):
        try:
            return (*s[:3], s[3]())
        except Exception as e:
            return (*s[:3], e)

    todo = sources(now)
    slow = [s for s in todo if "(" in s[0]]  # Workday sites, visited one at a time
    with ThreadPoolExecutor(8) as pool:
        fast = pool.map(load, [s for s in todo if s not in slow])
        visited, refused = {}, False
        start = now // DAY * 5 % max(len(slow), 1)  # begin with a different employer each day
        for s in slow[start:] + slow[:start]:
            if refused:
                visited[s[0]] = (*s[:3], OSError("not visited: Workday refused an earlier request today"))
                continue
            visited[s[0]] = load(s)
            refused = getattr(visited[s[0]][3], "code", None) in (403, 429)
            time.sleep(WORKDAY_GAP)
        visited.update((f[0], f) for f in fast)
    data = build([visited[s[0]] for s in todo], previous, now)
    data["metros"] = list(METROS)
    data["industries"] = list(INDUSTRIES)
    data["employers"] = employer_links(json.loads(COMPANIES.read_text()))
    for s in data["sources"]:
        print(f"{'ok  ' if s['ok'] else 'FAIL'} {s['name']:<22} {s['jobs']:>5} jobs  {s['error']}")
    if not any(s["ok"] for s in data["sources"]):
        sys.exit("Every source failed; site/jobs.json left unchanged.")
    head = {k: v for k, v in data.items() if k != "jobs"}
    rows = ",\n".join(json.dumps(j, ensure_ascii=False) for j in data["jobs"])
    OUT.write_text(json.dumps(head, ensure_ascii=False)[:-1] + ', "jobs": [\n' + rows + "\n]}\n")
    n = [sum(j["field"] == f for j in data["jobs"]) for f in ("software", "manufacturing", "science", "business")]
    print(f"{len(data['jobs'])} jobs: {n[0]} software, {n[1]} manufacturing, {n[2]} science, {n[3]} business")
    for i in INDUSTRIES:
        print(f"  {i:<34} {sum(i in j['industries'] for j in data['jobs']):>4} jobs")
    for m in METROS:
        here = [j for j in data["jobs"] if m in j["metros"]]
        print(f"  {m:<14} {len(here):>4} jobs, {sum(bool(j['degree']) for j in here)} needing a degree")


if __name__ == "__main__":
    main()

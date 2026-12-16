"""Bounded discovery: fixed public endpoints, no arbitrary user URL fetch."""
import html, re, time, ipaddress
from urllib.parse import urlsplit
from xml.etree import ElementTree
import httpx
from .providers import FunctionProvider

HEADERS = {"User-Agent": "TruthLens/0.1 (local research prototype)", "Accept": "application/json, application/rss+xml, text/xml"}
def safe_link(value):
    try:
        u = urlsplit(value)
        host=u.hostname or ""
        if u.scheme!="https" or not re.fullmatch(r"[A-Za-z0-9.-]+",host) or "." not in host or u.username or u.password or u.port not in (None,443): return False
        try: return ipaddress.ip_address(host).is_global
        except ValueError: return not host.endswith((".localhost",".local",".internal"))
    except (ValueError, TypeError):
        return False

def read(client, url, params=None):
    with client.stream("GET", url, params=params) as response:
        response.raise_for_status()
        data = bytearray()
        for chunk in response.iter_bytes():
            data.extend(chunk)
            if len(data) > 1_500_000:
                raise ValueError("Response exceeded limit")
        return bytes(data)

WIKI_EDITIONS = {"en": "English", "hi": "Hindi", "mr": "Marathi"}

def wiki(client, query, language="en"):
    if language not in WIKI_EDITIONS:
        raise ValueError("Unsupported Wikimedia edition")
    base = f"https://{language}.wikipedia.org"
    provider = "Wikimedia" if language == "en" else f"Wikimedia ({WIKI_EDITIONS[language]})"
    import json
    data = json.loads(read(client, base + "/w/api.php", {"action":"query","list":"search","srsearch":query,"srlimit":8,"format":"json","utf8":1}))
    items=[{"title":x["title"],"url":f'{base}/?curid={int(x["pageid"])}',"excerpt":html.unescape(re.sub(r"<[^>]*>", "", x.get("snippet",""))),"provider":provider,"date":None,"kind":"search snippet"} for x in data["query"]["search"]]
    ids=[str(x["pageid"]) for x in data["query"]["search"][:2]]
    if ids:
        try:
            pages=json.loads(read(client,base + "/w/api.php",{"action":"query","prop":"extracts|info","pageids":"|".join(ids),"exintro":1,"explaintext":1,"exlimit":2,"inprop":"url","format":"json"}))["query"]["pages"]
            for page_id,p in pages.items():
                if p.get("extract"):
                    url=p.get("fullurl",f"{base}/?curid={page_id}")
                    # Replace the snippet with the actual extract, a secondary-source article body.
                    for item in items:
                        if item["url"].endswith("curid="+page_id):
                            item.update({"url":url,"excerpt":p["extract"][:3500],"kind":"article body"})
        except (httpx.HTTPError,KeyError,ValueError): pass
    return items

def gdelt(client, query):
    import json
    data = json.loads(read(client, "https://api.gdeltproject.org/api/v2/doc/doc", {"query":query,"mode":"artlist","format":"json","maxrecords":10,"sort":"hybridrel"}))
    return [{"title":x["title"],"url":x["url"],"excerpt":"","provider":"GDELT","date":x.get("seendate"),"kind":"headline lead"} for x in data.get("articles",[])]

def rss(client, query):
    data = read(client, "https://feeds.bbci.co.uk/news/world/rss.xml")
    if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        raise ValueError("Unexpected XML declaration")
    root = ElementTree.fromstring(data)
    from .rank import tokens
    return [{"title":x.findtext("title",""),"url":x.findtext("link",""),"excerpt":x.findtext("description",""),"provider":"BBC RSS","date":x.findtext("pubDate"),"kind":"publisher feed"} for x in root.findall(".//item") if len(tokens(query)&tokens(x.findtext("title","")+" "+x.findtext("description","")))>=2][:8]

def crossref(client, query):
    import json
    from urllib.parse import quote

    data = json.loads(read(client, "https://api.crossref.org/works", {
        "query.bibliographic": query,
        "rows": 5,
        "select": "DOI,title,publisher,published,abstract",
    }))
    results = []
    for work in data["message"]["items"]:
        titles = work.get("title") or []
        doi = work.get("DOI", "")
        if not titles or not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
            continue
        dates = (work.get("published") or {}).get("date-parts") or [[]]
        date = "-".join(f"{value:02d}" for value in dates[0]) or None
        abstract = html.unescape(re.sub(r"<[^>]*>", " ", work.get("abstract") or ""))
        results.append({
            "title": titles[0], "url": "https://doi.org/" + quote(doi.lower(), safe="/"),
            "excerpt": " ".join(abstract.split())[:2000], "provider": "Crossref",
            "date": date, "kind": "scholarly lead",
        })
    return results

PROVIDERS = [FunctionProvider("Wikimedia",wiki),FunctionProvider("GDELT",gdelt),FunctionProvider("BBC RSS",rss), FunctionProvider("Crossref",crossref)]
def localized_wikis(query, language):
    selected = (language or "").lower().split("-", 1)[0]
    if selected in {"hi", "mr"}:
        editions = [selected]
    elif selected in {"", "auto"} and re.search(r"[\u0900-\u097f]", query):
        # Both languages use Devanagari and script alone cannot distinguish them.
        editions = ["hi", "mr"]
    else:
        editions = []
    return [FunctionProvider(f"Wikimedia ({WIKI_EDITIONS[code]})",
                             lambda client, value, edition=code: wiki(client, value, edition))
            for code in editions]


def discover(query, progress=lambda *_:None, *, language=""):
    from .legislative import PIB_INDEX, PRS_INDEX, legislative_articles, legislative_query

    evidence, statuses = [], []
    providers = [*localized_wikis(query, language), *PROVIDERS]
    if legislative_query(query):
        official = [
            FunctionProvider("PIB releases", lambda _client, value: legislative_articles(PIB_INDEX, "PIB releases", value)),
            FunctionProvider("PRS Bill Track", lambda _client, value: legislative_articles(PRS_INDEX, "PRS Bill Track", value)),
        ]
        providers = official + providers
    with httpx.Client(timeout=httpx.Timeout(8,connect=4),follow_redirects=False,trust_env=False,headers=HEADERS) as client:
        for provider in providers:
            name=provider.name
            start=time.perf_counter()
            try:
                found=[x for x in provider.search(client,query) if safe_link(x["url"]) and x["title"]]
                evidence.extend(found)
                status={"provider":name,"state":"ok","count":len(found)}
            except (httpx.HTTPError,OSError,ValueError,KeyError,TypeError,ElementTree.ParseError) as exc:
                status={"provider":name,"state":"unavailable","count":0,"error":type(exc).__name__}
            status["elapsed_ms"]=round((time.perf_counter()-start)*1000)
            statuses.append(status)
            progress(name,status)
    return evidence,statuses

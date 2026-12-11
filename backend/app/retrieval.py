"""Bounded discovery: fixed public endpoints, no arbitrary user URL fetch."""
import html, re, time
from urllib.parse import urlsplit
from xml.etree import ElementTree
import httpx

HEADERS = {"User-Agent": "TruthLens/0.1 (local research prototype)", "Accept": "application/json, application/rss+xml, text/xml"}
def safe_link(value):
    try:
        u = urlsplit(value)
        return u.scheme == "https" and bool(u.hostname) and not u.username and not u.password and u.port in (None, 443)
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

def wiki(client, query):
    import json
    data = json.loads(read(client, "https://en.wikipedia.org/w/api.php", {"action":"query","list":"search","srsearch":query,"srlimit":8,"format":"json","utf8":1}))
    return [{"title":x["title"],"url":f'https://en.wikipedia.org/?curid={int(x["pageid"])}',"excerpt":html.unescape(re.sub(r"<[^>]*>", "", x.get("snippet",""))),"provider":"Wikimedia","date":None,"kind":"search snippet"} for x in data["query"]["search"]]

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

PROVIDERS = {"Wikimedia":wiki,"GDELT":gdelt,"BBC RSS":rss}
def discover(query, progress=lambda *_:None):
    evidence, statuses = [], []
    with httpx.Client(timeout=httpx.Timeout(8,connect=4),follow_redirects=False,trust_env=False,headers=HEADERS) as client:
        for name, provider in PROVIDERS.items():
            start=time.perf_counter()
            try:
                found=[x for x in provider(client,query) if safe_link(x["url"]) and x["title"]]
                evidence.extend(found)
                status={"provider":name,"state":"ok","count":len(found)}
            except (httpx.HTTPError,ValueError,KeyError,TypeError,ElementTree.ParseError) as exc:
                status={"provider":name,"state":"unavailable","count":0,"error":type(exc).__name__}
            status["elapsed_ms"]=round((time.perf_counter()-start)*1000)
            statuses.append(status)
            progress(name,status)
    return evidence,statuses


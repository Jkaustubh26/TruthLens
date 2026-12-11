"""Relevance is not stance. Group duplicate URLs, exact title/quote and publisher domains."""
import re, hashlib, unicodedata
from urllib.parse import urlsplit
STOP=set("the a an is are was were of in on to and for has have had that this it by with from as at".split())
def tokens(text):
    return set(re.findall(r"[^\W_]+",unicodedata.normalize("NFC",text).casefold()))-STOP
def claims(text):
    return [x.strip() for x in re.split(r"(?<=[.!?।])\s+|\n+",text) if x.strip()][:6]
def rank(query, items):
    terms=tokens(query)
    ranked=[]; seen=set(); groups={}
    for item in sorted(items,key=lambda x:x["kind"]!="article body"):
        u=urlsplit(item["url"])
        canonical=(u.hostname or "").removeprefix("www.")+u.path+("?" + u.query if u.query else "")
        if canonical in seen: continue
        seen.add(canonical)
        domain=(u.hostname or "").removeprefix("www.")
        title_key=" ".join(sorted(tokens(item["title"])))
        text_key=" ".join(sorted(tokens(item["excerpt"])))
        key=groups.get("t:"+title_key) or (groups.get("q:"+text_key) if len(text_key)>40 else None) or groups.get("d:"+domain) or domain
        groups["t:"+title_key]=groups["d:"+domain]=key
        if len(text_key)>40: groups["q:"+text_key]=key
        overlap=terms & tokens(item["title"]+" "+item["excerpt"])
        ranked.append({**item,"id":hashlib.sha256(canonical.encode()).hexdigest()[:16],"relevance":round(len(overlap)/max(len(terms),1),3),"dependency_group":key,"stance":"unassessed"})
    return sorted(ranked,key=lambda x:x["relevance"],reverse=True)



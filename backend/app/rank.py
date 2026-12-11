"""Lexical relevance is not evidence stance; conservative source dependency grouping."""
import re, hashlib, unicodedata
from urllib.parse import urlsplit, parse_qsl, urlencode
STOP=set("the a an is are was were of in on to and for has have had that this it by with from as at".split())
def tokens(text):
    # Preserve combining marks within Hindi/Marathi tokens.
    parts=[]; word=""
    for ch in unicodedata.normalize("NFC",text).casefold():
        if unicodedata.category(ch)[0] in ("L","N","M"):
            word+=ch
        elif word:
            parts.append(word); word=""
    if word: parts.append(word)
    return set(parts)-STOP
def claims(text):
    return [x.strip() for x in re.split(r"(?<=[.!?।])\s+|\n+",text) if x.strip()][:6]
MULTILEVEL={"co.uk","org.uk","gov.uk","ac.uk","com.au","net.au","co.in","gov.in","ac.in","co.nz","com.br","co.jp"}
def publisher_domain(domain):
    parts=domain.split(".")
    if len(parts)<3:return domain
    suffix=".".join(parts[-2:])
    return ".".join(parts[-3:]) if suffix in MULTILEVEL else suffix
def rank(query,items):
    terms=tokens(query)
    ranked=[]; seen=set()
    for item in sorted(items,key=lambda x:x["kind"]!="article body"):
        u=urlsplit(item["url"])
        domain=(u.hostname or "").removeprefix("www.")
        params=sorted((k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if not k.startswith("utm_") and k not in {"fbclid","gclid"})
        canonical=domain+u.path+("?" + urlencode(params) if params else "")
        if canonical in seen: continue
        seen.add(canonical)
        overlap=terms & tokens(item["title"]+" "+item["excerpt"])
        ranked.append({**item,"id":hashlib.sha256(canonical.encode()).hexdigest()[:16],"relevance":round(len(overlap)/max(len(terms),1),3),"domain":domain,"canonical_url":canonical,"stance":"unassessed"})
    parent=list(range(len(ranked)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]; i=parent[i]
        return i
    def union(i,j): parent[root(j)]=root(i)
    def near(a,b):
        return bool(a and b and len(a&b)/len(a|b)>=.85)
    for i,a in enumerate(ranked):
        for j,b in enumerate(ranked[:i]):
            at,bt=tokens(a["title"]),tokens(b["title"])
            ae,be=tokens(a["excerpt"]),tokens(b["excerpt"])
            if publisher_domain(a["domain"])==publisher_domain(b["domain"]) or (at and at==bt) or (len(at)>=5 and len(bt)>=5 and near(at,bt)) or (len(ae)>=10 and len(be)>=10 and near(ae,be)):
                union(i,j)
    domains={}
    for i,e in enumerate(ranked):
        domains.setdefault(root(i),set()).add(e["domain"])
    for i,e in enumerate(ranked):
        e["dependency_group"]=" / ".join(sorted(domains[root(i)]))
    return sorted(ranked,key=lambda x:x["relevance"],reverse=True)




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
def canonical_url(url):
    parsed = urlsplit(url)
    domain = (parsed.hostname or "").removeprefix("www.")
    params = sorted((key, value) for key, value in parse_qsl(parsed.query, keep_blank_values=True)
                    if not key.lower().startswith("utm_") and key.lower() not in {"fbclid", "gclid"})
    path = parsed.path.rstrip("/") or "/"
    return domain + path + ("?" + urlencode(params) if params else "")


def relevance(query, item):
    terms = tokens(query)
    overlap = terms & tokens(item["title"] + " " + item["excerpt"])
    return round(len(overlap) / max(len(terms), 1), 3)


def shingles(text):
    words = re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text).casefold())
    return set(zip(words, words[1:], words[2:], words[3:], words[4:]))


def rank(query, items):
    ranked = []
    seen = set()
    for item in sorted(items, key=lambda item: (item["kind"] != "article body", -len(item["excerpt"]))):
        canonical = canonical_url(item["url"])
        if canonical in seen:
            continue
        seen.add(canonical)
        domain = (urlsplit(item["url"]).hostname or "").removeprefix("www.")
        ranked.append({**item, "id": hashlib.sha256(canonical.encode()).hexdigest()[:16],
                       "relevance": relevance(query, item), "domain": domain,
                       "canonical_url": canonical, "stance": "unassessed"})

    parent = list(range(len(ranked)))

    def root(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    titles = [tokens(item["title"]) for item in ranked]
    excerpts = [tokens(item["excerpt"]) for item in ranked]
    passages = [shingles(item["excerpt"]) for item in ranked]
    links = []
    for i, item in enumerate(ranked):
        for j in range(i):
            reasons = set()
            if publisher_domain(item["domain"]) == publisher_domain(ranked[j]["domain"]):
                reasons.add("shared publisher domain")
            if titles[i] and (titles[i] == titles[j] or (
                min(len(titles[i]), len(titles[j])) >= 5
                and len(titles[i] & titles[j]) / len(titles[i] | titles[j]) >= .85
            )):
                reasons.add("matching headline")
            if min(len(excerpts[i]), len(excerpts[j])) >= 10 and (
                len(excerpts[i] & excerpts[j]) / len(excerpts[i] | excerpts[j]) >= .85
            ):
                reasons.add("matching article text")
            shorter = min(len(passages[i]), len(passages[j]))
            shared = len(passages[i] & passages[j])
            if shared >= 12 or (shorter >= 8 and shared >= 8 and shared / shorter >= .75):
                reasons.add("shared passage")
            if reasons:
                parent[root(j)] = root(i)
                links.append((i, reasons))

    domains = {}
    group_reasons = {}
    for index, item in enumerate(ranked):
        domains.setdefault(root(index), set()).add(item["domain"])
    for index, reasons in links:
        group_reasons.setdefault(root(index), set()).update(reasons)
    for index, item in enumerate(ranked):
        item["dependency_group"] = " / ".join(sorted(domains[root(index)]))
        item["dependency_reasons"] = sorted(group_reasons.get(root(index), ()))
    return sorted(ranked, key=lambda item: item["relevance"], reverse=True)


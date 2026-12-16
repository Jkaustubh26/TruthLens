"""Bounded discovery for Indian parliamentary claims from public indexes."""
import re
from threading import Lock
import time
from urllib.parse import parse_qs, urljoin, urlsplit

from lxml import etree, html

from .rank import tokens
from .url_import import import_article, read_public_page

PIB_INDEX = "https://www.pib.gov.in/allrelease.aspx?lang=1&reg=6"
PRS_INDEX = "https://prsindia.org/billtrack"
CHAMBER = re.compile(r"\b(?:lok sabha|rajya sabha|indian parliament|parliament of india)\b", re.I)
SEAT_CHANGES = re.compile(r"\b(?:seat[s]?|seating|strength|delimitation|constituenc(?:y|ies))\b", re.I)
LEGISLATION = re.compile(r"\b(?:bills?|acts?|amendments?|assent|ratif(?:ied|ication)|legislation|enact(?:ed|ment))\b", re.I)
PRS_SLUG = re.compile(r"/billtrack/[a-z0-9-]+/?")
PIB_PATHS = {"/pressrelesedetail.aspx", "/pressreleasedetail.aspx", "/pressreleasepage.aspx"}
PRS_LOCK = Lock()
prs_last_request = float("-inf")


def legislative_query(query):
    seat_action = re.search(r"\b(?:increase[sd]?|expand(?:s|ed)?|expansion|delimitation|ceiling|maximum|cap)\b", query, re.I)
    return bool(CHAMBER.search(query) and (LEGISLATION.search(query) or (SEAT_CHANGES.search(query) and seat_action)))


def prs_read(fetch, url):
    # PRS requests at least ten seconds between page fetches in robots.txt.
    global prs_last_request
    with PRS_LOCK:
        elapsed = time.monotonic() - prs_last_request
        if elapsed < 10:
            time.sleep(10 - elapsed)
        try:
            return fetch(url)
        finally:
            prs_last_request = time.monotonic()


def source_candidates(raw, index, query):
    try:
        parsed = html.fromstring(raw, parser=html.HTMLParser(encoding="utf-8"))
    except etree.LxmlError as exc:
        raise ValueError("Unreadable legislative index") from exc
    query_terms = tokens(query)
    seat_change = bool(SEAT_CHANGES.search(query))
    candidates = {}
    for anchor in parsed.xpath("//a[@href]"):
        title = " ".join(anchor.text_content().split())
        if not title:
            continue
        url = urlsplit(urljoin(index, anchor.get("href")))
        if (url.scheme != "https" or url.netloc != urlsplit(index).netloc or url.fragment):
            continue
        terms = tokens(title)
        if index == PIB_INDEX:
            prids = parse_qs(url.query).get("PRID", [])
            if url.path.lower() not in PIB_PATHS or len(prids) != 1 or not re.fullmatch(r"[0-9]{1,10}", prids[0]):
                continue
            target = f"https://www.pib.gov.in/PressReleseDetailm.aspx?PRID={prids[0]}&lang=2&reg=48"
        else:
            if not PRS_SLUG.fullmatch(url.path) or url.query:
                continue
            target = url.geturl()
        score = len(query_terms & terms)
        if SEAT_CHANGES.search(query) and "delimitation" in terms:
            score += 3
            if seat_change and index == PIB_INDEX and len(terms) <= 7:
                score += 3
            if index == PRS_INDEX and {"constitution", "amendment"} <= terms:
                score += 2
        if score >= 3:
            candidates.setdefault(target, (score, title))
    if not candidates:
        return None
    return max(candidates.items(), key=lambda item: item[1][0])


def legislative_articles(index, provider, query):
    is_prs = index == PRS_INDEX
    raw = prs_read(read_public_page, index) if is_prs else read_public_page(index)
    selected = source_candidates(raw, index, query)
    if selected is None:
        return []
    url, (_, title) = selected
    excerpt = prs_read(import_article, url) if is_prs else import_article(url)
    return [{"title": title, "url": url, "excerpt": excerpt, "provider": provider,
             "date": None, "kind": "article body"}]

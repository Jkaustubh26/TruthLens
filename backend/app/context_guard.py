"""Conservative post-checks for absolute scope/precision claims."""
import calendar
import re
from .rank import tokens

MONTHS = {name.lower(): number for number, name in enumerate(calendar.month_name) if name}
MONTHS.update({name.lower(): number for number, name in enumerate(calendar.month_abbr) if name})
MONTHS["sept"] = 9
MONTH = "|".join(sorted(MONTHS, key=len, reverse=True))
DAY = r"(?:0?[1-9]|[12]\d|3[01])"
YEAR = r"(?:18|19|20)\d{2}"
FULL_DATE = re.compile(
    rf"\b(?:(?P<day_first>{DAY})(?:st|nd|rd|th)?\s+(?P<month_after>{MONTH})\.?|"
    rf"(?P<month_first>{MONTH})\.?\s+(?P<day_after>{DAY})(?:st|nd|rd|th)?),?\s+(?P<year>{YEAR})\b",
    re.IGNORECASE,
)


def explicit_dates(text):
    return {
        (int(match["year"]), MONTHS[(match["month_first"] or match["month_after"]).lower()],
         int(match["day_first"] or match["day_after"]))
        for match in FULL_DATE.finditer(text)
    }


CHANGE_DIRECTIONS = {
    "increase": r"increas(?:e[sd]?|ing)|lengthen(?:s|ed|ing)?|rose|rise[sn]?|grew",
    "decrease": r"decreas(?:e[sd]?|ing)|shorten(?:s|ed|ing)?|reduc(?:e[sd]?|ing)|fell|drop(?:s|ped|ping)?",
}
DURATION = r"(?P<value>\d+(?:\.\d+)?)\s+(?P<unit>seconds?|minutes?|hours?|days?)"
DURATION_CHANGE = re.compile(
    rf"\b(?P<direction>{'|'.join(CHANGE_DIRECTIONS.values())})\b"
    rf"[^.!?;]{{0,100}}?\bby\s+(?P<approx>about\s+|approximately\s+|roughly\s+)?{DURATION}\b",
    re.IGNORECASE,
)


def supports_duration_change(claim, citations):
    change = DURATION_CHANGE.search(claim)
    if change is None:
        return True
    direction = next(pattern for pattern in CHANGE_DIRECTIONS.values()
                     if re.fullmatch(pattern, change["direction"], re.IGNORECASE))
    tolerance = 1 if change["approx"] else 0
    for citation in citations:
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", citation.quote):
            if not re.search(rf"\b(?:{direction})\b", sentence, re.IGNORECASE):
                continue
            for value in re.finditer(rf"\b{DURATION}\b", sentence, re.IGNORECASE):
                if (value["unit"].lower().rstrip("s") == change["unit"].lower().rstrip("s")
                        and abs(float(value["value"]) - float(change["value"])) <= tolerance):
                    return True
    return False


def guard_precision(claim,assessment):
    """Never let a general fact silently support a stronger precise/absolute statement."""
    if assessment.verdict!="supported": return assessment
    year_pattern = r"\b(?:18|19|20)\d{2}\b"
    asserted_years = set(re.findall(year_pattern, claim))
    cited_years = {year for citation in assessment.citations
                   for year in re.findall(year_pattern, citation.quote)}
    if asserted_years - cited_years:
        assessment.verdict = "insufficient"
        assessment.guard_note = "The citations did not substantiate the claim’s stated year."
        return assessment
    dates = explicit_dates(claim)
    cited_dates = set().union(*(explicit_dates(citation.quote) for citation in assessment.citations))
    if dates - cited_dates:
        assessment.verdict = "insufficient"
        assessment.guard_note = "The citations did not substantiate the claim’s exact calendar date."
        return assessment
    if not supports_duration_change(claim, assessment.citations):
        assessment.verdict = "insufficient"
        assessment.guard_note = "The citations did not substantiate the direction and size of the stated duration change."
        return assessment
    if re.search(r"\b(?:seats|members)\b", claim, re.IGNORECASE):
        number = r"([0-9]+(?:,[0-9]{3})*)"
        range_pattern = rf"\bfrom\s+{number}\s+to\s+{number}\b"
        stated_ranges = {tuple(value.replace(",", "") for value in pair)
                         for pair in re.findall(range_pattern, claim, re.IGNORECASE)}
        cited_ranges = {tuple(value.replace(",", "") for value in pair)
                        for citation in assessment.citations
                        for pair in re.findall(range_pattern, citation.quote, re.IGNORECASE)}
        if stated_ranges - cited_ranges:
            assessment.verdict = "insufficient"
            assessment.guard_note = "The citations did not substantiate both figures in the claimed seat change."
            return assessment
    lower=claim.casefold()
    target=re.search(r"\bexactly\s+(?:at|in|on)\s+(?:the\s+)?([^.!?]+)",lower)
    if target:
        target_terms=tokens(target.group(1))
        weaker=[]
        for c in assessment.citations:
            quote=c.quote.casefold()
            for match in re.finditer(r"\b(?:near|close to|around)\s+(?:the\s+)?([^,.;]+)",quote):
                comparable=tokens(match.group(1))
                if len(target_terms&comparable)>=2 and len(target_terms&comparable)/max(1,len(target_terms))>=.65:
                    weaker.append(c)
                    break
        if len({c.evidence_id for c in weaker})>=2:
            from .assessment import ContextFinding
            assessment.verdict="mixed"
            assessment.explanation="Precision check: the cited passages describe a nearby location, not the exact stated location."
            assessment.context_findings=[ContextFinding(evidence_id=weaker[0].evidence_id,quote=weaker[0].quote,dimension="location",observation="The cited location is qualified as near the target, not exactly at it.")]
            assessment.guard_note=assessment.explanation
            return assessment
        if not any("exactly" in c.quote.casefold() for c in assessment.citations):
            assessment.verdict="insufficient"
            assessment.guard_note="The claim asserts an exact location not explicitly supported by the retrieved citations."
    elif re.search(r"\b(?:all|every|never|always|only|entire)\b",lower):
        cues=set(re.findall(r"\b(?:all|every|never|always|only|entire)\b",lower))
        if not any(cues & tokens(c.quote) for c in assessment.citations):
            assessment.verdict="insufficient"
            assessment.guard_note="The cited evidence does not explicitly confirm the absolute scope of the claim."
    return assessment

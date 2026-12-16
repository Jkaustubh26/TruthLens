"""Verify a narrowly scoped seat-ceiling claim against explicit legislative text."""
import re

from .assessment import Assessment, Citation, ContextFinding

SEAT_RANGE = re.compile(r"\bfrom\s+(\d{2,5})\s+to\s+(\d{2,5})\b", re.I)
CEILING = re.compile(r"\b(?:maximum|ceiling|cap)\b", re.I)
SEATS = re.compile(r"\b(?:seats|members|strength)\b", re.I)
CHAMBER = re.compile(r"\blok sabha\b", re.I)
RECORD_RANGE = re.compile(
    r"\bthe maximum number of seats in Lok Sabha will be increased from (\d{2,5}) to (\d{2,5})\b",
    re.I,
)
RECORD_CAP = re.compile(r"\bthe Lok Sabha can have up to (\d{2,5}) members\b", re.I)
QUALIFIERS = re.compile(
    r"\b(?:not|never|already|now|currently|immediately|until|before|after|because|except|only|every|since|April"
    r"|Rajya Sabha|Assembly|election|vot(?:e|ed|es)|ratif(?:ied|ication)|defeated|withdrawn)\b",
    re.I,
)
ASSENT = re.compile(r"\bthe President gave assent on \d{1,2} [A-Za-z]+ (20\d{2})\b", re.I)


def legislative_seat_assess(claim, evidence):
    """Require the government cap and assent plus matching PRS analysis.

    This structured check concerns the aggregate legal cap and does not infer
    independence or use a general exception to the model's two-group rule.
    """
    stated = SEAT_RANGE.search(claim)
    if not (stated and CHAMBER.search(claim) and SEATS.search(claim) and not QUALIFIERS.search(claim)):
        return None
    # Named bill versions, dates, and other numeric qualifiers use normal assessment.
    if len(re.findall(r"\d+", claim)) != 2:
        return None
    official = next((item for item in evidence if item["provider"] == "PIB releases"
                     and "delimitation" in item["title"].casefold()), None)
    analysis = next((item for item in evidence if item["provider"] == "PRS Bill Track"
                     and "delimitation" in item["title"].casefold()), None)
    if official is None or analysis is None:
        return None

    cap = RECORD_CAP.search(official["excerpt"])
    assent = ASSENT.search(official["excerpt"])
    record = RECORD_RANGE.search(analysis["excerpt"])
    if not (cap and assent and record and assent[1] in analysis["title"] and cap[1] == record[2]):
        return None
    assent_paragraph = official["excerpt"].splitlines()
    if not any(assent[0] in line and "delimitation" in line.casefold() and CHAMBER.search(line)
               for line in assent_paragraph):
        return None
    start, end = record.groups()
    explicit_ceiling = bool(CEILING.search(claim))
    if stated[2] != end and not (explicit_ceiling and stated[1] == start):
        return None
    verdict = "mixed"
    if explicit_ceiling and stated[1] == start:
        verdict = "supported" if stated[2] == end else "contradicted"
    explanation = f"The legislative records raise the Lok Sabha’s legal ceiling from {start} to {end} seats."
    if verdict == "mixed":
        explanation += " The ceiling and the seat count after delimitation are separate figures."
        if stated[1] != start:
            explanation += f" The claimed starting figure of {stated[1]} does not match the earlier legal ceiling."
    if verdict == "contradicted":
        explanation += f" The cited amendment does not set a ceiling of {stated[2]} seats."
    analysis_sentence_start = analysis["excerpt"].rfind("\n", 0, record.start()) + 1
    analysis_sentence_end = analysis["excerpt"].find(".", record.end()) + 1
    quote = analysis["excerpt"][analysis_sentence_start:analysis_sentence_end].strip()
    if not (20 <= len(quote) <= 600):
        quote = record[0]
    official_quotes = [
        Citation(evidence_id=official["id"], quote=cap[0]),
        Citation(evidence_id=official["id"], quote=assent[0]),
    ]
    analysis_citation = Citation(evidence_id=analysis["id"], quote=quote)
    return Assessment(
        verdict=verdict,
        explanation=explanation,
        citations=[analysis_citation, *official_quotes],
        context_findings=[] if verdict == "supported" else [ContextFinding(
            evidence_id=analysis["id"], quote=quote, dimension="scope", observation=explanation,
        )],
    )

"""Conservative post-checks for absolute scope/precision claims."""
import re
from .rank import tokens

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

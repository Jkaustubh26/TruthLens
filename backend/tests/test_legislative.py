from copy import deepcopy

import pytest

from app.legislative import PIB_INDEX, PRS_INDEX, legislative_query, source_candidates
from app.legislative_assessment import legislative_seat_assess


def test_legislative_routing_and_index_bounds():
    query = "Indian Parliament seats will increase from 550 to 850 in Lok Sabha"
    assert legislative_query(query)
    assert not legislative_query("Lok Sabha constituency weather forecast")
    pib_index = b"""
        <a href="https://example.org/PressReleseDetail.aspx?PRID=111">Delimitation</a>
        <a href="/PressReleseDetail.aspx?PRID=123">Delimitation and Seat Allocation</a>
    """
    picked = source_candidates(pib_index, PIB_INDEX, query)
    assert picked[0] == "https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=123&lang=2&reg=48"
    prs_index = b"""
        <a href="/billtrack/other-bill-2026">Some other bill</a>
        <a href="/billtrack/bill-on-delimitation-2026">Constitution Amendment Bill on Delimitation</a>
    """
    assert source_candidates(prs_index, PRS_INDEX, query)[0].endswith("/bill-on-delimitation-2026")


@pytest.fixture
def records():
    return [
        {"id": "pib", "provider": "PIB releases", "title": "Delimitation package",
         "excerpt": "The delimitation bills passed the Lok Sabha and the President gave assent on 12 December 2026.\n"
                    "The Lok Sabha can have up to 850 members."},
        {"id": "prs", "provider": "PRS Bill Track", "title": "Amendment Bill 2026 on Delimitation",
         "excerpt": "The maximum number of seats in Lok Sabha will be increased from 550 to 850."},
    ]


@pytest.mark.parametrize("claim, verdict", [
    ("The Lok Sabha legal ceiling rose from 550 to 850 seats.", "supported"),
    ("Lok Sabha seats will increase from 550 to 850.", "mixed"),
    ("Lok Sabha seats will increase from 545 to 850.", "mixed"),
    ("Lok Sabha seats already increased from 550 to 850.", None),
    ("Lok Sabha seats will increase from 550 to 900.", None),
    ("The Lok Sabha legal ceiling increased from 550 to 900 seats.", "contradicted"),
    ("The 131st Amendment raises the Lok Sabha seat ceiling from 550 to 850.", None),
])
def test_scoped_seat_range(claim, verdict, records):
    result = legislative_seat_assess(claim, records)
    assert (result.verdict if result else None) == verdict
    if result:
        excerpts = {row["id"]: row["excerpt"] for row in records}
        assert all(c.quote in excerpts[c.evidence_id] for c in result.citations)


def test_legislative_range_requires_enactment_and_consistent_numbers(records):
    claim = "The Lok Sabha ceiling increased from 550 to 850 seats."
    for substitution in ("President withheld assent", "The Lok Sabha can have up to 900 members"):
        changed = deepcopy(records)
        old = "President gave assent" if "assent" in substitution else "The Lok Sabha can have up to 850 members"
        changed[0]["excerpt"] = changed[0]["excerpt"].replace(old, substitution)
        assert legislative_seat_assess(claim, changed) is None

def test_general_assessment_rejects_unsupported_seat_range():
    from app.assessment import Assessment, Citation
    from app.context_guard import guard_precision

    assessed = Assessment(verdict="supported", explanation="fixture", citations=[
        Citation(evidence_id="a", quote="The maximum seats in the chamber will increase from 550 to 850."),
        Citation(evidence_id="b", quote="The bill increases the previous ceiling of 550 seats."),
    ])
    result = guard_precision("The chamber will increase its maximum seats from 550 to 900.", assessed)
    assert result.verdict == "insufficient"

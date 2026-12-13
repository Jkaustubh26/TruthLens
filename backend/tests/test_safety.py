import json
from app.assessment import validate_assessment
from app.url_import import resolve_public
from app.main import app
from fastapi.testclient import TestClient
import pytest

@pytest.mark.parametrize("url",["https://127.0.0.1/a","https://localhost/a","http://example.org","https://example.org:444","https://user@example.org","https://169.254.169.254/a"])
def test_ssrf_rejected(url):
    with pytest.raises(ValueError): resolve_public(url)

def test_grounding():
    text="The literal excerpt contains enough text to cite."
    evidence=[{"id":"1","kind":"article body","excerpt":text,"dependency_group":"example"}]
    raw={"verdict":"supported","explanation":"test","citations":[{"evidence_id":"1","quote":text}]}
    assert validate_assessment(json.dumps(raw),evidence) is None
    raw["verdict"]="insufficient"
    assert validate_assessment(json.dumps(raw),evidence) is not None
    raw["citations"][0]["quote"]="Fabricated claim with many words"
    assert validate_assessment(json.dumps(raw),evidence) is None

def test_origin_blocked():
    with TestClient(app,base_url="http://127.0.0.1:8000") as c:
        assert c.get("/api/health",headers={"Origin":"https://evil.example"}).status_code==403
        assert c.get("/api/health").status_code==200


def test_big_request_and_untrusted_host():
    with TestClient(app,base_url="http://127.0.0.1:8000") as c:
        assert c.post("/api/investigations",content=b"x"*20000).status_code==413
        assert c.get("/api/health",headers={"Host":"evil.example"}).status_code==403

def test_url_import_private_blocked():
    with TestClient(app,base_url="http://127.0.0.1:8000") as c:
        assert c.post("/api/import",json={"url":"https://127.0.0.1/private"}).status_code==422

def test_resolve_span_ids():
    from app.assessment import build_spans,resolve_model
    evidence=[{"id":"a","kind":"article body","excerpt":"The lunar landing occurred in August of 2023.","dependency_group":"alpha","title":"first"},{"id":"b","kind":"article body","excerpt":"A second report notes a landing in August 2023.","dependency_group":"beta","title":"second"}]
    spans=build_spans("lunar landing August 2023",evidence)
    raw={"verdict":"supported","explanation":"fixture","citation_span_ids":["S1","S2"],"context_findings":[]}
    accepted=resolve_model(json.dumps(raw),evidence,spans)
    assert accepted and all(c.quote in next(x["excerpt"] for x in evidence if x["id"]==c.evidence_id) for c in accepted.citations)
    raw["citation_span_ids"]=["S1","S99"]
    assert resolve_model(json.dumps(raw),evidence,spans) is None

def test_abbreviated_date_span_kept():
    from app.assessment import build_spans
    e={"id":"nasa","kind":"article body","excerpt":"The lunar lander arrived on Aug. 23, 2023. Other text follows.","dependency_group":"nasa","title":"NASA"}
    assert any("Aug. 23, 2023" in s["quote"] for s in build_spans("lunar landed August 2023",[e]))

def test_exact_location_guard():
    from app.assessment import Assessment,Citation
    from app.context_guard import guard_precision
    a=Assessment(verdict="supported",explanation="fixture",citations=[Citation(evidence_id="1",quote="The lander landed near the lunar south pole."),Citation(evidence_id="2",quote="The spacecraft touched down near the lunar south pole.")])
    result=guard_precision("The lander landed exactly at the lunar south pole.",a)
    assert result.verdict=="mixed" and result.context_findings[0].dimension=="location"

def test_missing_topic_gate():
    from app.assessment import sufficient_spans
    spans=[{"source_group":"one","quote":"The lunar lander landed near the Moon south pole in August 2023."},{"source_group":"two","quote":"The lunar lander landed near the Moon south pole on August 23, 2023."}]
    assert sufficient_spans("The lunar lander landed on the Moon in 2024.",spans)
    assert not sufficient_spans("The lunar lander hosted an undisclosed operational restaurant.",spans)

def test_supported_year_requires_a_citation_with_that_year():
    from app.assessment import Assessment, Citation
    from app.context_guard import guard_precision

    assessment = Assessment(verdict="supported", explanation="Example",
                            citations=[Citation(evidence_id="s1", quote="The spacecraft made its first landing in July 1969.")])
    assert guard_precision("The spacecraft made its first landing in July 1972.", assessment).verdict == "insufficient"


def test_timeline_span_retains_heading_date():
    from app.assessment import build_spans

    excerpt = "July 20, 1969\n10:56 pm ET\nNeil Armstrong took his first steps on the Moon."
    evidence = [{"id": "timeline", "title": "Timeline", "kind": "article body",
                 "dependency_group": "museum", "excerpt": excerpt}]
    spans = build_spans("Neil Armstrong first stepped on the Moon in 1972.", evidence)
    assert any("July 20, 1969" in span["quote"] and "first steps" in span["quote"] for span in spans)
    assert all(span["quote"] in excerpt for span in spans)

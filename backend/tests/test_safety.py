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
    with TestClient(app) as c:
        assert c.get("/api/health",headers={"Origin":"https://evil.example"}).status_code==403
        assert c.get("/api/health").status_code==200

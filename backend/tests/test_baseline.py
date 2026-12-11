import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.rank import rank, claims
from app.retrieval import safe_link
def test_scheme():
    assert not safe_link("javascript:alert(1)")
    assert not safe_link("https://user@example.org")
    assert safe_link("https://example.org/story")
def test_dedup():
    a={"title":"Moon rock","excerpt":"Test only","url":"https://example.org/a","provider":"fixture","date":None,"kind":"fixture"}
    out=rank("Moon rock",[a,a,{**a,"url":"https://other.org/a"}])
    assert len(out)==2 and out[0]["dependency_group"]==out[1]["dependency_group"]
    assert out[0]["stance"]=="unassessed"
def test_unicode():
    assert len(claims("भारत है। महाराष्ट्र आहे।"))==2
def test_rank():
    assert rank("test",[])==[]


def test_dependency_transitive_and_tracking():
    a={"title":"Moon mission landing confirmed today by engineers","excerpt":"Fixture","url":"https://one.example/a","provider":"fixture","date":None,"kind":"fixture"}
    b={**a,"url":"https://two.example/a"}
    c={**a,"title":"Different article but same publisher","url":"https://two.example/b"}
    duplicate={**a,"url":"https://one.example/a?utm_source=test"}
    results=rank("moon mission",[a,b,c,duplicate])
    assert len(results)==3
    assert len({x["dependency_group"] for x in results})==1


def test_model_claim_extraction_rejects_fabrication():
    from app.claim_extractor import validate_extraction
    text="Moon mission landed. The event happened in August."
    assert validate_extraction('{"claims":["Moon mission landed."]}',text)==["Moon mission landed."]
    assert validate_extraction('{"claims":["Moon mission was destroyed."]}',text) is None

def test_publisher_subdomains_grouped():
    a={"title":"Fixture story A","excerpt":"One","url":"https://a.example.org/1","provider":"fixture","date":None,"kind":"fixture"}
    b={**a,"title":"Fixture story B","url":"https://news.example.org/2"}
    assert len({e["dependency_group"] for e in rank("fixture",[a,b])})==1

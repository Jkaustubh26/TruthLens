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


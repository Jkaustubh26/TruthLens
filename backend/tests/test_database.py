from app.database import Repository,Evidence,Claim,ClaimEvidence,JobEvent
from sqlalchemy.orm import Session
from sqlalchemy import select
import json,sqlite3

def test_additive_migration_and_persisted_events(tmp_path):
    path=tmp_path/"history.sqlite3"
    old={"id":"old","input":{"text":"Old saved claim."},"stage":"complete","claims":["Old saved claim."],"providers":[],"evidence":[],"assessment":"Insufficient assessed evidence","explanation":"legacy"}
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE investigations (id TEXT PRIMARY KEY,payload TEXT,created TEXT)")
        db.execute("INSERT INTO investigations VALUES (?,?,?)",("old",json.dumps(old),"1800000000"))
    repo=Repository(path);repo.initialize()
    assert repo.get("old")["input"]["text"]=="Old saved claim."
    assert repo.events("old",0)==[]  # never fabricate prior events
    assert list((tmp_path/"backup").glob("*.sqlite3"))
    d={"id":"new","input":{"text":"New factual claim."},"stage":"queued","assessment":"Pending"}
    repo.save("new",d)
    d["stage"]="extracting";repo.save("new",d)
    d["stage"]="retrieving";d["claims"]=["New factual claim."];repo.save("new",d)
    d["stage"]="assessing";d["evidence"]=[{"id":"e","title":"Example fixture","url":"https://example.org/a","canonical_url":"example.org/a","excerpt":"This is a generated unit-test fixture only.","provider":"fixture","kind":"article body","dependency_group":"example.org","relevance":.5}];repo.save("new",d)
    d.update(stage="complete",assessment="Insufficient",verdict="insufficient");repo.save("new",d)
    assert [i for i,_ in repo.events("new",0)]==[1,2,3,4,5]
    with Session(repo.engine) as s:
        assert s.scalar(select(Evidence).where(Evidence.investigation_id=="new")) is not None
        assert s.scalar(select(ClaimEvidence)) is not None
    repo.initialize()
    assert repo.get("new")["stage"]=="complete"

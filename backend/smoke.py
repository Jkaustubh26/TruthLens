import json,time
from fastapi.testclient import TestClient
from app.main import app
with TestClient(app,base_url="http://127.0.0.1:8000") as c:
    start=time.perf_counter()
    response=c.post("/api/investigations",json={"text":"Chandrayaan 3 Moon landing","region":"","candidate_urls":["https://en.wikipedia.org/wiki/Chandrayaan-3"]})
    assert response.status_code==202, response.text
    id=response.json()["id"]
    with c.stream("GET",f"/api/investigations/{id}/events") as stream:
        events=[json.loads(line[6:]) for line in stream.iter_lines() if line.startswith("data: ")]
    result=c.get(f"/api/investigations/{id}").json()
    assert result["stage"]=="complete"
    assert id in [x["id"] for x in c.get("/api/investigations").json()]
    print(json.dumps({"id":id,"rest":response.status_code,"sse_events":len(events),"stage":result["stage"],"providers":result["providers"],"unique_leads":len(result["evidence"]),"assessment":result["assessment"],"elapsed_ms":round((time.perf_counter()-start)*1000)},ensure_ascii=False,indent=2))



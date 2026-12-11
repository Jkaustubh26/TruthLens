"""Real HTTP/SSE test with a temporary Uvicorn process (public provider calls)."""
import json,subprocess,sys,time
import httpx
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=subprocess.Popen([sys.executable,"-m","uvicorn","app.main:app","--app-dir",str(root/"backend"),"--host","127.0.0.1","--port","8000"],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    with httpx.Client(base_url="http://127.0.0.1:8000",timeout=150,trust_env=False) as c:
        for _ in range(80):
            if p.poll() is not None: raise RuntimeError("API process exited")
            try:
                if c.get("/api/v1/health").status_code==200: break
            except httpx.HTTPError: time.sleep(.2)
        page=c.get("/")
        assert page.status_code==200 and "TruthLens" in page.text
        start=time.perf_counter()
        r=c.post("/api/v1/investigations",json={"input_type":"text","content":"Chandrayaan-3 landed near the south pole of the Moon on August 23, 2023.","candidate_urls":["https://science.nasa.gov/mission/chandrayaan-3/"]})
        assert r.status_code==202
        id=r.json()["investigation_id"]; events=[]; sequences=[]
        with c.stream("GET",f"/api/v1/investigations/{id}/events") as stream:
            assert stream.status_code==200
            for line in stream.iter_lines():
                if line.startswith("id: "): sequences.append(int(line[4:]))
                if line.startswith("data: "):
                    result=json.loads(line[6:]); events.append({"stage":result["stage"],"providers":len(result["providers"]),"elapsed_ms":round((time.perf_counter()-start)*1000)})
        assert result["stage"]=="complete" and len(events)>=5
        assert sequences==list(range(1,len(events)+1))
        assert c.get(f"/api/v1/investigations/{id}/report").status_code==200
        assert c.get(f"/api/v1/investigations/{id}/claims").json()
        assert isinstance(c.get(f"/api/v1/investigations/{id}/evidence").json(),list)
        assert c.get(f"/api/v1/investigations/{id}").json()["id"]==id
        print(json.dumps({"ui_http_status":page.status_code,"events":events,"sequences":sequences,"sources":result["providers"],"unique_leads":len(result["evidence"]),"assessment":result["assessment"]},indent=2))
finally:
    p.terminate()
    p.wait(timeout=10)





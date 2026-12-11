"""Real HTTP/SSE test with a temporary Uvicorn process (public provider calls)."""
import json,subprocess,sys,time
import httpx
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=subprocess.Popen([sys.executable,"-m","uvicorn","app.main:app","--app-dir",str(root/"backend"),"--host","127.0.0.1","--port","8000"],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    with httpx.Client(base_url="http://127.0.0.1:8000",timeout=60,trust_env=False) as c:
        for _ in range(80):
            if p.poll() is not None: raise RuntimeError("API process exited")
            try:
                if c.get("/api/health").status_code==200: break
            except httpx.HTTPError: time.sleep(.2)
        page=c.get("/")
        assert page.status_code==200 and "TruthLens" in page.text
        start=time.perf_counter()
        r=c.post("/api/investigations",json={"text":"Chandrayaan 3 Moon landing"})
        assert r.status_code==202
        id=r.json()["id"]; events=[]
        with c.stream("GET",f"/api/investigations/{id}/events") as stream:
            assert stream.status_code==200
            for line in stream.iter_lines():
                if line.startswith("data: "):
                    result=json.loads(line[6:]); events.append({"stage":result["stage"],"providers":len(result["providers"]),"elapsed_ms":round((time.perf_counter()-start)*1000)})
        assert result["stage"]=="complete" and len(events)>1
        assert c.get(f"/api/investigations/{id}").json()["id"]==id
        print(json.dumps({"ui_http_status":page.status_code,"events":events,"sources":result["providers"],"unique_leads":len(result["evidence"]),"assessment":result["assessment"]},indent=2))
finally:
    p.terminate()
    p.wait(timeout=10)


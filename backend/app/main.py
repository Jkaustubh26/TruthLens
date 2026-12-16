"""Thin REST/SSE interface for the TruthLens modular monolith."""
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4
from threading import Lock
import asyncio,json
import httpx
from fastapi import FastAPI,HTTPException,BackgroundTasks,Request as HttpRequest,Header
from fastapi.responses import StreamingResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from .database import Repository
from .orchestrator import InvestigationOrchestrator
from .schemas import LegacyRequest,CreateInvestigation,Accepted,Snapshot,ImportRequest,ImportResult,EvidenceLead,LinkResult
from .state import TERMINAL
from .media import router as media_router
from .url_import import import_article
from .link_inspection import inspect_link

repo=Repository(Path(__file__).resolve().parents[1]/"truthlens.sqlite3")
orchestrator=InvestigationOrchestrator(repo)
queue_lock=Lock()
@asynccontextmanager
async def lifespan(app):
    repo.initialize()
    app.state.media_worker=asyncio.Semaphore(1)
    yield
app=FastAPI(title="TruthLens",version="0.1.0",lifespan=lifespan)
@app.middleware("http")
async def restrict_local(request:HttpRequest,call_next):
    if request.headers.get("host") not in {"127.0.0.1:8000","localhost:8000","127.0.0.1:5173","localhost:5173"}:
        return JSONResponse({"detail":"Local interface only"},status_code=403)
    origin=request.headers.get("origin")
    if origin and origin not in {"http://localhost:5173","http://127.0.0.1:5173","http://localhost:8000","http://127.0.0.1:8000"}:
        return JSONResponse({"detail":"Untrusted origin"},status_code=403)
    if request.method=="POST" and request.url.path in {"/api/investigations","/api/import","/api/v1/investigations","/api/v1/import","/api/v1/links/inspect"}:
        payload=bytearray()
        async for chunk in request.stream():
            payload.extend(chunk)
            if len(payload)>16_384:return JSONResponse({"detail":"Request body too large"},status_code=413)
        request._body=bytes(payload)
    return await call_next(request)

def get(id):
    result=repo.get(id)
    if result is None:raise HTTPException(404,"Investigation not found")
    return result
def queue(req,tasks):
    id=uuid4().hex
    data={"id":id,"input":req.model_dump(),"stage":"queued","claims":[],"providers":[],"evidence":[],"assessment":"Pending","explanation":"","verdict":"pending"}
    with queue_lock:
        if repo.active_count()>=8: raise HTTPException(429,"Too many queued investigations; wait for a job to finish")
        repo.save(id,data)
    tasks.add_task(orchestrator.run,id,data)
    return id

@app.post("/api/import",response_model=ImportResult)
@app.post("/api/v1/import",response_model=ImportResult)
def import_url(request:ImportRequest):
    try:
        article=import_article(request.url)
        return {"url":request.url,"article":article,"note":"Review extracted text and select a factual claim before searching."}
    except Exception:raise HTTPException(422,"Could not retrieve article under public URL, robots and content restrictions")
@app.post("/api/v1/links/inspect", response_model=LinkResult)
def check_link(request: ImportRequest):
    try:
        return inspect_link(request.url)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/api/health")
@app.get("/api/v1/health")
def health():return {"status":"ok","mode":"local","uploads":True,"assessment":"local-optional"}
@app.get("/api/v1/health/models")
def model_health():
    try:
        with httpx.Client(timeout=2,trust_env=False) as client:
            response=client.get("http://127.0.0.1:11434/api/tags");response.raise_for_status()
            names={model["name"] for model in response.json().get("models",[])}
        return {"ollama":"ok","qwen3:4b":"available" if "qwen3:4b" in names else "unavailable","qwen3:1.7b":"available" if "qwen3:1.7b" in names else "unavailable"}
    except (ValueError,httpx.HTTPError,KeyError): return {"ollama":"unavailable","qwen3:4b":"unavailable","qwen3:1.7b":"unavailable"}
@app.get("/api/v1/health/providers")
def provider_health():
    rows=repo.history()
    return {"scope":"latest observed investigation; not a live health probe","providers":rows[0]["providers"] if rows else []}
@app.post("/api/investigations",status_code=202)
def create_legacy(req:LegacyRequest,tasks:BackgroundTasks):
    return {"id":queue(req,tasks)}
@app.post("/api/v1/investigations",status_code=202,response_model=Accepted)
def create(req:CreateInvestigation,tasks:BackgroundTasks):
    id=queue(req.legacy(),tasks)
    return Accepted(investigation_id=id,id=id)
@app.get("/api/investigations",response_model=list[Snapshot])
@app.get("/api/v1/investigations",response_model=list[Snapshot])
def history():return repo.history()
@app.get("/api/investigations/{id}",response_model=Snapshot)
@app.get("/api/v1/investigations/{id}",response_model=Snapshot)
def result(id:str):return get(id)
@app.get("/api/v1/investigations/{id}/claims",response_model=list[str])
def claim_list(id:str):return get(id)["claims"]
@app.get("/api/v1/investigations/{id}/evidence",response_model=list[EvidenceLead])
def evidence_list(id:str):return get(id)["evidence"]
@app.get("/api/v1/investigations/{id}/report",response_model=Snapshot)
def report(id:str):
    data=get(id)
    if data["stage"] not in TERMINAL:raise HTTPException(409,"Investigation is not complete")
    return data
@app.get("/api/investigations/{id}/events")
@app.get("/api/v1/investigations/{id}/events")
async def events(id:str,last_event_id:str|None=Header(default=None)):
    initial=get(id)
    try: after=max(0,int(last_event_id or 0))
    except ValueError:after=0
    async def stream():
        cursor=after
        idle_polls = 0
        while True:
            batch=await asyncio.to_thread(repo.events,id,cursor)
            if batch:
                for seq,raw in batch:
                    yield f"id: {seq}\ndata: {raw}\n\n"
                    cursor=seq
                    if json.loads(raw)["stage"] in TERMINAL:return
            else:
                data=await asyncio.to_thread(repo.get,id)
                if data and data["stage"] in TERMINAL:
                    # Legacy snapshots predate event logging; send current state only.
                    yield "data: "+json.dumps(data,ensure_ascii=False)+"\n\n"
                    return
                idle_polls += 1
                if idle_polls >= 50:
                    yield ": keepalive\n\n"
                    idle_polls = 0
            await asyncio.sleep(.3)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

app.include_router(media_router)
dist=Path(__file__).resolve().parents[2]/"frontend"/"dist"
if dist.is_dir():app.mount("/",StaticFiles(directory=str(dist),html=True),name="frontend")

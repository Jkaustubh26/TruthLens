from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4
import asyncio, json, time
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request as HttpRequest
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, Text, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from .retrieval import discover
from .rank import rank
from .claim_extractor import extract
from .url_import import import_article
from .assessment import local_assess
from .media import router as media_router

class Base(DeclarativeBase): pass
class Investigation(Base):
    __tablename__="investigations"
    id:Mapped[str]=mapped_column(String(32),primary_key=True)
    payload:Mapped[str]=mapped_column(Text)
    created:Mapped[str]=mapped_column(String(32))
engine=create_engine("sqlite:///"+str(Path(__file__).resolve().parents[1]/"truthlens.sqlite3"),connect_args={"check_same_thread":False})
class Request(BaseModel):
    text:str=Field(min_length=3,max_length=1500)
    region:str=Field(default="",max_length=100)
    date:str=Field(default="",max_length=40)
    source:str=Field(default="",max_length=200)
    candidate_urls:list[str]=Field(default_factory=list,max_length=2)

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield
app=FastAPI(title="TruthLens",lifespan=lifespan)
@app.middleware("http")
async def restrict_local(request:HttpRequest,call_next):
    if request.headers.get("host") not in {"127.0.0.1:8000","localhost:8000","127.0.0.1:5173","localhost:5173"}:
        return JSONResponse({"detail":"Local interface only"},status_code=403)
    origin=request.headers.get("origin")
    if origin and origin not in {"http://localhost:5173","http://127.0.0.1:5173","http://localhost:8000","http://127.0.0.1:8000"}:
        return JSONResponse({"detail":"Untrusted origin"},status_code=403)
    if request.method=="POST" and request.url.path in {"/api/investigations","/api/import"}:
        payload=bytearray()
        async for chunk in request.stream():
            payload.extend(chunk)
            if len(payload)>16_384: return JSONResponse({"detail":"Request body too large"},status_code=413)
        request._body=bytes(payload)
    return await call_next(request)
def save(id,data):
    with Session(engine) as s:
        row=s.get(Investigation,id)
        if row: row.payload=json.dumps(data,ensure_ascii=False)
        else: s.add(Investigation(id=id,payload=json.dumps(data,ensure_ascii=False),created=str(time.time())))
        s.commit()
def get(id):
    with Session(engine) as s:
        row=s.get(Investigation,id)
        if not row: raise HTTPException(404,"Investigation not found")
        return json.loads(row.payload)

def investigate(id,data):
    try:
        data["stage"]="extracting"; save(id,data)
        data["claims"],data["extractor"]=extract(data["input"]["text"])
        data["stage"]="retrieving"; save(id,data)
        query=" ".join(data["claims"][:1]+[data["input"]["region"]]).strip()[:220]
        data["query"]=query
        def progress(name,status):
            data["providers"].append(status); save(id,data)
        items,_=discover(query,progress)
        for url in data["input"].get("candidate_urls",[]):
            start=time.perf_counter()
            try:
                if len(url)>2048: raise ValueError("URL too long")
                excerpt=import_article(url)
                items.append({"title":url,"url":url,"excerpt":excerpt,"provider":"User URL","date":None,"kind":"article body"})
                status={"provider":"User URL","state":"ok","count":1}
            except Exception as exc:
                status={"provider":"User URL","state":"unavailable","count":0,"error":type(exc).__name__}
            status["elapsed_ms"]=round((time.perf_counter()-start)*1000)
            progress("User URL",status)
        data["evidence"]=rank(query,items)
        data["stage"]="assessing"; save(id,data)
        data["assessment"]="Insufficient assessed evidence"
        data["explanation"]="These are retrieved leads, not verified support or contradiction. No grounded stance assessment was accepted for the first claim."
        model_result=local_assess(data["claims"][0] if data["claims"] else data["input"]["text"],data["evidence"],{k:data["input"][k] for k in ("region","date","source")})
        if model_result:
            assessment,model=model_result
            data["assessment"]="Provisional: "+assessment.verdict.capitalize()
            data["explanation"]="Provisional local assessment of the first claim; literal citation validation passed. Human review of relevance and stance is still required."
            data["citations"]=[c.model_dump() for c in assessment.citations]
            if assessment.guard_note: data["explanation"] += " "+assessment.guard_note
            data["model"]=model
            data["context_findings"]=[c.model_dump() for c in assessment.context_findings]
        data["stage"]="complete"
    except Exception:
        data["stage"]="failed"; data["explanation"]="Investigation failed; no truth verdict was issued."
    save(id,data)

class ImportRequest(BaseModel):
    url:str=Field(min_length=10,max_length=2048)

@app.post("/api/import")
def import_url(request:ImportRequest):
    try:
        article=import_article(request.url)
        return {"url":request.url,"article":article,"note":"Review extracted text and select a factual claim before searching."}
    except Exception:
        raise HTTPException(422,"Could not retrieve article under public URL, robots and content restrictions")

@app.get("/api/health")
def health(): return {"status":"ok","mode":"local","uploads":True,"assessment":"local-optional"}
@app.post("/api/investigations",status_code=202)
def create(req:Request,tasks:BackgroundTasks):
    id=uuid4().hex
    data={"id":id,"input":req.model_dump(),"stage":"queued","claims":[],"providers":[],"evidence":[],"assessment":"Pending","explanation":""}
    save(id,data); tasks.add_task(investigate,id,data)
    return {"id":id}
@app.get("/api/investigations")
def history():
    with Session(engine) as s:
        return [json.loads(r.payload) for r in s.scalars(select(Investigation).order_by(Investigation.created.desc()).limit(50))]
@app.get("/api/investigations/{id}")
def result(id:str): return get(id)
@app.get("/api/investigations/{id}/events")
async def events(id:str):
    get(id)
    async def stream():
        previous=None
        for _ in range(600):
            data=get(id); serialized=json.dumps(data,ensure_ascii=False)
            if serialized!=previous:
                yield "data: "+serialized+"\n\n"; previous=serialized
            if data["stage"] in ("complete","failed"): break
            await asyncio.sleep(.5)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-cache"})




# Serve the built local UI without requiring a separate development server.
app.include_router(media_router)
from fastapi.staticfiles import StaticFiles
dist=Path(__file__).resolve().parents[2]/"frontend"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=str(dist),html=True),name="frontend")








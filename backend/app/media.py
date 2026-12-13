import asyncio,json,sys
from pathlib import Path
from fastapi import APIRouter,Request,HTTPException
router=APIRouter()
@router.post("/api/media/image")
@router.post("/api/v1/media/image")
async def image(request:Request):
    async with request.app.state.media_worker:
        return await _image(request)
async def _image(request:Request):
    # Bound bodies before parsing; raw upload is never stored.
    data=bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data)>11_300_000: raise HTTPException(413,"Image payload too large")
    try:
        payload=json.loads(data)
        if not isinstance(payload,dict) or not isinstance(payload.get("image"),str) or (payload.get("candidate") is not None and not isinstance(payload["candidate"],str)):
            raise ValueError()
        language = payload.get("language", "en")
        if language not in ("en", "hi", "mr"):
            raise ValueError()
    except (ValueError,TypeError): raise HTTPException(422,"Invalid image payload")
    proc=await asyncio.create_subprocess_exec(sys.executable,"-m","app.media_worker",cwd=str(Path(__file__).resolve().parents[1]),stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
    try:
        stdout,_=await asyncio.wait_for(proc.communicate(json.dumps({"image":payload["image"],"candidate":payload.get("candidate"),"language":language}).encode()),20)
    except asyncio.TimeoutError:
        proc.kill(); await proc.wait(); raise HTTPException(408,"Image analysis timed out")
    if proc.returncode!=0: raise HTTPException(422,"Invalid, oversized or unsupported image")
    return json.loads(stdout)


@router.post("/api/media/video")
@router.post("/api/v1/media/video")
async def video(request:Request):
    async with request.app.state.media_worker:
        return await _video(request)
async def _video(request:Request):
    data=bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data)>22_400_000: raise HTTPException(413,"Video upload too large")
    try:
        payload=json.loads(data)
        if not isinstance(payload,dict) or not isinstance(payload.get("video"),str): raise ValueError()
    except (TypeError,ValueError): raise HTTPException(422,"Invalid video payload")
    proc=await asyncio.create_subprocess_exec(sys.executable,"-m","app.video_worker",cwd=str(Path(__file__).resolve().parents[1]),stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
    try:
        stdout,_=await asyncio.wait_for(proc.communicate(json.dumps({"video":payload["video"]}).encode()),60)
    except asyncio.TimeoutError:
        proc.kill(); await proc.wait(); raise HTTPException(408,"Video analysis timed out")
    if proc.returncode!=0: raise HTTPException(422,"Invalid or unsupported MP4 video")
    return json.loads(stdout)

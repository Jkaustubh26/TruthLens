"""Bounded MP4 analysis worker. No URL input, external refs, or model downloads."""
import base64,io,json,os,sys,tempfile,subprocess,time
from pathlib import Path
import imageio_ffmpeg
from PIL import Image
import numpy as np
from .media_worker import phash
LIMIT=16*1024*1024

def ffmpeg(args,timeout=12):
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-hide_banner","-loglevel","error","-protocol_whitelist","file,pipe","-threads","2","-max_alloc","67108864"]+args
    return subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=False)

def analyze(value):
    raw=base64.b64decode(value,validate=True)
    if len(raw)>LIMIT or len(raw)<16 or raw[4:8]!=b"ftyp":
        raise ValueError("Only MP4 files up to 16 MiB are accepted")
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp); source=folder/"input.mp4";source.write_bytes(raw)
        options=["-f","mov","-enable_drefs","0","-probesize","2000000","-analyzeduration","3000000","-i",str(source)]
        # First 15 seconds at most; no full-video decoding. Three thumbnails at nominal 0,5,10s.
        p=ffmpeg(options+["-t","15","-map","0:v:0","-an","-sn","-dn","-vf","fps=1/5:start_time=0,scale=480:480:force_original_aspect_ratio=decrease","-frames:v","3","-y",str(folder/"frame%02d.png")])
        frames=[]
        for i,file in enumerate(sorted(folder.glob("frame*.png"))):
            with Image.open(file) as image:
                arr=np.array(image.convert("RGB"))
                bits=phash(arr)
            frames.append({"nominal_seconds":i*5,"phash":"".join("1" if x else "0" for x in bits),"thumbnail":"data:image/png;base64,"+base64.b64encode(file.read_bytes()).decode()})
        if not frames: raise ValueError("No video frames extracted")
        transcript={"state":"unavailable","text":"","note":"Set TRUTHLENS_WHISPER_MODEL to a downloaded local faster-whisper model directory."}
        model=os.getenv("TRUTHLENS_WHISPER_MODEL")
        if model and Path(model).is_dir():
            wav=folder/"audio.wav"
            audio=ffmpeg(options+["-t","15","-map","0:a:0","-vn","-sn","-dn","-ac","1","-ar","16000","-y",str(wav)])
            if audio.returncode==0 and wav.exists():
                try:
                    from faster_whisper import WhisperModel
                    wm=WhisperModel(str(Path(model).resolve()),device="cpu",compute_type="int8",local_files_only=True,cpu_threads=2)
                    segments,_=wm.transcribe(str(wav),beam_size=1)
                    transcript={"state":"ok","text":" ".join(s.text.strip() for s in segments)[:1500],"note":"First 15 seconds only; review transcription before querying."}
                except Exception: transcript={"state":"unavailable","text":"","note":"Local model inference failed"}
            else: transcript={"state":"unavailable","text":"","note":"No readable audio track"}
        return {"frames":frames,"transcript":transcript,"note":"Partial visual analysis: first 15 seconds only. Frames are sampling leads, not proof of context."}

if __name__=="__main__":
    try: print(json.dumps(analyze(json.load(sys.stdin)["video"])))
    except Exception:
        print(json.dumps({"error":"Invalid or unsupported video"}));sys.exit(1)



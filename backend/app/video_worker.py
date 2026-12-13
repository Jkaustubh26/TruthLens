"""Bounded MP4 analysis worker. No URL input, external refs, or model downloads."""
import base64,json,os,re,sys,tempfile,subprocess,time
from pathlib import Path
import imageio_ffmpeg
from PIL import Image
import numpy as np
from .media_worker import phash
LIMIT=16*1024*1024

def ffmpeg(args,timeout=12,loglevel="error"):
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-hide_banner","-loglevel",loglevel,"-protocol_whitelist","file,pipe","-threads","2","-max_alloc","67108864"]+args
    return subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=False)

def analyze(value):
    raw=base64.b64decode(value,validate=True)
    if len(raw)>LIMIT or len(raw)<16 or raw[4:8]!=b"ftyp":
        raise ValueError("Only MP4 files up to 16 MiB are accepted")
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp); source=folder/"input.mp4";source.write_bytes(raw)
        options=["-f","mov","-enable_drefs","0","-probesize","2000000","-analyzeduration","3000000","-i",str(source)]
        started = time.perf_counter()
        # Keep actual presentation times relative to the start of the video stream.
        filters = "setpts=PTS-STARTPTS,trim=end=15,select='gte(t,5*selected_n)',scale=480:480:force_original_aspect_ratio=decrease,showinfo"
        sampled = ffmpeg(options + ["-t", "15", "-map", "0:v:0", "-an", "-sn", "-dn",
                                    "-vf", filters, "-fps_mode", "vfr", "-frames:v", "3",
                                    "-y", str(folder / "frame%02d.png")], loglevel="info")
        timestamps = re.findall(rb"\bn:\s*\d+\s+pts:\s*-?\d+\s+pts_time:([\d.eE+-]+)", sampled.stderr)
        files = sorted(folder.glob("frame*.png"))
        if sampled.returncode or not files or len(files) != len(timestamps):
            raise ValueError("No timestamped frames extracted")
        frames = []
        for file, timestamp in zip(files, timestamps):
            with Image.open(file) as image:
                bits = phash(np.array(image.convert("RGB")))
            seconds = round(float(timestamp), 3)
            frames.append({"nominal_seconds": seconds, "timestamp_seconds": seconds,
                           "phash": "".join("1" if bit else "0" for bit in bits),
                           "thumbnail": "data:image/png;base64," + base64.b64encode(file.read_bytes()).decode()})
        frame_ms = round((time.perf_counter() - started) * 1000)
        audio_started = time.perf_counter()
        transcript={"state":"unavailable","text":"","note":"Set TRUTHLENS_WHISPER_MODEL to a downloaded local faster-whisper model directory."}
        model=os.getenv("TRUTHLENS_WHISPER_MODEL")
        if model and Path(model).is_dir():
            wav=folder/"audio.wav"
            audio=ffmpeg(options+["-t","15","-map","0:a:0","-vn","-sn","-dn","-ac","1","-ar","16000","-y",str(wav)])
            if audio.returncode==0 and wav.exists():
                try:
                    from faster_whisper import WhisperModel
                    wm=WhisperModel(str(Path(model).resolve()),device="cpu",compute_type="int8",local_files_only=True,cpu_threads=2)
                    segments,info=wm.transcribe(str(wav),beam_size=1)
                    entries = []
                    remaining = 1500
                    for segment in segments:
                        text = segment.text.strip()[:remaining]
                        if not text:
                            continue
                        entries.append({"start": round(max(0, min(15, segment.start)), 3),
                                        "end": round(max(0, min(15, segment.end)), 3), "text": text})
                        remaining -= len(text) + 1
                        if remaining <= 0 or len(entries) >= 60:
                            break
                    transcript = {"state": "ok" if entries else "no_speech",
                                  "language": info.language, "segments": entries,
                                  "text": " ".join(entry["text"] for entry in entries),
                                  "note": "Review the extracted speech before searching." if entries else "No speech was transcribed."}
                except Exception: transcript={"state":"unavailable","text":"","note":"Local model inference failed"}
            else: transcript={"state":"unavailable","text":"","note":"No readable audio track"}
        return {"frames": frames, "transcript": transcript,
                "metrics": {"frame_extraction_ms": frame_ms,
                            "audio_analysis_ms": round((time.perf_counter() - audio_started) * 1000),
                            "clip_bytes": len(raw), "sample_window_seconds": 15},
                "note": "Samples come from the first 15 seconds. Use them to search for source footage and context."}

if __name__=="__main__":
    try: print(json.dumps(analyze(json.load(sys.stdin)["video"])))
    except Exception:
        print(json.dumps({"error":"Invalid or unsupported video"}));sys.exit(1)

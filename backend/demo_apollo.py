"""Reproduce the local Apollo 11 caption verification demo."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess

import httpx
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / ".tools" / "demo"
ARCHIVE = "https://commons.wikimedia.org/wiki/File:One_Small_Step_-_NASA.webm"
DOWNLOAD = "https://upload.wikimedia.org/wikipedia/commons/3/3e/One_Small_Step_-_NASA.webm"
ARCHIVE_SHA256 = "b5c5aed12227844dfa623a969333a71308c41e195d631e544cd240e58517bd05"
CAPTION = "Neil Armstrong took his first step on the Moon during Apollo 11 in July 1972."
CANDIDATES = [
    "https://www.nasa.gov/missions/apollo/apollo-11/apollo-11-mission-overview/",
    "https://airandspace.si.edu/explore/stories/apollo-missions/apollo-11-moon-landing/apollo-11-timeline",
]


def prepare_clip():
    DEMO.mkdir(parents=True, exist_ok=True)
    original = DEMO / "apollo11-original.webm"
    if not original.exists():
        content = bytearray()
        with httpx.stream("GET", DOWNLOAD, timeout=20, follow_redirects=False,
                          headers={"User-Agent": "TruthLens/0.1 public-domain demo"}) as response:
            response.raise_for_status()
            for chunk in response.iter_bytes():
                content.extend(chunk)
                if len(content) > 5 * 1024 * 1024:
                    raise ValueError("Archive exceeds the demo download limit")
        if hashlib.sha256(content).hexdigest() != ARCHIVE_SHA256:
            raise ValueError("Archive does not match the documented source hash")
        original.write_bytes(content)
    with original.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != ARCHIVE_SHA256:
            raise ValueError("Local source does not match the documented archive")
    clip = DEMO / "apollo11-first-step.mp4"
    subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error", "-ss", "37", "-i", str(original),
        "-t", "15", "-map", "0:v:0", "-map", "0:a:0", "-vf", "scale=640:-2",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", "-y", str(clip),
    ], check=True, timeout=30)
    return clip


def run_demo(clip):
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=150, trust_env=False) as client:
        media = client.post("/api/v1/media/video", json={
            "video": base64.b64encode(clip.read_bytes()).decode("ascii"),
        }).raise_for_status().json()
        frames = [{key: frame[key] for key in ("timestamp_seconds", "phash")} for frame in media["frames"]]
        if len(frames) < 2 or not media["transcript"].get("segments"):
            raise RuntimeError("Demo requires timestamped frames and a local Whisper transcript")
        job = client.post("/api/v1/investigations", json={
            "input_type": "text", "content": CAPTION,
            "context": {"language": "en", "source": ARCHIVE},
            "candidate_urls": CANDIDATES,
        }).raise_for_status().json()
        route = "/api/v1/investigations/" + job["investigation_id"]
        with client.stream("GET", route + "/events") as stream:
            stream.raise_for_status()
            for line in stream.iter_lines():
                if line.startswith("data: ") and json.loads(line[6:])["stage"] in {"complete", "failed"}:
                    break
        report = client.get(route + "/report").raise_for_status().json()

    if report["stage"] != "complete" or report["claims"] != [CAPTION]:
        raise RuntimeError("The caption investigation did not complete as expected")
    result, = report["claim_results"]
    evidence = {lead["id"]: lead for lead in report["evidence"]}
    citations = []
    for citation in result["citations"]:
        lead = evidence[citation["evidence_id"]]
        if citation["quote"] not in lead["excerpt"]:
            raise RuntimeError("A citation failed the exact excerpt check")
        citations.append({**citation, "url": lead["url"], "group": lead["dependency_group"]})
    summary = {
        "caption_kind": "Intentionally misleading demonstration caption",
        "caption": CAPTION,
        "archive": ARCHIVE,
        "archive_offset_seconds": 37,
        "report_url": "http://127.0.0.1:8000" + route + "/report",
        "frames": frames,
        "transcript": media["transcript"],
        "metrics": media["metrics"],
        "verdict": result["verdict"],
        "model": result.get("model"),
        "citations": citations,
        "evidence_count": len(result["evidence_scores"]),
        "providers": report["providers"],
    }
    (DEMO / "apollo11-result.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=True))
    dated_groups = {cite["group"] for cite in citations if "1969" in cite["quote"]}
    if result["verdict"] not in {"contradicted", "mixed", "insufficient"} or len(dated_groups) < 2:
        raise RuntimeError("Expected the caption to be flagged with 1969 citations from two source groups")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-only", action="store_true", help="Generate the upload clip without contacting the app")
    args = parser.parse_args()
    clip = prepare_clip()
    print(clip, flush=True)
    if not args.prepare_only:
        run_demo(clip)

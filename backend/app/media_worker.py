"""Isolated subprocess image analysis. Only JPEG/PNG/WebP; no network."""
import sys,json,base64,io,hashlib,warnings,tempfile,subprocess,shutil
from pathlib import Path
from PIL import Image, ImageOps
import cv2
import numpy as np
MAX_BYTES=4*1024*1024
MAX_PIXELS=12_000_000
Image.MAX_IMAGE_PIXELS=MAX_PIXELS

def decode(value):
    raw=base64.b64decode(value,validate=True)
    if len(raw)>MAX_BYTES: raise ValueError("Image exceeds 4 MiB limit")
    with warnings.catch_warnings():
        warnings.simplefilter("error",Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(raw)) as im:
            if im.format not in {"JPEG","PNG","WEBP"} or getattr(im,"n_frames",1)!=1 or im.width*im.height>MAX_PIXELS:
                raise ValueError("Unsupported or oversized image")
            fmt=im.format; size=im.size; im.verify()
        with Image.open(io.BytesIO(raw)) as im:
            im=ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((1600,1600))
            array=np.array(im)
    return array,{"sha256":hashlib.sha256(raw).hexdigest(),"format":fmt,"width":size[0],"height":size[1]}

def phash(array):
    gray=cv2.cvtColor(array,cv2.COLOR_RGB2GRAY)
    small=cv2.resize(gray,(32,32),interpolation=cv2.INTER_AREA).astype(np.float32)
    dct=cv2.dct(small)[:8,:8].flatten()
    bits=dct[1:]>np.median(dct[1:])
    return bits
def compare(a,b):
    hamming=int(np.count_nonzero(phash(a)!=phash(b)))
    sift=cv2.SIFT_create(nfeatures=1000)
    ka,da=sift.detectAndCompute(cv2.cvtColor(a,cv2.COLOR_RGB2GRAY),None)
    kb,db=sift.detectAndCompute(cv2.cvtColor(b,cv2.COLOR_RGB2GRAY),None)
    good=[]; inliers=0
    if da is not None and db is not None and len(db)>=2:
        pairs=cv2.BFMatcher().knnMatch(da,db,k=2)
        good=[x[0] for x in pairs if len(x)==2 and x[0].distance<.75*x[1].distance]
        if len(good)>=4:
            src=np.float32([ka[m.queryIdx].pt for m in good]).reshape(-1,1,2)
            dst=np.float32([kb[m.trainIdx].pt for m in good]).reshape(-1,1,2)
            _,mask=cv2.findHomography(src,dst,cv2.RANSAC,5.0,maxIters=1000)
            if mask is not None: inliers=int(mask.sum())
    if min(len(ka), len(kb)) < 4:
        note = "Too few features for geometric comparison. This can happen with smooth or blurred images."
    elif inliers < 4:
        note = "No geometric match was established for this pair."
    else:
        note = "Geometric alignment was found. Confirm provenance and context with source evidence."
    return {"phash_distance_63_bits": hamming, "sift_good_matches": len(good),
            "ransac_inliers": inliers, "source_keypoints": len(ka),
            "candidate_keypoints": len(kb), "note": note}
OCR_LANGUAGES = {"en": "eng", "hi": "hin", "mr": "mar"}

def ocr(array, language="en"):
    code = OCR_LANGUAGES[language]
    executable=shutil.which("tesseract")
    if not executable: return {"state":"unavailable","text":"","note":"Tesseract not found on PATH"}
    args = [executable]
    packs = Path(__file__).resolve().parents[2] / ".tools" / "tessdata"
    if (packs / f"{code}.traineddata").is_file():
        args += ["--tessdata-dir", str(packs)]
    with tempfile.TemporaryDirectory() as tmp:
        filename=Path(tmp)/"image.png"
        Image.fromarray(array).save(filename)
        try:
            result=subprocess.run([*args, str(filename), "stdout", "-l", code], capture_output=True, timeout=8)
            if result.returncode != 0:
                return {"state": "unavailable", "text": "", "note": f"Tesseract could not load or use the {code} language data."}
            return {"state": "ok", "text": result.stdout.decode("utf-8", errors="replace")[:1500]}
        except subprocess.TimeoutExpired: return {"state":"timeout","text":""}
def analyze(payload):
    a,metadata=decode(payload["image"])
    result={"metadata":metadata,"ocr":ocr(a, payload.get("language", "en")),"comparison":None}
    if payload.get("candidate"):
        b,second=decode(payload["candidate"])
        result["candidate_metadata"]=second
        result["comparison"] = compare(a, b)
        result["comparison"]["identical_bytes"] = metadata["sha256"] == second["sha256"]
    return result
if __name__=="__main__":
    try: print(json.dumps(analyze(json.load(sys.stdin)),ensure_ascii=True))
    except Exception:
        print(json.dumps({"error":"Invalid, oversized or unsupported image"}))
        sys.exit(1)

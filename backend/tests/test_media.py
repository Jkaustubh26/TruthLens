import base64, io
from PIL import Image
import pytest
from app.media_worker import decode, compare, analyze

def fixture_image():
    image=Image.new("RGB",(128,128),"white")
    for x in range(15,100):
        for y in range(15,100):
            if ((x//8)^(y//8))&1: image.putpixel((x,y),(0,0,0))
    stream=io.BytesIO();image.save(stream,format="PNG")
    return base64.b64encode(stream.getvalue()).decode()

def test_same_image():
    value=fixture_image()
    a,meta=decode(value)
    assert meta["format"]=="PNG" and meta["width"]==128
    result=compare(a,a)
    assert result["phash_distance_63_bits"]==0
    assert result["sift_good_matches"]>=result["ransac_inliers"]

def test_invalid_image():
    with pytest.raises(Exception): decode(base64.b64encode(b"not an image").decode())

def test_api_image():
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app,base_url="http://127.0.0.1:8000") as client:
        result=client.post("/api/media/image",json={"image":fixture_image(),"candidate":fixture_image()})
        assert result.status_code==200,result.text
        assert result.json()["comparison"]["phash_distance_63_bits"]==0
        assert result.json()["comparison"]["identical_bytes"] is True
        assert client.post("/api/media/image",json={"image":"bad"}).status_code==422
        assert client.post("/api/media/image",json={"image":fixture_image(),"language":"eng+osd"}).status_code==422

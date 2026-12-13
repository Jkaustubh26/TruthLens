import base64,subprocess
import imageio_ffmpeg
from app.video_worker import analyze
from fastapi.testclient import TestClient
from app.main import app

def test_video_fixture(tmp_path):
    path=tmp_path/"fixture.mp4"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-hide_banner","-loglevel","error","-f","lavfi","-i","testsrc=size=160x120:rate=10","-t","6","-pix_fmt","yuv420p","-y",str(path)],check=True,timeout=15)
    encoded=base64.b64encode(path.read_bytes()).decode()
    with TestClient(app,base_url="http://127.0.0.1:8000") as client:
        response=client.post("/api/media/video",json={"video":encoded})
        assert response.status_code==200,response.text
        frames = response.json()["frames"]
        assert [frame["timestamp_seconds"] for frame in frames] == [0.0, 5.0]
        assert response.json()["metrics"]["clip_bytes"] == path.stat().st_size
        assert all(f["thumbnail"].startswith("data:image/png;base64,") for f in response.json()["frames"])
        assert client.post("/api/media/video",json={"video":"bad"}).status_code==422

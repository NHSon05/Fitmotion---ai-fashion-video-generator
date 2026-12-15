"""Loopback-only UI. Only the configured SSH destination can receive a job."""
import json
import os
import subprocess
import sys
from pathlib import Path
from threading import Lock
from typing import Literal

from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

ROOT = Path(__file__).resolve().parents[1]
SSH = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
       "-o", "ConnectTimeout=8", "--", os.getenv("MAGIC_GPU", "magic-gpu")]
WORKER = "cd /workspace/Magic-TryOn && .venv/bin/python studio/worker.py"
VIDEO = ROOT / "datasets/person/ViViD/upper_body/videos/1219222_detail.mp4"
CLOTH = ROOT / "datasets/garment/upper_body/cloth/01430_00.jpg"
busy = Lock()
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


@app.middleware("http")
async def local_requests(request: Request, call_next):
    if request.method == "POST":
        if request.headers.get("origin") != f"http://{request.headers['host']}" or request.headers.get("x-tryon") != "1":
            return Response(status_code=403)
        size = request.headers.get("content-length", "")
        if not size.isdecimal() or int(size) > 73 * 1024**2 or "transfer-encoding" in request.headers:
            return Response(status_code=413)
    response = await call_next(request)
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.get("/")
def index():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.get("/favicon.ico")
@app.get("/apple-touch-icon.png")
@app.get("/apple-touch-icon-precomposed.png")
def icon():
    return FileResponse(ROOT / "asset/tryon_icon_1.png", headers={"Cache-Control": "max-age=86400"})


@app.get("/setup")
def setup():
    return FileResponse(Path(__file__).with_name("README.md"), media_type="text/plain")


@app.get("/sample/{kind}")
def sample(kind: Literal["video", "cloth"]):
    return FileResponse(VIDEO if kind == "video" else CLOTH)


def run_worker(data=None, *, local=False):
    if local:
        command = [sys.executable, str(ROOT / "studio/worker.py"), "--mac"]
    else:
        command = [*SSH, WORKER + (" --check" if data is None else "")]
    try:
        run = subprocess.run(command, input=data or b"", capture_output=True,
                             timeout=60 if data is None else 3600)
    except subprocess.TimeoutExpired:
        raise HTTPException(504, "Hết thời gian chờ. Kiểm tra tiến trình trên GPU trước khi thử lại.")
    if run.returncode:
        log = run.stderr.decode(errors="replace").strip()
        print(log, flush=True)
        if local and "ModuleNotFoundError" in log:
            raise HTTPException(503, "Cài thư viện Mac bằng .venv-mac/bin/python -m pip install -r studio/requirements-local.txt và cài Detectron2 theo Hướng dẫn.")
        if not local and run.returncode == 255:
            if "Could not resolve hostname" in log:
                raise HTTPException(503, f"Mac chưa tìm thấy máy ‘{SSH[-1]}’. Kiểm tra HostName trong ~/.ssh/config hoặc xem hướng dẫn kết nối GPU.")
            raise HTTPException(503, f"Chưa kết nối được SSH. Kiểm tra ‘ssh {SSH[-1]}’ trong Terminal trên Mac.")
        raise HTTPException(502, log.splitlines()[-1][:400] if log else "GPU đã dừng xử lý. Xem Terminal trên Mac.")
    return run.stdout


@app.post("/check")
def check():
    return {"gpu": run_worker().decode().strip()}


@app.post("/render")
def render(video: UploadFile | None = None, cloth: UploadFile | None = None,
           category: Literal["upper_body", "lower_body", "dresses"] = Form("upper_body"),
           seconds: int = Form(1, ge=1, le=4), description: str = Form("", max_length=400),
           engine: Literal["mac", "cloud"] = Form("mac")):
    if not busy.acquire(blocking=False):
        raise HTTPException(409, "GPU đang xử lý một video khác.")
    try:
        if engine == "mac" and (category != "upper_body" or seconds != 1):
            raise HTTPException(400, "Mac 1.3B hỗ trợ thử áo trong 1 giây.")
        if category != "upper_body" and not cloth:
            raise HTTPException(400, "Hãy chọn ảnh trang phục phù hợp với vùng cần thay.")
        if video and not 0 < video.size <= 64 * 1024**2 or cloth and not 0 < cloth.size <= 8 * 1024**2:
            raise HTTPException(413, "Video tối đa 64 MB, ảnh tối đa 8 MB. Tệp không được trống.")
        clip = video.file.read() if video else b""
        image = cloth.file.read() if cloth else b""
        if clip and clip[4:8] != b"ftyp" or image and not image.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")):
            raise HTTPException(400, "Chọn video MP4 và ảnh JPG hoặc PNG hợp lệ.")
        meta = dict(category=category, seconds=seconds, description=description.strip(), video_bytes=len(clip))
        result = run_worker(json.dumps(meta).encode() + b"\n" + clip + image, local=engine == "mac")
        if result[4:8] != b"ftyp":
            raise HTTPException(502, "Máy GPU chưa trả về MP4 hợp lệ.")
        return Response(result, media_type="video/mp4", headers={"Cache-Control": "no-store"})
    finally:
        busy.release()

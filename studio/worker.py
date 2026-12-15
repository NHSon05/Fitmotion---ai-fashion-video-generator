"""One isolated Mac or Linux job. Stdout carries only the result."""
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
CUSTOM = ROOT / "inference/customize"
DENSE = CUSTOM / "detectron2/projects/DensePose"
WEIGHTS = ROOT / "weights/MagicTryOn_14B_V1"
MAC_WEIGHTS = ROOT / "weights/MagicTryOn_1.3B"
GARMENTS = ROOT / "datasets/garment/upper_body"
SAMPLE = ROOT / "datasets/person/ViViD/upper_body"
FPS = 16
MAC_FPS = 8


def check_gpu():
    import torch
    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        raise RuntimeError("GPU CUDA hỗ trợ BF16 chưa sẵn sàng.")
    for name in ("config.json", "diffusion_pytorch_model.safetensors", "Wan2.1_VAE.pth",
                 "models_t5_umt5-xxl-enc-bf16.pth", "models_clip_open-clip-xlm-roberta-large-vit-huge-14.pth",
                 "google/umt5-xxl"):
        if not (WEIGHTS / name).exists():
            raise FileNotFoundError(f"Thiếu {WEIGHTS / name}")
    return torch.cuda.get_device_name()


def frames(path, seconds, start=0, *, fps=FPS, edge=512):
    import cv2
    import imageio_ffmpeg
    import numpy as np

    # Resample by timestamps, then pad the model input to 4n+1 without slowing the clip.
    reader = imageio_ffmpeg.read_frames(str(path), input_params=["-ss", str(start), "-protocol_whitelist", "file,pipe", "-f", "mov"],
                                      output_params=["-vf", f"fps={fps}", "-frames:v", str(seconds * fps)])
    try:
        width, height = next(reader)["size"]
        if width * height > 4096 * 2160 or min(width, height) < 64:
            raise ValueError("Kích thước video không phù hợp. Chọn video tối đa 4K.")
        scale = min(1, edge / max(width, height))
        size = tuple(max(16, round(x * scale / 16) * 16) for x in (width, height))
        clip = [cv2.resize(np.frombuffer(raw, np.uint8).reshape(height, width, 3), size,
                           interpolation=cv2.INTER_AREA) for raw in reader]
    finally:
        reader.close()
    if len(clip) < 5:
        raise ValueError("Video quá ngắn hoặc không đọc được.")
    length = len(clip)
    clip.extend([clip[-1]] * ((1 - length) % 4))
    return clip, length


def prepare(folder, meta, video, cloth, *, mac=False):
    from PIL import Image, ImageOps
    import numpy as np

    category, seconds = meta["category"], meta["seconds"]
    if mac and (category != "upper_body" or seconds != 1):
        raise ValueError("Mac 1.3B hỗ trợ thử áo trong 1 giây.")
    if category not in ("upper_body", "lower_body", "dresses") or not 1 <= seconds <= 4:
        raise ValueError("Thông số video không hợp lệ.")
    source = SAMPLE / "videos/1219222_detail.mp4"
    if video:
        source = folder / "source.mp4"
        source.write_bytes(video)
    # Skip the sample’s fade-in consistently across its four streams.
    settings = dict(fps=MAC_FPS, edge=256) if mac else {}
    clip, length = frames(source, seconds, 0 if video else 0.8, **settings)
    if not video and category == "upper_body":
        masked, mask, pose = [frames(SAMPLE / name / source.name, seconds, 0.8, **settings)[0]
                              for name in ("agnostic", "agnostic_mask", "densepose")]
    else:
        for name in ("humanparsing/parsing_atr.onnx", "humanparsing/parsing_lip.onnx",
                     "openpose/ckpts/body_pose_model.pth"):
            if not (CUSTOM / "gen_mask/ckpt" / name).is_file():
                raise FileNotFoundError(f"Thiếu inference/customize/gen_mask/ckpt/{name}")
        images = folder / "images"
        images.mkdir()
        for i, rgb in enumerate(clip):
            Image.fromarray(rgb).save(images / f"{i:04}.png")
        try:
            subprocess.run([sys.executable, CUSTOM / "gen_mask/app_mask.py", "--folder", folder,
                            "--category", category], check=True)
        except subprocess.CalledProcessError:
            raise ValueError("Không tạo được vùng trang phục. Chọn video một người, thấy rõ thân trên và hai tay ngay từ đầu.") from None
        subprocess.run([sys.executable, DENSE / "apply_net.py", "show",
                        DENSE / "configs/densepose_rcnn_R_50_FPN_s1x.yaml",
                        "https://dl.fbaipublicfiles.com/densepose/densepose_rcnn_R_50_FPN_s1x/165712039/model_final_162be9.pkl",
                        images, folder, "dp_segm", *(["--opts", "MODEL.DEVICE", "cpu"] if mac else [])], check=True)
        mask, masked, pose = [], [], []
        for i, frame in enumerate(clip):
            region = np.array(Image.open(folder / f"mask/{i:04}_mask.png").convert("RGB"))
            if not region.any():
                raise ValueError(f"Không tìm thấy vùng trang phục ở khung hình {i + 1}.")
            mask.append(region)
            masked.append(np.where(region >= 128, np.uint8(127), frame))
            pose.append(np.array(Image.open(folder / f"image-densepose/{i:04}.png").convert("RGB")))

    if cloth:
        if not mac and not (CUSTOM / "AniLines/weights/detail.pth").is_file():
            raise FileNotFoundError("Thiếu inference/customize/AniLines/weights/detail.pth")
        from io import BytesIO
        garment, line = folder / "cloth.png", folder / "line.png"
        with Image.open(BytesIO(cloth), formats=("JPEG", "PNG")) as img:
            if min(img.size) < 32 or max(img.size) > 8192 or img.width * img.height > 24000000:
                raise ValueError("Ảnh trang phục quá nhỏ hoặc quá lớn.")
            rgba = ImageOps.exif_transpose(img).convert("RGBA")
            rgba.thumbnail((1024, 1024))
            background = Image.new("RGB", rgba.size, "white")
            background.paste(rgba, mask=rgba.getchannel("A"))
            background.save(garment)
        if mac:
            # shortcut: approximate garment outlines until AniLines is available on Mac.
            import cv2
            edges = cv2.Canny(np.asarray(background.convert("L")), 60, 140)
            Image.fromarray(255 - edges).save(line)
        else:
            subprocess.run([sys.executable, "infer.py", "--dir_in", garment, "--dir_out", line],
                           cwd=CUSTOM / "AniLines", check=True)
        caption = {"upper_body": "the reference top", "lower_body": "the reference bottoms",
                   "dresses": "the reference dress"}[category]
    else:
        garment = GARMENTS / "cloth/01430_00.jpg"
        line = GARMENTS / "cloth_anilines" / garment.name
        captions = json.loads((GARMENTS / "caption_qwen.json").read_text())
        caption = next(c["describe"] for c in captions if c["name"] == garment.name)
    return (clip, masked, mask, pose), length, str(garment), str(line), meta["description"] or caption


def render(folder, meta, video, cloth, *, mac=False):
    sources, length, garment, line, caption = prepare(folder, meta, video, cloth, mac=mac)
    from inference.video_tryon import predict_video_tryon_customize as model
    pipeline, generator = model.load_mac_pipeline(MAC_WEIGHTS) if mac else model.load_cuda_pipeline()
    fps = MAC_FPS if mac else FPS
    height, width = sources[0][0].shape[:2]
    result, *_ = model.generate(*sources, garment, line, caption, [height, width], len(sources[0]), fps, True,
                               pipeline=pipeline, generator=generator, steps=10 if mac else model.num_inference_steps)
    if not result.isfinite().all():
        raise RuntimeError("Model tạo giá trị không hợp lệ. Hãy kiểm tra phiên bản PyTorch.")
    output = folder / "result.mp4"
    model.save_videos_grid(result[:, :, :length], str(output), fps=fps, rescale=False)
    return output.read_bytes()


if __name__ == "__main__":
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    with os.fdopen(os.dup(1), "wb") as output:
        os.dup2(2, 1)
        mac = sys.argv[1:] == ["--mac"]
        if mac:
            from studio.download_mac import MODELS
            if any(not (MAC_WEIGHTS / f).is_file() for _, files in MODELS.values() for f in files):
                raise FileNotFoundError("Chưa đủ model 1.3B. Chạy .venv-mac/bin/python studio/download_mac.py")
        else:
            gpu = check_gpu()
        if sys.argv[1:] == ["--check"]:
            output.write(gpu.encode())
        else:
            meta = json.loads(sys.stdin.buffer.readline(8192))
            with TemporaryDirectory() as work:
                output.write(render(Path(work), meta, sys.stdin.buffer.read(meta["video_bytes"]),
                                    sys.stdin.buffer.read(), mac=mac))

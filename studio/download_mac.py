"""Download the 1.3B transformer and its shared Wan components only."""
import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DEST = Path(__file__).resolve().parents[1] / "weights/MagicTryOn_1.3B"
MODELS = {
    "MagicTryOn-1.3B": ("115d410f6d66236a03734940e2f44c9c79bcac25", (
        "config.json", "diffusion_pytorch_model.safetensors")),
    "MagicTryOn": ("15ecbb02f884f183b7f8f499acf764468daf01a2", (
        "Wan2.1_VAE.pth", "models_t5_umt5-xxl-enc-bf16.pth",
        "models_clip_open-clip-xlm-roberta-large-vit-huge-14.pth",
        "google/umt5-xxl/spiece.model", "google/umt5-xxl/tokenizer.json",
        "google/umt5-xxl/special_tokens_map.json", "google/umt5-xxl/tokenizer_config.json")),
}
CURL = ["curl", "-fsSL", "--retry", "4", "--connect-timeout", "20"]


def download(item):
    url, info = item
    path = DEST / info["rfilename"]
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".part")
    candidate = path if path.exists() else partial
    if candidate == partial and (not partial.exists() or partial.stat().st_size < info["size"]):
        print("Downloading", path.name, flush=True)
        subprocess.run([*CURL, "-C", "-", "-o", partial, url], check=True)
    with candidate.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != info["lfs"]["sha256"]:
            raise ValueError(f"SHA-256 mismatch: {candidate}")
    if candidate == partial:
        partial.rename(path)
    print("Verified", path.name, flush=True)


if __name__ == "__main__":
    jobs = []
    for name, (revision, files) in MODELS.items():
        repo = f"LuckyLiGY/{name}"
        api = f"https://huggingface.co/api/models/{repo}/revision/{revision}?blobs=true"
        meta = json.loads(subprocess.check_output([*CURL, api]))
        by_name = {entry["rfilename"]: entry for entry in meta["siblings"]}
        for file in files:
            jobs.append((f"https://huggingface.co/{repo}/resolve/{revision}/{file}", by_name[file]))
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(download, jobs))

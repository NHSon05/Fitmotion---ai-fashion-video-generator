#!/usr/bin/env python3
"""Run one inference command unchanged and write experiments/<id>/record.json beside its log."""
import argparse
import ast
import hashlib
import json
import platform
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[4]
MANIFEST = PROJECT / ".claude/skills/model-weight-manager/references/manifest.json"
SETTINGS = {"GPU_memory_mode", "ulysses_degree", "ring_degree", "enable_teacache", "teacache_threshold",
            "num_skip_start_steps", "teacache_offload", "config_path", "model_name", "sampler_name",
            "transformer_path", "vae_path", "lora_path", "guidance_scale", "seed", "num_inference_steps",
            "lora_weight", "save_path", "use_repaint", "no_all_frame", "cloth_id_book", "video_id", "subdir",
            "video_length", "fps", "start_frame", "end_frame"}


def output_of(*command):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=60, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def settings(script):
    """Literal parameters assigned in the script. The upstream scripts have no CLI flags."""
    found = {}
    for node in ast.walk(ast.parse(script.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in SETTINGS:
            try:
                found.setdefault(node.targets[0].id, ast.literal_eval(node.value))
            except ValueError:
                pass
    return found


def poll_vram(stop, peak):
    while not stop.wait(1):
        used = output_of("nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits")
        if used is None:
            return
        for index, value in enumerate(used.splitlines()):
            peak[str(index)] = max(peak.get(str(index), 0), int(value))


def snapshot(folder):
    return {p: p.stat().st_mtime_ns for p in folder.rglob("*") if p.is_file()} if folder.is_dir() else {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    parser.add_argument("--weights", choices=json.loads(MANIFEST.read_text()), required=True)
    parser.add_argument("--gpu-usd-per-hour", type=float, help="price shown at deployment")
    parser.add_argument("--outputs", type=Path, default=Path("samples"))
    parser.add_argument("--records", type=Path, default=PROJECT / "experiments")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="-- python <script> ...")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("give the command after --")

    start = datetime.now(timezone.utc)
    folder = args.records / f"{start:%Y%m%dT%H%M%SZ}-{args.name}"
    folder.mkdir(parents=True)
    scripts = [Path(part) for part in command if part.endswith(".py") and Path(part).is_file()]
    diff = output_of("git", "diff", "HEAD")
    if diff:
        (folder / "code.diff").write_text(diff + "\n")
    pinned = json.loads(MANIFEST.read_text())[args.weights]
    record = {
        "name": args.name, "started_utc": start.isoformat(), "command": command,
        "code": {"commit": output_of("git", "rev-parse", "HEAD"), "remote": re.sub(r"//[^/@]+@", "//", output_of("git", "remote", "get-url", "origin") or ""),
                 "dirty": bool(output_of("git", "status", "--porcelain")),
                 "scripts": {str(s): {"sha256": hashlib.sha256(s.read_bytes()).hexdigest(), "settings": settings(s)} for s in scripts}},
        "weights": {"name": args.weights, "repo": pinned["repo"], "revision": pinned["revision"], "license": pinned["license"]},
        "environment": {"platform": platform.platform(),
                        "packages": (output_of(command[0], "-m", "pip", "freeze") or "").splitlines(),
                        "gpu": output_of("nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader")},
    }
    before, peak, stop = snapshot(args.outputs), {}, threading.Event()
    poller = threading.Thread(target=poll_vram, args=(stop, peak), daemon=True)
    poller.start()
    clock, process = time.monotonic(), None
    try:
        with (folder / "run.log").open("w", encoding="utf-8") as log:
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
            for line in process.stdout:
                sys.stdout.write(line)
                log.write(line)
                log.flush()
        code = process.wait()
    except KeyboardInterrupt:
        process.terminate()
        code = process.wait()
    seconds = time.monotonic() - clock
    stop.set()
    poller.join()
    new = sorted(p for p, stamp in snapshot(args.outputs).items() if before.get(p) != stamp)
    record.update({
        "exit_code": code, "duration_seconds": round(seconds, 1),
        "peak_vram_mib": peak or None,  # whole device, sampled once a second
        "gpu_usd_per_hour": args.gpu_usd_per_hour,
        "estimated_gpu_usd": None if args.gpu_usd_per_hour is None else round(seconds / 3600 * args.gpu_usd_per_hour, 4),
        "outputs": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in new},
        "quality": None,  # filled in by fashion-video-evaluator
    })
    (folder / "record.json").write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"exit {code}, {seconds:.0f} s, {len(new)} outputs -> {folder / 'record.json'}")
    return code


if __name__ == "__main__":
    sys.exit(main())

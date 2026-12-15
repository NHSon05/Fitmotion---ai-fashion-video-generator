#!/usr/bin/env python3
"""Check that the four video streams of one try-on line up before spending GPU time."""
import argparse
import sys

import cv2
import numpy as np


def read(path):
    capture = cv2.VideoCapture(path)
    fps, frames = capture.get(cv2.CAP_PROP_FPS), []
    while (item := capture.read())[0]:
        frames.append(item[1])
    capture.release()
    if not frames:
        sys.exit(f"FAIL  cannot read {path}")
    return fps, frames


def check(streams, min_frames=1):
    """Return (errors, notes) for {name: (fps, frames)} with video, agnostic, mask, densepose."""
    errors, notes = [], []
    facts = {name: (frames[0].shape[:2], len(frames), round(fps, 2)) for name, (fps, frames) in streams.items()}
    if len(set(facts.values())) > 1:
        errors.append(f"size, frame count or fps differ: {facts}")
    (height, width), count, fps = facts["video"]
    if height % 16 or width % 16:
        notes.append(f"{width}x{height} is not a multiple of 16 (VAE 8 x patch 2)")
    if count < min_frames:
        errors.append(f"{count} frames, the script needs {min_frames}")
    if (count - 1) % 4:
        notes.append(f"{count} frames: the scripts keep {(count - 1) // 4 * 4 + 1} (4n+1)")
    masks = [frame[..., 0] >= 128 for frame in streams["mask"][1]]
    empty = [i for i, mask in enumerate(masks) if not mask.any()]
    if empty:
        errors.append(f"empty mask in frames {empty[:10]}")
    if not errors:
        areas = np.array([mask.mean() for mask in masks])
        jumps = np.flatnonzero(np.abs(np.diff(areas)) > 0.25 * areas[:-1]) + 1
        if len(jumps):
            notes.append(f"mask area changes by over 25% at frames {jumps[:10].tolist()}: look for flicker")
        if any((frame.max(axis=2) - frame.min(axis=2)).max() < 10 for frame in streams["densepose"][1]):
            notes.append("a DensePose frame has no coloured body parts")
        gap = np.mean([np.abs(a.astype(int) - b).mean(axis=2)[~m].mean() for a, b, m in
                       zip(streams["video"][1], streams["agnostic"][1], masks) if not m.all()])
        notes.append(f"video/agnostic difference outside the mask: {gap:.1f}/255 (large means misaligned)")
    return errors, notes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("video", "agnostic", "mask", "densepose"):
        parser.add_argument(name)
    parser.add_argument("--min-frames", type=int, default=1, help="85 for predict_video_tryon_up.py and _low.py")
    args = parser.parse_args()
    found, remarks = check({n: read(getattr(args, n)) for n in ("video", "agnostic", "mask", "densepose")}, args.min_frames)
    for line in found:
        print("FAIL ", line)
    for line in remarks:
        print("note ", line)
    print("FAIL" if found else "OK")
    sys.exit(bool(found))

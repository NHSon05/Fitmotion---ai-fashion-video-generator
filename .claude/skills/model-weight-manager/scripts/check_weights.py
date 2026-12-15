#!/usr/bin/env python3
"""Check a weights folder against the pinned manifest. Reads only, never downloads."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

MANIFEST = json.loads((Path(__file__).resolve().parents[1] / "references/manifest.json").read_text())


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1 << 24):
            digest.update(chunk)
    return digest.hexdigest()


def problems(folder, files, hashes):
    for name, (size, digest) in files.items():
        path = folder / name
        if not path.is_file():
            yield f"MISSING  {name}"
        elif path.stat().st_size != size:
            yield f"SIZE     {name}: {path.stat().st_size} instead of {size}"
        elif hashes and sha256(path) != digest:
            yield f"SHA-256  {name}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MANIFEST)
    parser.add_argument("--dir", type=Path, help="default: weights/<model>")
    parser.add_argument("--hash", action="store_true", help="also verify SHA-256 (reads every byte)")
    args = parser.parse_args()
    entry = MANIFEST[args.model]
    folder = args.dir or Path("weights") / args.model
    found = list(problems(folder, entry["files"], args.hash))
    print(f"{entry['repo']}@{entry['revision'][:12]}  license: {entry['license']}")
    print("\n".join(found) or f"OK  {len(entry['files'])} files, {'SHA-256' if args.hash else 'sizes only'}")
    sys.exit(bool(found))

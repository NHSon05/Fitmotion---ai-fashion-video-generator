---
name: pytorch-cuda-debugger
description: Diagnoses PyTorch, CUDA, flash-attn, Detectron2, out-of-memory, dtype and black or NaN output failures for MagicTryOn on Linux NVIDIA GPUs, plus MPS limits on Apple Silicon. Use when an install, import or inference run fails, is unexpectedly slow, or runs out of memory.
---

# PyTorch and CUDA debugger

## When to use

Use when there is an error, a hang, an out-of-memory failure or a broken (black, NaN, noise) output.
Not for choosing a GPU (`runpod-gpu-engineer`) or judging visual quality (`fashion-video-evaluator`).

## Responsibilities

- Find the first real error, reproduce it as cheaply as possible, and change one thing at a time.
- Fix the environment before touching upstream code.
- Stop the paid GPU while thinking. Debug imports and inputs on the cheapest machine that shows the fault.

## Expected Linux environment

From the README and `requirements.txt`: Python 3.12.9, torch 2.2.0, torchvision 0.17.0, numpy 1.26.4,
diffusers 0.32.2, transformers 4.50.1, accelerate 1.5.2, flash-attn (2.7.3 in `environment.yaml`).

The README says "cuda==12.3", but the pinned `nvidia-*-cu12` packages are **CUDA 12.1** builds. Follow the pins.

## Collect the facts first

```bash
nvidia-smi
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.is_bf16_supported(), torch.cuda.get_device_name())"
python -c "import numpy, diffusers, transformers; print(numpy.__version__, diffusers.__version__, transformers.__version__)"
python -c "import flash_attn; print(flash_attn.__version__)"
free -h; df -h .
```

Then read the log from the top. The last line is often only a consequence.

## Troubleshooting: Linux CUDA

| Symptom | Likely cause and first step |
|---|---|
| `flash-attn` or Detectron2 build says torch is missing | Both build against torch. Install torch first, then that package with `--no-build-isolation` |
| `flash-attn` will not build | Use the wheel named in the README. Without flash-attn the code falls back to PyTorch attention; record that |
| `cuda.is_available()` is false | Host driver too old for CUDA 12.1, or a CPU build of torch |
| NumPy ABI errors | Something upgraded NumPy. Restore 1.26.4 |
| CUDA out of memory | Look for another process in `nvidia-smi`. Confirm `sequential_cpu_offload` is still set; it is already the lowest-memory mode here. Then use a larger GPU. Fewer frames or a smaller size is a new experiment, not the baseline |
| Process ends with `Killed` | Host RAM, not VRAM. Offload keeps the models in RAM; the 14B files total about 49.6 GB |
| Very slow, low GPU use | Expected to some degree with sequential offload, which moves layers constantly. Measure before changing mode |
| `No such file` for data or weights | The scripts use paths relative to the repo root. Run them from there |
| AniLines cannot find `weights/detail.pth` | That path is relative to `inference/customize/AniLines`. Run it from there with absolute in/out paths |
| `invalid device ordinal` | The README uses `cuda:1`. On one GPU use `cuda:0` |
| Black or NaN output | Check the printed `Sample min/max value`, then inputs, then dtype |

## Troubleshooting: macOS ARM64

- There is no CUDA, `nvidia-smi` or flash-attn. A CUDA fault cannot be reproduced here.
- `.venv-mac` uses torch 2.9.1. It does not represent the Linux environment.
- MPS has no float64. The local edits in `magic_tryon/` work around that.
- `pip install` can silently replace NumPy or protobuf. Compare `pip freeze` before and after, then run `pip check`.

## Validation

1. The command that failed now succeeds, unchanged.
2. `pip check` is clean, and the versions above still hold.
3. Output values are finite and the frames are not uniform.
4. The cause and fix are noted in the experiment record. If upstream code had to change, save the diff there.

## References

- `requirements.txt`, `environment.yaml`, `magic_tryon/dist/__init__.py`, `magic_tryon/models/wan_transformer3d_tryon.py`
- [Repository facts](../magic-tryon-expert/references/repository-facts.md)
- https://github.com/Dao-AILab/flash-attention/releases

---
name: magic-tryon-expert
description: Explains and safely changes the MagicTryOn model code, inference scripts and parameters (Wan2.1 transformer, TeaCache, guidance, frame counts, offload modes, 14B, 1.3B and Turbo variants). Use when the user asks how MagicTryOn works, which script or parameter to use, why an output looks the way it does, or wants to alter inference settings.
---

# MagicTryOn expert

## When to use

Use for questions about the model, its inputs, its scripts and its parameters.
Hand over to: `pytorch-cuda-debugger` for crashes, `video-preprocessing` for making inputs,
`workflow-reproduction` for running and recording an experiment.

## Responsibilities

- Answer from the code and [repository facts](references/repository-facts.md), citing `file:line`.
- Say "not documented, needs measuring" when the repo has no answer, as for VRAM.
- Keep upstream inference code unchanged until the official baseline has succeeded.

## How a render works

1. Four aligned streams go in: video, agnostic video, mask, DensePose. So do a garment image, its line map and a caption.
2. The prompt is `"Model is wearing " + caption`. T5 encodes it and CLIP encodes the garment.
3. The VAE encodes the masked video, pose, garment and line map. These condition the transformer.
4. The transformer denoises with classifier-free guidance, and TeaCache may skip some steps.
5. The VAE decodes. If `use_repaint` is true, pixels outside the mask are blended back from the source.

Code: `magic_tryon/pipeline/pipeline_wan_tryon.py`, `magic_tryon/models/wan_transformer3d_tryon.py`.

## Platforms

| | Linux + CUDA | macOS ARM64 |
|---|---|---|
| Role | the only place a baseline result counts | reading code, preparing inputs, 1.3B smoke tests |
| Model | 14B with the official scripts | 1.3B through `studio/worker.py --mac` |
| Official `predict_*` scripts | yes | no, they need `cuda` |

A 1.3B Mac render says nothing about 14B quality. It also uses other settings: 10 steps, no TeaCache, float32.

## Changing a parameter

1. Confirm that a baseline record exists (`workflow-reproduction`). If not, stop and run the baseline first.
2. Open the script and quote the current value.
3. Change **one** thing in a copy of the script. Keep the original.
4. State what you expect, then run and record it.
5. Compare with the baseline using `fashion-video-evaluator`.

## Troubleshooting

| Symptom | Check |
|---|---|
| Motion too slow in customize output | fps handling, fact 3 |
| Same seed, different clip | order of clips, fact 1 |
| Garment detail lost | line map and caption first, then resolution, then TeaCache off as its own experiment |
| Face or background drifts | `use_repaint` is `False` in the video scripts |
| Turbo fails on `path//` | fact 6. Do not guess replacement paths; ask upstream |

## Validation

- Every parameter you state appears in the file you cite.
- `git diff` shows no change to an upstream file, unless the user asked for it after the baseline.

## References

- [Repository facts](references/repository-facts.md)
- Upstream code: https://github.com/vivoCameraResearch/Magic-TryOn
- Paper: https://arxiv.org/abs/2505.21325

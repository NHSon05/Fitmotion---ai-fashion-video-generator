# MagicTryOn reproduction

## Objective

Reproduce the original MagicTryOn video virtual try-on workflow, then generate high-quality raw fashion product
videos with it.

## Scope

**In:** research, preprocessing, inference, debugging, benchmarking, workflow reproduction.

**Out:** frontend, production backend, SaaS, video editing, video composition. `studio/` already exists as a local
demo. Do not extend it unless the user asks for that directly.

## Status

- The official 14B baseline has **not** been run. No VRAM, time or cost figures exist for it yet.
- The 1.3B model runs on this Mac through `studio/`. That is a smoke test, not the baseline.
- Turbo cannot run as released.
- The code and weights are **noncommercial**. Commercial product videos need permission from the authors:
  `.claude/skills/model-weight-manager/references/licenses.md`.

Update this section when a gate in `workflow-reproduction` passes.

For where files live, see `PROJECT_MAP.md`.

## Machines

|             | Mac (M1 Pro, 32 GB)                           | Cloud GPU (Linux, NVIDIA, on demand) |
| ----------- | --------------------------------------------- | ------------------------------------ |
| Use for     | code, preprocessing, checks, 1.3B smoke tests | official 14B inference               |
| Environment | `.venv-mac`, Python 3.12, torch 2.9.1, MPS    | Python 3.12, torch 2.2.0, CUDA 12.1  |
| Cannot do   | run the official `predict_*` scripts          | start without approval               |

Say which machine a command is for.

## Skills

| When the task is                                           | Use                       |
| ---------------------------------------------------------- | ------------------------- |
| How the model, scripts or parameters work                  | `magic-tryon-expert`      |
| An install or inference error, out of memory, black output | `pytorch-cuda-debugger`   |
| Renting, connecting to or stopping a GPU; cost             | `runpod-gpu-engineer`     |
| Making or checking masks, poses, line maps, captions       | `video-preprocessing`     |
| Weights, revisions, downloads, licenses                    | `model-weight-manager`    |
| Judging or comparing output videos                         | `fashion-video-evaluator` |
| Running the baseline or any recorded experiment            | `workflow-reproduction`   |

For "reproduce the workflow", start with `workflow-reproduction`. It calls on the others.

## Constraints

1. Ask before spending money, downloading weights, deleting remote data or uploading private footage.
2. Leave upstream inference code unchanged until the baseline succeeds. This repo already contains local edits,
   listed in `magic-tryon-expert/references/repository-facts.md`, so the baseline uses a clean upstream checkout.
3. Never invent a parameter, path, command or hardware requirement. Cite the file, or say it is unknown.
4. Keep weights, credentials, generated videos and private footage out of git.
5. Record every inference run.
6. Prefer the simplest change. No new framework, service or abstraction for a one-off need.

Details are in `.claude/rules/`: GPU cost, security, models, experiments.

## Checks

```bash
.venv-mac/bin/python .claude/skills/model-weight-manager/scripts/check_weights.py MagicTryOn_1.3B
.venv-mac/bin/python -m unittest studio.test_studio
```

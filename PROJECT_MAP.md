# Project map

Where things are and which files matter. For goals and rules, read [CLAUDE.md](CLAUDE.md). For exact parameters and
known quirks, read [repository facts](.claude/skills/magic-tryon-expert/references/repository-facts.md).

## Start here

| I want to                                 | Go to                                                                                              |
| ----------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Run the official video try-on (Linux GPU) | `inference/video_tryon/predict_video_tryon_up.py`, after reading the `workflow-reproduction` skill |
| Try the small model on the Mac            | `studio/README.md`                                                                                 |
| Prepare my own video or garment           | `inference/customize/`, with the `video-preprocessing` skill                                       |
| Understand how a frame is generated       | `magic_tryon/pipeline/pipeline_wan_tryon.py`                                                       |
| Check weights, sizes, licenses            | `.claude/skills/model-weight-manager/`                                                             |

## Top level

| Path                                                | What it is                                                                    | In git                     |
| --------------------------------------------------- | ----------------------------------------------------------------------------- | -------------------------- |
| `magic_tryon/`                                      | Model library: transformer, VAE, encoders, pipeline                           | yes                        |
| `inference/`                                        | Official scripts, plus preprocessing for custom inputs                        | yes                        |
| `config/wan2.1/wan_civitai.yaml`                    | Model config used by the 14B scripts and the Mac path                         | yes                        |
| `datasets/`                                         | Small sample inputs                                                           | yes                        |
| `studio/`                                           | Local demo: web page, server, worker                                          | yes                        |
| `magictryon_turbo/`, `turbo_inference/`, `configs/` | Distilled Turbo variant: training and inference. **Not runnable as released** | yes                        |
| `.claude/`, `CLAUDE.md`                             | Skills, rules and project instructions                                        | not committed yet          |
| `requirements.txt`, `environment.yaml`              | Official Linux environment                                                    | yes                        |
| `asset/`                                            | README images and the studio icon                                             | yes                        |
| `weights/`                                          | Checkpoints. Only `MagicTryOn_1.3B` is present on this Mac                    | ignored                    |
| `samples/`                                          | Generated output                                                              | ignored                    |
| `experiments/`                                      | Run records, created by `record_run.py`. Does not exist yet                   | records yes, media ignored |
| `.venv-mac/`                                        | Mac Python environment                                                        | ignored                    |

`config/` and `configs/` are different: the first is for the main model, the second for Turbo.

## How a video render flows

```text
person video ──► frames ──► mask ──────► agnostic video ─┐
                   └──────► DensePose ───────────────────┤
garment photo ──► line map + caption ────────────────────┤
                                                         ▼
                 predict_video_tryon_*.py  (loads weights, sets parameters)
                                                         ▼
                 WanFunInpaintPipeline     (encode ► denoise ► decode)
                                                         ▼
                 samples/<run>/sanity_check/*.mp4
```

The ViViD samples already include the mask, agnostic and DensePose videos, so the official scripts skip the top half.

## `magic_tryon/`: the model

| File                                                | Role                                                                     |
| --------------------------------------------------- | ------------------------------------------------------------------------ |
| `pipeline/pipeline_wan_tryon.py`                    | `WanFunInpaintPipeline`: the whole generation loop. Edited locally       |
| `models/wan_transformer3d_tryon.py`                 | Try-on transformer, attention, TeaCache hook. Edited locally             |
| `models/wan_transformer3d.py`                       | Base Wan transformer. Only its `attention` is used, by the image encoder |
| `models/wan_vae.py`                                 | Video to latents and back                                                |
| `models/wan_text_encoder.py`                        | T5 prompt encoder                                                        |
| `models/wan_image_encoder.py`, `wan_xlm_roberta.py` | CLIP garment encoder. The first is edited locally                        |
| `models/cache_utils.py`                             | TeaCache coefficients                                                    |
| `utils/utils.py`                                    | Loads the input videos, saves MP4s                                       |
| `utils/lora_utils.py`, `fp8_optimization.py`        | Optional LoRA and 8-bit modes, off by default                            |
| `dist/`                                             | Device setup and multi-GPU support                                       |

**Not used by the try-on scripts:** `api/`, `ui/`, `data/`, `reward/`, `utils/discrete_sampler.py` and
`utils/flow_utils.py`. They match upstream. `ui/wan_ui.py` imports a `WanPipeline` that
`pipeline/__init__.py` does not export, so that UI will not load.

## `inference/`: scripts

| Path                                                    | Role                                                               |
| ------------------------------------------------------- | ------------------------------------------------------------------ |
| `video_tryon/predict_video_tryon_up.py`, `_low.py`      | Official upper-body and lower-body baseline. Same as upstream      |
| `video_tryon/predict_video_tryon_customize.py`          | Custom video. Refactored locally, and reused by `studio/worker.py` |
| `image_tryon/predict_image_tryon_{up,low,customize}.py` | Same for still images                                              |
| `customize/video2image.py`, `image2video.py`            | Video to frames and back                                           |
| `customize/gen_mask/app_mask.py`                        | Garment mask, from human parsing and OpenPose. Edited locally      |
| `customize/get_masked_person.py`                        | Agnostic frames                                                    |
| `customize/detectron2/projects/DensePose/`              | Body pose maps (`apply_net.py`, `run.sh`)                          |
| `customize/AniLines/infer.py`                           | Garment line map                                                   |
| `customize/get_garment_caption.py`                      | Garment caption with Qwen2.5-VL                                    |

`customize/detectron2/` is a bundled third-party library with about 1,270 files, most of this repo. Leave it out of
searches unless you are working on DensePose.

## `datasets/`: samples

| Path                                    | Contents                                                                    |
| --------------------------------------- | --------------------------------------------------------------------------- |
| `garment/{upper_body,lower_body,vivo}/` | Garment photos, line maps and `*caption_qwen.json`                          |
| `person/ViViD/{upper_body,lower_body}/` | 2 and 1 clips, each with `videos`, `agnostic`, `agnostic_mask`, `densepose` |
| `person/ViViD/*.jsonl`                  | Lists of the 180 ViViD test pairs. Most of those videos are not included    |
| `person/{vitonhd,dresscode}/`           | Still image samples                                                         |
| `person/customize/{video,image}/00001/` | Worked custom example                                                       |

Put private footage in `datasets/private/`, which git ignores.

## `studio/`: local demo

```text
index.html ──► mac.py (127.0.0.1:7860) ──► worker.py --mac     1.3B on this Mac
                                       └─► ssh ► worker.py     14B on a Linux GPU, untested
```

| File                               | Role                                                         |
| ---------------------------------- | ------------------------------------------------------------ |
| `download_mac.py`                  | Downloads and verifies the 1.3B set and mask files           |
| `test_studio.py`                   | Tests: `.venv-mac/bin/python -m unittest studio.test_studio` |
| `requirements-{mac,local,gpu}.txt` | Server only, Mac model, Linux 14B                            |

This is a frontend, so it is outside the current scope. Extend it only on direct request.

## `.claude/`: project tooling

| Path                                                   | Role                                     |
| ------------------------------------------------------ | ---------------------------------------- |
| `rules/`                                               | GPU cost, security, models, experiments  |
| `skills/<name>/SKILL.md`                               | Seven skills, listed in `CLAUDE.md`      |
| `skills/model-weight-manager/scripts/check_weights.py` | Verify weights against pinned checksums  |
| `skills/video-preprocessing/scripts/check_inputs.py`   | Check that the four input videos line up |
| `skills/workflow-reproduction/scripts/record_run.py`   | Run a command and record it              |

## Before you edit

- Upstream code is `magic_tryon/`, `inference/`, `magictryon_turbo/`, `turbo_inference/`, `config/` and `configs/`.
  Leave it unchanged until the 14B baseline succeeds.
- Scripts use paths relative to the repo root. Run them from there. AniLines is the exception: run it from its own folder.

Checked against the code on 2026-12-15. Update this file when a top-level folder or entry point changes.

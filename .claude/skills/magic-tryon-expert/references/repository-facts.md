# Repository facts

Read from the code on 2026-12-15. Upstream is `vivoCameraResearch/Magic-TryOn` at
`0ef4b17869d9cccc86c61f5b7ec656d365e0ae82`. Re-check the cited file before relying on a value.

## Entry points

| Script | Input | Work done by one run |
|---|---|---|
| `inference/video_tryon/predict_video_tryon_up.py` | `datasets/person/ViViD/upper_body` | 10 garments x 2 videos = **20 renders** |
| `inference/video_tryon/predict_video_tryon_low.py` | `datasets/person/ViViD/lower_body` | 10 garments x 1 video = **10 renders** |
| `inference/video_tryon/predict_video_tryon_customize.py` | `datasets/person/customize/video/00001` | 1 garment x 1 video |
| `inference/image_tryon/predict_image_tryon_{up,low,customize}.py` | `vitonhd`, `dresscode`, `customize/image` | images |
| `turbo_inference/bidirectional_inference_vivid.py` | placeholders | **not runnable as released**, see below |

None of the `predict_*` scripts takes CLI flags. Parameters are assignments inside the file.

## Parameters of the 14B scripts

| Name | Value |
|---|---|
| `model_name` | `weights/MagicTryOn_14B_V1` |
| `config_path` | `config/wan2.1/wan_civitai.yaml` |
| `GPU_memory_mode` | `sequential_cpu_offload` (others in code: `model_cpu_offload_and_qfloat8`, `model_cpu_offload`, else full GPU) |
| `ulysses_degree`, `ring_degree` | 1, 1 (above 1 needs `xfuser`, which `requirements.txt` does not list) |
| `sampler_name`, `weight_dtype` | `Flow`, `torch.bfloat16` |
| `guidance_scale`, `seed`, `num_inference_steps` | 3.0, 43, 20 |
| TeaCache | enabled, threshold 0.10, skips the first 5 steps, no offload |
| Scheduler (config) | 1000 train timesteps, shift 5.0, dynamic shifting off |
| VAE compression (config) | temporal 4, spatial 8 |

Per script:

| | `up` / `low` video | `customize` video |
|---|---|---|
| Size | source size (samples: 624x832) | half the source, then `adjust_size` |
| Frames | 20 to 84, so **65 frames**; the source needs at least 85 | `video_length = 130`, cut to 129 |
| fps | source fps (samples: 25) | 16 |
| `use_repaint` | `False` | `False` |
| Output | `samples/Video-Demo-up` or `-low`, under `sanity_check/` | `samples/video-cus/sanity_check/` |

Image scripts use `use_repaint = True`. Frame counts must be 4n+1; the scripts round down.

## Behaviour that surprises people

1. **One generator for the whole run.** `up` and `low` seed once before the loops. A clip's result depends on
   its position. Only the first pair (`00345_00.jpg` on `1219222_detail.mp4`) can be compared with a one-clip run.
2. **TeaCache coefficients.** In `magic_tryon/models/cache_utils.py` the first test is `if "..." or ...`, which is
   always true, so every model, 14B included, gets the Wan2.1 T2V 1.3B coefficients. This is part of the official
   baseline. Keep it, and treat a fix as a separate experiment.
3. **Customize slows motion.** Frames are skipped by `int(original_fps // fps)`. A 30 fps source gives 1, so no
   frame is dropped, yet the result is saved at 16 fps and plays at about half speed.
4. **`image2video.py` rewrites `video.mp4`** from the PNG frames at a fixed 30 fps. Keep the original elsewhere.
5. **DensePose colours vary.** ViViD samples have a purple (viridis) background. The bundled DensePose script and
   the customize, VITON-HD and DressCode samples have a black one. One local 1.3B comparison showed no visible
   difference. That is not evidence for 14B.
6. **Turbo has placeholder paths.** `magictryon_turbo/models/wan/{wan_wrapper,bidirectional_inference}.py` and the
   entry script contain `path//...` and `../TryOn_dataset/...`. One points to a stage-1 1.3B `checkpoint-60000` that
   we have not found published. The loop also asks for 181 rows of a 180-row file. `--checkpoint_folder` takes the
   folder, not `model.pt` as the README shows.
7. **Attention falls back.** `attention()` uses flash-attn when it imports, otherwise PyTorch
   `scaled_dot_product_attention`, where padding masks are disabled. Record which one ran.

## Differences between this repo and upstream

`predict_video_tryon_up.py` and `_low.py` are identical to upstream. These files are not:

- `magic_tryon/pipeline/pipeline_wan_tryon.py`, `magic_tryon/models/wan_transformer3d_tryon.py`,
  `magic_tryon/models/wan_image_encoder.py`: Apple GPU (MPS) support
- `inference/video_tryon/predict_video_tryon_customize.py`: split into functions
- `inference/customize/gen_mask/app_mask.py`: `--folder` and `--category` flags
- `inference/customize/gen_mask/preprocess/{humanparsing/run_parsing,openpose/run_openpose}.py`: `torch.cuda.set_device` removed
- `studio/`: local addition

They look neutral on CUDA but nobody has tested that. The baseline therefore runs from a clean upstream checkout.

## Not documented anywhere we found

Minimum VRAM, host RAM, render time, a reference output for a given seed, and evaluation code. Measure them. Do not
quote a figure from memory.

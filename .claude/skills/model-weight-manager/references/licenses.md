# License position

Read on 2026-12-15 from model cards and bundled license files. This is not legal advice.

**As published, this stack does not permit commercial use.** Making product videos for a shop or a client is
likely to count as commercial. Get written permission from the MagicTryOn authors, and legal advice, before any
output is used that way.

| Component | License found | Commercial use |
|---|---|---|
| MagicTryOn code (`LICENSE.txt`) | CC BY-NC-SA 4.0 | No |
| MagicTryOn 14B weights | CC BY-NC-SA 4.0 | No |
| MagicTryOn 1.3B weights | CC BY-NC 4.0 | No |
| MagicTryOn-Turbo weights | CC BY-NC-SA 4.0 | No |
| OpenPose (mask step) | CMU academic, noncommercial research only | No |
| OOTDiffusion, our source of the mask files | CC BY-NC-SA 4.0 | No |
| DensePose model zoo weights | CC BY-SA 3.0 | Allowed, with attribution and share-alike |
| Detectron2 code | Apache 2.0 | Allowed |
| Wan2.1-I2V-14B-720P, the base model family | Apache 2.0 | Allowed, but the derived MagicTryOn weights are not |
| Qwen2.5-VL-7B-Instruct | Apache 2.0 | Allowed |
| AniLines code | MIT | Allowed; terms of its weights not checked |
| SCHP human parsing | no license file in this repo | Not checked |
| ViViD, VITON-HD, DressCode samples | not stated in this repo | Not checked; treat as research only |

Replacing one part does not help while the MagicTryOn weights are noncommercial. People in a video and brands on a
garment have separate rights.

Sources: https://huggingface.co/LuckyLiGY, https://huggingface.co/levihsu/OOTDiffusion,
`inference/customize/detectron2/MODEL_ZOO.md`,
`inference/customize/gen_mask/preprocess/openpose/annotator/openpose/LICENSE`.

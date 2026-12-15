# Experiment reproducibility

- Official baseline first, from a clean upstream checkout at `0ef4b17869d9cccc86c61f5b7ec656d365e0ae82`.
- Until it succeeds, do not edit upstream inference code in `magic_tryon/`, `inference/`, `magictryon_turbo/`,
  `turbo_inference/`, `config/` or `configs/`. Fix the environment instead.
- Run inference through `record_run.py`. Each record needs: command, commit and diff, settings, seed, model
  revision, packages, GPU, duration, peak VRAM, estimated cost and quality scores.
- Keep failed runs. Never edit measured values afterwards.
- Change one variable per experiment, and compare with a recorded baseline.
- Keep clip order fixed. The official scripts seed once per run, so order changes results.
- Report measured values as measured, and say when a figure is an estimate or unknown.
- Commit `record.json`. Leave videos and images out of git.

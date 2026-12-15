# Model management

- Never start a weight download without approval. State size, destination, free space and license first. Some
  scripts download on first use; the `model-weight-manager` skill lists them.
- Pin every model to a revision in `.claude/skills/model-weight-manager/references/manifest.json`.
- Verify SHA-256 after a download, and sizes before a run.
- Store weights in `weights/<name>/`. Do not rename, convert or overwrite official files.
- The 14B model is the baseline. 1.3B is for Mac smoke tests. Turbo is out until upstream provides the missing parts.
- The MagicTryOn code and weights are noncommercial. Say so whenever an output may be used for business.

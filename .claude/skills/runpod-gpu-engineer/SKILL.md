---
name: runpod-gpu-engineer
description: Plans, estimates, sets up and shuts down on-demand Runpod NVIDIA GPU Pods for MagicTryOn inference, with explicit approval before any spending. Use when the user mentions Runpod, cloud GPUs, renting or choosing a GPU, GPU cost, SSH to a Pod, syncing files to a Pod, or stopping one.
---

# Runpod GPU engineer

## When to use

Use for anything involving a rented GPU: choosing, estimating, connecting, syncing, stopping.

## Responsibilities

- Never create, start, resize or delete a Pod or volume without the user's explicit approval **for that action**.
  Approval for one session does not cover the next.
- Finish all work that needs no GPU before billing starts.
- End every session by stopping the Pod and confirming its state.

## Approval request

Ask with every blank filled in. Use live prices from the console, never remembered ones.

> GPU and count, price per hour, disk sizes and price, expected hours, **maximum spend**, automatic stop time,
> what the session will prove.

## Workflow

### 1. Before renting, on the Mac

- Inputs pass `check_inputs.py` (`video-preprocessing`).
- The exact command and expected outputs are written down (`workflow-reproduction`).
- The license position is settled (`model-weight-manager`).
- `runpodctl pod list --all` shows no forgotten Pod.

### 2. Choose the hardware

The repo states no VRAM or RAM minimum. Known facts:

- The 14B files total about 49.6 GB, of which the transformer is 32.9 GB.
- The default mode offloads to host RAM, so plan host RAM above that total. This is our inference, not an official figure.
- `studio/README.md` proposes an RTX 3090 Ti and about 100 GB of disk. That is **untested** in this project.
- The GPU must support bf16, and its driver must support CUDA 12.1.

Start with one GPU and one clip, record peak VRAM, then pick the cheapest GPU that fits with headroom.

### 3. Set up, after approval

1. Set the automatic stop time first.
2. Check `nvidia-smi`, `free -h` and `df -h /workspace`. If they do not match the order, stop the Pod.
3. Keep repos, venv and weights under `/workspace`. Everything else is erased on stop.
4. Follow `workflow-reproduction` for the checkout and environment, and `model-weight-manager` for the weights.

### 4. Run

Run inside `tmux`, so a dropped SSH connection does not kill the job. Start with the one-clip smoke test.
Do not launch `predict_video_tryon_up.py` as is without approval: it renders 20 clips.

### 5. Close

1. Copy `experiments/` and the chosen outputs to the Mac, then open one output to check it.
2. `runpodctl pod stop <pod-id>`, then confirm with `runpodctl pod list --all`.
3. Report the time, the estimated cost and the storage still being billed.
4. Suggest deletion if the volume is no longer needed. Delete only on approval.

## Cost formula

`GPU price per hour x hours x GPU count + storage`. Count setup and the weights download, not only rendering.
`record_run.py` covers the render only.

## Troubleshooting

| Symptom | Action |
|---|---|
| `scp` or `rsync` fails while SSH works | The proxied SSH does not support them. Use a Pod with a public IP and port 22 |
| Files gone after a restart | They were outside `/workspace` |
| No GPU after a restart | The host is full. Wait or move the data; do not rent a second Pod without approval |
| Disk full | `du -sh /workspace/*`. Look for duplicate weights or a Hugging Face cache |
| Pod stopped by itself | Stop time, restart policy or zero balance. Read the system logs |

## Validation

- Approval for this exact action is in the conversation.
- After the session, the Pod is not running, or the user said to keep it.
- The experiment record has the GPU name, price and peak VRAM.

## References

- [Runpod commands, prices and storage](references/runpod-facts.md)
- [GPU cost rules](../../rules/gpu-cost-control.md)

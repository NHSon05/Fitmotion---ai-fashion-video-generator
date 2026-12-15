---
name: fashion-video-evaluator
description: Scores MagicTryOn try-on videos for garment fidelity, temporal stability, identity and background preservation, and records the verdict. Use when reviewing a generated clip, comparing two runs or settings, or deciding whether a baseline or experiment passed.
---

# Fashion video evaluator

## When to use

Use after every render worth keeping, and for every A/B comparison.

## Responsibilities

- Look at the actual frames. Never judge from the log or file size.
- Compare with the source clip and garment, at the same size and time.
- Separate model faults from input faults.
- Write the scores into the experiment record.

The repo ships **no evaluation code**, and upstream lists its testing scripts as unreleased. Do not present these
scores as the paper's metrics.

## Workflow

1. Confirm that the file plays and that duration, fps and size are as expected.
2. Extract frames from the result and the matching source. With ffmpeg installed:
   ```bash
   ffmpeg -i result.mp4 -vf "fps=2,scale=320:-2,tile=4x4" -frames:v 1 sheet.png
   ```
   `.venv-mac` has a bundled copy: `python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"`.
   Allow for the offset: the ViViD scripts start at source frame 20. They also save an aligned `*_input.mp4`.
3. View the first, middle and last frames at full size, then watch the clip at normal speed.
4. Score, note timestamps for faults, and decide.

## Scorecard

Score 1 (unusable), 3 (visible faults) or 5 (no visible fault). Use 2 and 4 in between.

| Key | Look for |
|---|---|
| `garment_shape` | neckline, sleeves, length, fit |
| `garment_detail` | print, logo, text, seams, buttons |
| `garment_color` | match with the reference photo |
| `temporal` | flicker, sliding prints, changes while turning |
| `body` | hands, arms and neck near the mask |
| `identity` | face and hair against the source |
| `background` | shift, blur or colour change outside the mask |
| `boundary` | halo or seam at the mask edge |

**Pass:** every score is at least 3, and `garment_shape`, `garment_detail` and `temporal` are at least 4.
This is this project's threshold, not an upstream one. The user may change it.

## Record it

Replace `"quality": null` in `experiments/<id>/record.json`:

```json
"quality": {
  "reviewer": "claude, confirmed by user: no",
  "scores": {"garment_shape": 4, "garment_detail": 3, "garment_color": 5, "temporal": 4,
             "body": 4, "identity": 5, "background": 4, "boundary": 4},
  "faults": ["0:01.2 logo text unreadable"],
  "verdict": "fail"
}
```

## Comparing runs

Same source, garment, frame range, size and seed, with one setting changed. Show the clips side by side without
saying which is which, then ask the user to pick before you reveal it. One clip is an observation, not a conclusion.

## Troubleshooting

| Symptom | Look at |
|---|---|
| Old garment shows through | mask too small (`video-preprocessing`) |
| Print wrong, shape right | line map and caption |
| Background or face changed | `use_repaint` is `False` in the video scripts, and the VAE recompresses everything |
| Motion half speed | customize fps handling (`magic-tryon-expert`, fact 3) |
| First frames pale | fade-in in the source |
| Uniform, black or noisy | `pytorch-cuda-debugger` |

## Validation

- Every fault has a timestamp, and every score was based on frames you viewed.
- The record is still valid JSON: `python -m json.tool record.json`.
- A human confirms any verdict that decides spending or completion.

## References

- [Repository facts](../magic-tryon-expert/references/repository-facts.md)
- Paper, for the authors' own evaluation: https://arxiv.org/abs/2505.21325

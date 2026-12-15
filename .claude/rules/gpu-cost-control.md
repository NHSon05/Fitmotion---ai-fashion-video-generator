# GPU cost control

- Creating, starting or resizing a paid GPU or volume needs the user's explicit approval for that action, with GPU,
  price per hour, expected time, maximum spend and stop time stated. Deleting one needs approval too.
- Take prices from the provider at that moment. Never estimate from memory.
- Set an automatic stop time before doing anything else on the machine.
- Run one clip before any batch. `predict_video_tryon_up.py` renders 20 clips and `_low.py` renders 10.
- Do preprocessing, code reading and input checks on the Mac.
- If a fault takes more than 15 minutes to understand, stop the GPU and continue offline.
- Stop at the agreed maximum spend, even if the run is unfinished, and ask.
- End each session by stopping the machine, confirming its state and reporting the cost, including storage that is
  still billed.

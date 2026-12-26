# GraminVega Engineering & Road Safety Invariants

1. **No Superficial UI Additions:** Prioritize physics, computer vision, tracking uncertainty, hardware reliability, and real-world road safety impact over adding cosmetic UI buttons.
2. **Honest Reporting & Full Attribution:** Never fabricate sensor readings, benchmark numbers, or hardware status. Label simulated values clearly, report exact failure modes (e.g., night glare MAE, low-mount occlusion recall), and credit all models, datasets, and standards (`YOLOv8n`, `IRC:73`, `MoRTH`, `Roboflow Supervision`).
3. **Real Video & Smooth Browser Playback:**
   - Never use `display:none` on a `<video>` element whose frames are read for canvas or ML inference (Chrome may stop decoding frames).
   - Never run synchronous/overlapping ML inference inside `requestAnimationFrame`; render hardware `<video>` natively with a throttled, non-blocking transparent overlay `<canvas>`.
   - Always encode browser-facing MP4s in H.264 (`libx264`, `-pix_fmt yuv420p`, `-movflags +faststart`) via `imageio-ffmpeg`—never deploy raw OpenCV `mp4v` to `<video>` elements.
4. **Zero-Warning Tests & Clean Deployments:** Keep `pytest` warning-free (use FastAPI `lifespan`, never deprecated `@app.on_event`). Exclude heavy ML weights (`yolov8n.pt`, `torch`, `opencv-python`) from serverless Vercel bundles via `.vercelignore` and a minimal `pyproject.toml`.

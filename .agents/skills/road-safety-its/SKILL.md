---
name: road-safety-its
description: >-
  Workflow for running GraminVega multi-condition benchmarks, regenerating executive
  PDF/PPTX and real-footage demo video deliverables, and deploying the lightweight
  FastAPI + TF.js service to Vercel and GitHub.
---

# Road Safety ITS Workflow

## 1. Verify Core Physics, Tracker & API
- Run `python -m pytest -v` (must pass with 0 warnings).
- Run `python evaluate.py` to update `data/benchmark_results.json` and `data/ablation_results.json` across `clear_day_curve`, `night_glare`, `monsoon_fog`, and `occlusion_village`.

## 2. Rebuild Submission Deliverables
- Executive PDF & Pitch Deck: `python docs/generate_docs.py`
- 100% Real-Footage YOLOv8n Demo Video: `python -m docs.make_demo_video`
- Re-encode OpenCV `mp4v` outputs to browser-native H.264 (`libx264`, `yuv420p`, `+faststart`) using `imageio-ffmpeg` before deploying to Vercel or uploading to Google Drive.
- Keep `README.md`, `Idea_Submission.pdf`, and `Pitch_Deck.pptx` synchronized with observed `evaluate.py` metrics.

## 3. Deploy & Sync
- Keep `public/index.html` and `api/ui.html` synchronized before running `vercel --prod --yes`.
- Verify both `/` and `/api/simulate` return `200 OK` after deployment.

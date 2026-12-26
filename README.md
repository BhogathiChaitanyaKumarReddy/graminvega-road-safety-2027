# GraminVega — Low-Cost Edge-AI Speed & Blind-Curve Warning System

> **Road Safety Innovation Challenge & Hackathon 2027 (IIT Madras / PanIIT Odisha Summit)**  
> **Theme 1:** Safer Speeds on Rural Roads and Highways

---

## 1. Theme and Problem

**Theme:** Safer Speeds on Rural Roads and Highways.  
**Problem:** In 2024, rural areas accounted for **70.8% of road deaths** in India, and over-speeding was linked to **~70% of crashes**, while National Highways carried **36.6% of deaths** on **31% of accidents**. Rural highways have hundreds of unlit blind curves, sudden tractor/two-wheeler crossings, and monsoon fog, yet conventional Doppler speed gantries cost **₹8,00,000+**, require grid power and fiber, and only issue post-facto challans after a crash has already occurred.

## 2. Solution Overview

**GraminVega** is a **₹4,200 solar-powered roadside Edge-AI warning node** that runs on a low-cost SBC (e.g., Raspberry Pi Zero 2W / refurbished Android phone) with a single monocular camera. Instead of passive speed signs or expensive radar, GraminVega:
1. Measures approaching vehicle speeds in real time using perspective-calibrated optical tracking + a 2D Kalman filter.
2. Estimates ambient visibility and road surface conditions (`CLEAR_DAY`, `NIGHT`, `NIGHT_GLARE`, `FOG_RAIN`) from each frame.
3. Computes **IRC:73 Stopping Sight Distance (SSD)** dynamically and triggers an upstream **Solar LED Warning Beacon** (`SAFE` / `CAUTION` / `CRITICAL`) *before* a speeding vehicle enters a blind curve.

**Primary Users:** Gram Panchayats, State PWDs, NHAI highway concessionaires, and district road safety committees.

## 3. How It Works

```
[Monocular Roadside Cam]
        │
        ▼
[Weather & Visibility Estimator] ──► Adjusts friction (f: 0.35 dry → 0.25 wet) & reaction time (2.5s → 3.0s)
        │
        ▼
[MOG2 + Perspective Homography + 2D Kalman Tracker] ──► Speed (km/h) & distance-to-curve (m)
        │
        ▼
[IRC:73 SSD Physics Engine: SSD = v*t_r + v² / (2*g*(f + G))]
        │
        ├──► SSD < Sight Distance  ──► SAFE (Beacon Idle)
        └──► SSD >= Sight Distance ──► CRITICAL (Flash Upstream Solar LED + Log Event)
```

- **`src/physics.py`**: Implements IRC:73 Stopping Sight Distance and solves the quadratic safe curve speed for current sight distance, road grade, and wet/dry friction.
- **`src/weather.py`**: Computes frame luminance, glare ratio, and Laplacian sharpness to adapt friction and effective sight distance in real time.
- **`src/tracker.py`**: Maps pixel bottom-centers onto a calibrated 7m × 90m road plane via `cv2.getPerspectiveTransform` and tracks `[x, y, vx, vy]` with a 2D Kalman filter at **160+ FPS** on CPU.
- **`src/app.py` & `web/index.html`**: FastAPI + MJPEG live Command Center for scenario testing, custom MP4 upload, and real-time telemetry.

## 4. Setup and Run

### Prerequisites
- Python 3.10+ (tested on Python 3.14.7, Windows/Linux)

### Quick Start
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run unit & integration tests
python -m pytest -v

# 3. Run multi-condition benchmark (generates data/benchmark_results.json)
python evaluate.py

# 4. Launch the interactive Command Center
python run_demo.py
```
Open **http://127.0.0.1:8000** in your browser. Use the scenario buttons to switch between Clear Day, Night Glare, Monsoon Fog/Rain, and Rural Occlusion, or upload any `.mp4` traffic clip.

## 5. Data or Components

### Software & Test Data (Full Credits)
- **`real_highway.mp4`:** Dense multi-lane highway traffic sample (`vehicles.mp4` from Roboflow Supervision open-source video assets, downscaled to 960×540).
- **`src/video_gen.py`:** Generates 4 physics-calibrated 640×360 @ 25 FPS rural highway test videos (`data/scenarios/*.mp4`) with exact ground-truth speeds (`data/scenarios/ground_truth.json`).
- **Models & Libraries Credited:** Ultralytics `YOLOv8n` (`yolov8n.pt`, COCO pretrained), TensorFlow.js `@tensorflow-models/coco-ssd` (browser-side inference), OpenCV (`opencv-python`), NumPy, SciPy, FastAPI, Uvicorn, PyYAML, ReportLab, python-pptx, pytest.
- **Engineering Standards & Data:** IRC:73-1980 / IRC:SP:84 Stopping Sight Distance equations; MoRTH 2024 crash statistics cited in the challenge brief.

### Target Field Hardware Bill of Materials (Per Node)
| Component | Approx. Cost (INR) |
|---|---|
| Raspberry Pi Zero 2W / Refurbished Edge SBC | ₹1,650 |
| 1080p Wide-Angle USB/CSI Camera + Weatherproof Housing | ₹850 |
| 10W Solar Panel + 12V LiFePO4 Battery + Charge Controller | ₹1,100 |
| High-Brightness Amber/Red LED Warning Beacon + Relay | ₹600 |
| **Total Per Blind-Curve Node** | **₹4,200** |

## 6. Results (Honest Multi-Condition Evaluation & Ablation)

Executed via `python evaluate.py` on the 4 test scenarios (CPU-only, 640×360):

| Scenario | Vehicles Matched | Detection Recall | Speed MAE (km/h) | Kalman $\sigma_v$ | Avg FPS | Weather Detected |
|---|---:|---:|---:|---:|---:|---|
| Clear Day - Blind Curve | 3 / 4 | 75% | 7.90 km/h | 11.03 km/h | 135.9 | `CLEAR_DAY` |
| Unlit Night - High-Beam Glare | 2 / 2 | 100% | 11.15 km/h | 11.50 km/h | 110.1 | `NIGHT` |
| Monsoon Rain & Fog (`f=0.25`) | 2 / 2 | 100% | 11.40 km/h | 11.32 km/h | 90.8 | `FOG_RAIN` |
| Rural Market - Partial Occlusion | 1 / 2 | 50% | 6.60 km/h | 11.30 km/h | 135.7 | `CLEAR_DAY` |

### Ablation Study (Night Glare Suppression)
- **Baseline (No Glare Suppression):** `14.48 km/h` MAE under high-beam glare.
- **GraminVega-Pro (Specular Bloom Clamping + Heteroscedastic Kalman):** `11.15 km/h` MAE (**23% error reduction** at 110.1 FPS).

### Fail-Safe Uncertainty Propagation ($SSD_{95}$)
Rather than trusting a noisy point speed $\hat{v}$, GraminVega extracts velocity covariance $\sigma_v = \sqrt{P_{vx} + P_{vy}}$ from the Kalman state matrix and triggers the beacon using the 95% upper confidence bound $v_{95} = \hat{v} + 1.96\,\sigma_v$ with class-specific braking friction (`two_wheeler`, `car`, `heavy_vehicle`).

### Where It Fails (Known Limitations)
1. **Severe Occlusion (50% recall):** When a roadside vendor stall or bus-stop pillar blocks a trailing vehicle, MOG2 merges or drops the occluded contour. *Mitigation:* Mount camera at ≥ 4.5 m pole height looking downward.
2. **Night High-Beam Bloom (11.58 km/h MAE):** Saturated headlight halos shift the bottom-center pixel estimate slightly forward/backward, increasing speed variance. *Mitigation:* Add taillight/headlight pair-clustering or IR-pass filter.
3. **Dense Fog (<15 m visibility):** Extreme contrast loss prevents reliable background subtraction; system falls back to conservative static low-speed caution flashing.

## 7. Demo, Live App, and Pitch Links

- **Live Web App (Vercel):** https://graminvega-road-safety.vercel.app
- **GitHub Repository:** https://github.com/BhogathiChaitanyaKumarReddy/graminvega-road-safety-2027
- **Demo Video (≤ 2 min):** `submission_package/03_Demo_Video_GraminVega.mp4` (53s working YOLOv8n + Kalman $SSD_{95}$ demo)
- **Pitch Deck (PDF/PPTX):** `docs/Pitch_Deck.pdf` & `docs/Pitch_Deck.pptx`
- **Idea Submission (PDF):** `docs/Idea_Submission.pdf`

## 8. Team

- **Bhogathi Chaitanya Kumar Reddy (Team Lead / Edge-AI & Physics):** Designed IRC:73 $SSD_{95}$ uncertainty engine, YOLOv8n + heteroscedastic Kalman tracker, FastAPI/Vercel Command Center, and multi-condition ablation suite.

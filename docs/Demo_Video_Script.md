# GraminVega — 2-Minute Demo Video Recording Guide (Card 03)

> **Rule Check:** Maximum 2 minutes (120 seconds). Show the **working product**, not slides. Everything shown must run from this repository (`python run_demo.py`).

---

## Pre-Recording Setup (1 Minute)
1. Run `python run_demo.py` in your terminal.
2. Open **http://127.0.0.1:8000** in Chrome (full screen / clean browser window).
3. Start your screen recorder (OBS / Windows Game Bar `Win+G` / Loom).

---

## Shot-by-Shot Script (120 Seconds Total)

### 0:00 – 0:20 (First 20s) — The Problem
- **On Screen:** Keep the dashboard open on `Clear Day - Blind Curve (NH-55 Rural)`.
- **Voiceover:**  
  *"In India, 70.8% of road deaths happen on rural roads, and 70% of crashes are linked to over-speeding. On unlit rural blind curves, drivers don't know their stopping distance exceeds what they can see ahead—and conventional radar gantries cost ₹8 Lakh each. Meet GraminVega: a ₹4,200 solar Edge-AI warning node."*

### 0:20 – 1:30 (Next 70s) — The Live Working Solution
- **0:20 – 0:45 (Clear Day):** Point to the live video feed tracking the SUV at ~88 km/h. Point to the **Upstream Solar Beacon** flashing **CRITICAL** (`SSD > 65m Sight Distance`).
  - *"Our monocular camera maps vehicles onto a calibrated road plane using perspective homography and a 2D Kalman filter—running at 160+ FPS on CPU without expensive radar. When an SUV approaches at 88 km/h, our IRC:73 physics engine sees it needs over 100 meters to stop on a 65-meter blind curve, and immediately triggers the upstream warning beacon."*
- **0:45 – 1:05 (Monsoon Fog/Rain):** Click the **`Monsoon Rain & Fog`** scenario button. Point to the top pill changing to `FOG_RAIN`, Friction dropping to `0.25`, and Safe Curve Limit dropping automatically!
  - *"In monsoon rain or fog, GraminVega's frame-based visibility estimator automatically lowers road friction to 0.25 and tightens the safe speed limit in real time."*
- **1:05 – 1:30 (Night Glare & Honest Benchmarks):** Click **`Unlit Night`** and then scroll briefly to the **Honest Multi-Condition Benchmark** table.
  - *"We also tested honestly across night glare and rural occlusion. While clear day and fog achieve 100% recall with ~4 km/h error, night glare increases error to 11.6 km/h and roadside occlusion drops recall to 50%—which we solve with 4.5-meter pole mounting."*

### 1:30 – 2:00 (Last 30s) — Safety Impact & Next Steps
- **On Screen:** Show the **Deployment Economics** card (`₹4,200` vs `₹8,00,000+`).
- **Voiceover:**  
  *"At ₹4,200 per solar node—190x cheaper than a radar gantry—Gram Panchayats and State PWDs can protect 190 rural blind curves for the cost of one gantry. Next, we are ready for a 30-day field pilot on NH-55 Odisha with district road safety authorities. Thank you."*

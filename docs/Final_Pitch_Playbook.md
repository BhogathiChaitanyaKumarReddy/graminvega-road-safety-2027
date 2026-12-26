# GraminVega — Jan 9 Final Pitch Playbook & Judge Q&A

> **Event:** PanIIT Odisha Summit 2027 — Mayfair Sanctuary, Bhubaneswar  
> **Date:** 9 January 2027 | **Theme 1:** Safer Speeds on Rural Roads and Highways

---

## 1. 5-Minute Live Pitch Flow
1. **0:00 – 0:45 | Novelty First:** Why post-facto ₹8,00,000+ radar challans fail rural India, and how GraminVega prevents crashes *before* the blind curve using dynamic **IRC:73 $SSD_{95}$**.
2. **0:45 – 2:30 | Live Working Demo:**
   - Show **https://graminvega-road-safety.vercel.app** (or `http://127.0.0.1:8000` with real YOLOv8n CCTV).
   - Switch between `CLEAR_DAY` and `FOG_RAIN` (`f = 0.25`) to show safe curve speed tightening automatically.
   - Upload a 20-second Indian roadside phone clip to prove real-world generalization.
3. **2:30 – 3:45 | Engineering Rigor & Honest Ablation:**
   - Heteroscedastic Kalman uncertainty ($v_{95} = \hat{v} + 1.96\,\sigma_v$).
   - Night glare ablation: specular clamping cuts MAE from `14.48 → 11.15 km/h` (`-23%`).
   - Occlusion failure (`50%` recall behind pillars) → solved by `4.5 m` elevated pole mount.
4. **3:45 – 5:00 | Economics & Odisha Pilot Ask:**
   - `₹4,200` per solar node (190x cheaper than radar gantries).
   - Ask: 10-node shadow pilot on NH-55 Odisha blind curves with State PWD / NHAI.

---

## 2. Tough Judge Q&A Cheat Sheet

### Q1: How do you calibrate the camera homography at a new rural curve?
**Answer:** Only 4 clicks on standard `3.5 m` IRC lane markings (or two `10 m` tape-measured points) during pole installation—takes under 2 minutes with zero LiDAR or survey van.

### Q2: Why not use a ₹500 microwave Doppler radar instead of a camera?
**Answer:** Cheap Doppler radar cannot classify `two_wheeler` vs. `heavy_vehicle` (which have different braking friction), cannot detect `FOG_RAIN` or `NIGHT_GLARE` visibility drops, and cannot separate opposing lanes in mixed Indian traffic.

### Q3: How does it survive monsoon, dust, and theft on unlit highways?
**Answer:** IP65 weatherproof enclosure mounted at `4.5 m` pole height (which simultaneously solves theft/vandalism and roadside pillar occlusion), powered by a `10W` solar panel + `12V` LiFePO4 battery (~72h autonomy).

### Q4: Where does it fail, and how do you handle fail-safe operation?
**Answer:** Under heavy oncoming glare or dense fog (`< 15 m` visibility), tracking variance $\sigma_v$ increases; our heteroscedastic Kalman filter automatically inflates $SSD_{95}$ so the beacon errs on the side of caution, falling back to conservative amber pulsing if visibility collapses completely.

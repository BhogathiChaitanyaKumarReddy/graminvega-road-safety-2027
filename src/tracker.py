"""Heteroscedastic Kalman speed tracker with night-glare suppression and metric vehicle classification."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

try:
    from ultralytics import YOLO
except Exception:
    YOLO = None

COCO_TO_CLASS = {
    2: "car",
    3: "two_wheeler",
    5: "heavy_vehicle",
    7: "heavy_vehicle",
}


@dataclass
class TrackedVehicle:
    """Represents a single tracked vehicle in road-plane coordinates with uncertainty."""
    track_id: int
    bbox: Tuple[int, int, int, int]  # x, y, w, h in pixels
    pos_m: Tuple[float, float]       # (x_m, y_m) on road plane
    speed_kmh: float
    speed_std_kmh: float
    vehicle_class: str               # two_wheeler, car, heavy_vehicle
    world_width_m: float
    confidence: float
    age_frames: int = 1
    missed_frames: int = 0
    history_m: List[Tuple[float, float]] = field(default_factory=list)


class _KalmanTrack:
    """2D constant-velocity Kalman filter in world meters [x, y, vx, vy] with covariance tracking."""

    def __init__(
        self,
        track_id: int,
        x_m: float,
        y_m: float,
        dt: float,
        bbox: Tuple[int, int, int, int],
        vehicle_class: str,
        world_width_m: float,
    ):
        self.track_id = track_id
        self.dt = dt
        self.bbox = bbox
        self.vehicle_class = vehicle_class
        self.world_width_m = world_width_m
        self.width_samples: List[float] = [world_width_m]
        self.age = 1
        self.missed = 0
        self.history_m: List[Tuple[float, float]] = [(x_m, y_m)]

        self.kf = cv2.KalmanFilter(4, 2)
        self.kf.transitionMatrix = np.array(
            [
                [1, 0, dt, 0],
                [0, 1, 0, dt],
                [0, 0, 1, 0],
                [0, 0, 0, 1],
            ],
            dtype=np.float32,
        )
        self.kf.measurementMatrix = np.array(
            [
                [1, 0, 0, 0],
                [0, 1, 0, 0],
            ],
            dtype=np.float32,
        )
        self.kf.processNoiseCov = np.diag([0.08, 0.12, 0.25, 0.35]).astype(np.float32)
        self.kf.measurementNoiseCov = np.diag([0.35, 0.55]).astype(np.float32)
        self.kf.errorCovPost = np.diag([0.8, 0.8, 1.5, 1.5]).astype(np.float32)
        self.kf.statePost = np.array([[x_m], [y_m], [0.0], [0.0]], dtype=np.float32)

    def predict(self) -> Tuple[float, float]:
        pred = self.kf.predict()
        return float(pred[0, 0]), float(pred[1, 0])

    def update(
        self,
        x_m: float,
        y_m: float,
        bbox: Tuple[int, int, int, int],
        world_width_m: float,
        noise_scale: float = 1.0,
    ) -> None:
        self.kf.measurementNoiseCov = np.diag([0.35 * noise_scale, 0.55 * noise_scale]).astype(np.float32)
        meas = np.array([[np.float32(x_m)], [np.float32(y_m)]])
        self.kf.correct(meas)
        self.bbox = bbox
        self.age += 1
        self.missed = 0
        self.history_m.append((x_m, y_m))
        if len(self.history_m) > 30:
            self.history_m.pop(0)
        self.width_samples.append(world_width_m)
        if len(self.width_samples) > 15:
            self.width_samples.pop(0)
        med_w = float(np.median(self.width_samples))
        self.world_width_m = round(med_w, 2)
        if med_w < 1.15:
            self.vehicle_class = "two_wheeler"
        elif med_w <= 2.25:
            self.vehicle_class = "car"
        else:
            self.vehicle_class = "heavy_vehicle"

    def speed_kmh(self) -> float:
        vx = float(self.kf.statePost[2, 0])
        vy = float(self.kf.statePost[3, 0])
        return round(float(np.hypot(vx, vy)) * 3.6, 1)

    def speed_std_kmh(self) -> float:
        var_vx = max(0.0, float(self.kf.errorCovPost[2, 2]))
        var_vy = max(0.0, float(self.kf.errorCovPost[3, 3]))
        std_mps = float(np.sqrt(var_vx + var_vy))
        return round(min(18.0, std_mps * 3.6), 1)

    def pos_m(self) -> Tuple[float, float]:
        return float(self.kf.statePost[0, 0]), float(self.kf.statePost[1, 0])


class MonocularSpeedTracker:
    """Edge-ready MOG2 + Glare Suppression + Hungarian-Kalman tracker."""

    def __init__(
        self,
        frame_width: int = 640,
        frame_height: int = 360,
        fps: float = 25.0,
        src_norm: List[List[float]] | None = None,
        road_width_m: float = 7.0,
        road_length_m: float = 90.0,
        glare_suppression: bool = True,
    ):
        self.w = frame_width
        self.h = frame_height
        self.dt = 1.0 / max(1.0, fps)
        self.road_width_m = road_width_m
        self.road_length_m = road_length_m
        self.glare_suppression = glare_suppression

        if src_norm is None:
            src_norm = [
                [0.40, 0.44],
                [0.60, 0.44],
                [0.88, 0.92],
                [0.12, 0.92],
            ]

        src_pts = np.array([[p[0] * self.w, p[1] * self.h] for p in src_norm], dtype=np.float32)
        dst_pts = np.array(
            [
                [0.0, road_length_m],
                [road_width_m, road_length_m],
                [road_width_m, 0.0],
                [0.0, 0.0],
            ],
            dtype=np.float32,
        )
        self.homography = cv2.getPerspectiveTransform(src_pts, dst_pts)
        self.src_poly = src_pts.astype(np.int32)

        self.bg_sub = cv2.createBackgroundSubtractorMOG2(
            history=180, varThreshold=32, detectShadows=True
        )
        self.clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
        self.kernel_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        self.kernel_close = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9))

        self.tracks: Dict[int, _KalmanTrack] = {}
        self.next_id = 1
        self.yolo_model: Optional[object] = None
        weights = Path(__file__).resolve().parent.parent / "yolov8n.pt"
        if YOLO is not None and weights.exists():
            self.yolo_model = YOLO(str(weights))

    def pixel_to_world(self, px: float, py: float) -> Tuple[float, float]:
        pt = np.array([[[px, py]]], dtype=np.float32)
        mapped = cv2.perspectiveTransform(pt, self.homography)
        return float(mapped[0, 0, 0]), float(mapped[0, 0, 1])

    def _preprocess_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, float]:
        """Suppress night headlight bloom and enhance low-light/fog contrast; return noise_scale."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        mean_lum = float(np.mean(gray))
        contrast = float(np.std(gray))

        if not self.glare_suppression:
            return frame, 1.0

        if mean_lum < 65.0:
            # Clamp extreme specular glare bloom without amplifying dark background noise
            clipped = np.clip(frame, 0, 185).astype(np.uint8)
            smoothed = cv2.GaussianBlur(clipped, (5, 5), 0)
            return smoothed, 1.6

        if contrast < 36.0:
            lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
            l_ch, a_ch, b_ch = cv2.split(lab)
            l_eq = self.clahe.apply(l_ch)
            enhanced = cv2.cvtColor(cv2.merge((l_eq, a_ch, b_ch)), cv2.COLOR_LAB2BGR)
            return enhanced, 1.4

        return frame, 1.0

    def _detect_candidates(self, frame: np.ndarray) -> Tuple[List[Tuple[int, int, int, int, float, Optional[str]]], float]:
        proc, noise_scale = self._preprocess_frame(frame)
        if self.yolo_model is not None:
            preds = self.yolo_model.predict(proc, imgsz=416, conf=0.30, classes=[2, 3, 5, 7], verbose=False)
            detections: List[Tuple[int, int, int, int, float, Optional[str]]] = []
            if preds and len(preds) > 0 and preds[0].boxes is not None:
                for box in preds[0].boxes:
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    cls_id = int(box.cls[0].item())
                    conf = float(box.conf[0].item())
                    bw, bh = int(x2 - x1), int(y2 - y1)
                    if bw >= 12 and bh >= 12:
                        detections.append((int(x1), int(y1), bw, bh, round(conf, 2), COCO_TO_CLASS.get(cls_id, "car")))
            return detections, noise_scale

        fg = self.bg_sub.apply(proc)
        _, mask = cv2.threshold(fg, 200, 255, cv2.THRESH_BINARY)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self.kernel_open)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, self.kernel_close)

        roi_mask = np.zeros_like(mask)
        cv2.fillPoly(roi_mask, [self.src_poly], 255)
        mask = cv2.bitwise_and(mask, roi_mask)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        detections = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < 180 or area > 45000:
                continue
            x, y, bw, bh = cv2.boundingRect(cnt)
            if bw < 10 or bh < 10:
                continue
            aspect = bw / float(bh)
            if aspect < 0.3 or aspect > 4.0:
                continue
            conf = min(0.99, 0.55 + area / 12000.0)
            detections.append((x, y, bw, bh, round(conf, 2), None))
        return detections, noise_scale

    def _classify_world_width(self, x: int, y: int, bw: int, bh: int) -> Tuple[str, float]:
        lx, _ = self.pixel_to_world(x, y + bh)
        rx, _ = self.pixel_to_world(x + bw, y + bh)
        width_m = abs(rx - lx)
        if width_m < 1.15:
            return "two_wheeler", round(width_m, 2)
        if width_m <= 2.25:
            return "car", round(width_m, 2)
        return "heavy_vehicle", round(width_m, 2)

    def step(self, frame: np.ndarray) -> List[TrackedVehicle]:
        """Process one BGR frame using Hungarian assignment + heteroscedastic Kalman."""
        detections, noise_scale = self._detect_candidates(frame)

        track_ids = list(self.tracks.keys())
        preds: List[Tuple[float, float]] = []
        for tid in track_ids:
            preds.append(self.tracks[tid].predict())
            self.tracks[tid].missed += 1

        det_world: List[Tuple[float, float]] = []
        det_widths: List[Tuple[str, float]] = []
        for x, y, bw, bh, _, yolo_cls in detections:
            det_world.append(self.pixel_to_world(x + bw * 0.5, y + bh))
            w_cls, w_m = self._classify_world_width(x, y, bw, bh)
            det_widths.append((yolo_cls or w_cls, w_m))

        matched_tracks = set()
        matched_dets = set()
        det_conf: Dict[int, float] = {}

        if track_ids and detections:
            cost = np.full((len(track_ids), len(detections)), 1e6, dtype=np.float32)
            for ti, (px_m, py_m) in enumerate(preds):
                for di, (dx_m, dy_m) in enumerate(det_world):
                    dist = float(np.hypot(px_m - dx_m, py_m - dy_m))
                    if dist < 10.5:
                        cost[ti, di] = dist
            row_ind, col_ind = linear_sum_assignment(cost)
            for r, c in zip(row_ind, col_ind):
                if cost[r, c] < 10.5:
                    tid = track_ids[r]
                    x, y, bw, bh, conf, _ = detections[c]
                    dx_m, dy_m = det_world[c]
                    _, w_m = det_widths[c]
                    self.tracks[tid].update(dx_m, dy_m, (x, y, bw, bh), w_m, noise_scale=noise_scale)
                    matched_tracks.add(tid)
                    matched_dets.add(c)
                    det_conf[tid] = conf

        for di, (x, y, bw, bh, conf, _) in enumerate(detections):
            if di in matched_dets:
                continue
            dx_m, dy_m = det_world[di]
            vcls, w_m = det_widths[di]
            if 0.0 <= dy_m <= self.road_length_m:
                trk = _KalmanTrack(self.next_id, dx_m, dy_m, self.dt, (x, y, bw, bh), vcls, w_m)
                self.tracks[self.next_id] = trk
                det_conf[self.next_id] = conf
                self.next_id += 1

        stale = [tid for tid, trk in self.tracks.items() if trk.missed > 6]
        for tid in stale:
            del self.tracks[tid]

        results: List[TrackedVehicle] = []
        for tid, trk in self.tracks.items():
            if trk.missed > 1 or trk.age < 4:
                continue
            spd = trk.speed_kmh()
            if spd < 3.0 or spd > 180.0:
                continue
            results.append(
                TrackedVehicle(
                    track_id=tid,
                    bbox=trk.bbox,
                    pos_m=trk.pos_m(),
                    speed_kmh=spd,
                    speed_std_kmh=trk.speed_std_kmh(),
                    vehicle_class=trk.vehicle_class,
                    world_width_m=trk.world_width_m,
                    confidence=det_conf.get(tid, 0.75),
                    age_frames=trk.age,
                    missed_frames=trk.missed,
                    history_m=list(trk.history_m),
                )
            )
        return results

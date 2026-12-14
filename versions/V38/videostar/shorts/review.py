"""Observable continuity signals, not an estimate of audience appeal. For short CFR shots."""

from pathlib import Path
import hashlib
import numpy as np
import cv2 as cv
from .. import qc, mix

cv.setNumThreads(1)


def spans(values, fps, seconds=0.12):
    hits = np.flatnonzero(np.diff(np.r_[0, np.asarray(values, dtype=int), 0]))
    return [
        [round(a / fps, 3), round(b / fps, 3)]
        for a, b in hits.reshape(-1, 2)
        if b - a >= max(2, round(seconds * fps))
    ]


def roi(frame, rule):
    a, b = rule["region"]
    return frame[int(a * len(frame)) : int(b * len(frame))]


def prop_boxes(frame, rule):
    crop = roi(frame, rule)
    if rule["kind"] == "cool_paper":
        b, g, r = cv.split(crop.astype(np.int16))
        m = (
            (b > 137)
            & (b - r > 4)
            & (b - g > 4)
            & (r > 100)
            & (g > 105)
            & (abs(r - g) < 35)
        )
    elif rule["kind"] == "hsv":
        m = cv.inRange(
            cv.cvtColor(crop, cv.COLOR_BGR2HSV), tuple(rule["low"]), tuple(rule["high"])
        )
    else:
        raise ValueError("Unknown prop classifier")
    mask = cv.morphologyEx(m.astype("uint8"), cv.MORPH_OPEN, np.ones((5, 5), "uint8"))
    # Close narrow gaps caused by an occluding mouth or hand.
    mask = cv.morphologyEx(mask, cv.MORPH_CLOSE, np.ones((3, 11), "uint8"))
    result = []
    for x, y, w, h, area in cv.connectedComponentsWithStats(mask)[2][1:]:
        if (
            w >= rule["min_span"] * frame.shape[1]
            and area > 450
            and w / h >= rule.get("aspect", 1.45)
        ):
            result.append(
                [int(x), int(y + rule["region"][0] * len(frame)), int(w), int(h)]
            )
    return merge_aligned(result) if rule.get("join_occlusions") else result


def merge_aligned(boxes):
    # Treat horizontally aligned ends separated by a short gap as one occluded object.
    out = []
    for x, y, w, h in sorted(boxes):
        for box in out:
            a, b, u, v = box
            if abs(y + h / 2 - b - v / 2) < 0.45 * min(
                h, v
            ) and 0 <= x - a - u <= 0.8 * max(u, w):
                box[:] = [a, min(y, b), x + w - a, max(y + h, b + v) - min(y, b)]
                break
        else:
            out.append([x, y, w, h])
    return out


def signal(frame, rule):
    hue, sat, val = cv.split(cv.cvtColor(roi(frame, rule), cv.COLOR_BGR2HSV))
    a, b = rule["hue"]
    return float(np.mean((hue >= a) & (hue <= b) & (sat > 90) & (val > 140)))


def track(a, b):
    p = cv.goodFeaturesToTrack(a, 120, 0.012, 7)
    if p is None or len(p) < 10:
        return None
    q, ok, _ = cv.calcOpticalFlowPyrLK(a, b, p, None)
    back, status, _ = cv.calcOpticalFlowPyrLK(b, a, q, None)
    keep = (
        (ok.ravel() == 1)
        & (status.ravel() == 1)
        & (np.linalg.norm((p - back)[:, 0], axis=1) < 1.5)
    )
    return float(keep.mean())


def gaze_error(eyes, target):
    # Optional screen-space landmark input, one [inner, outer, iris] triple per eye.
    errors = []
    for left, right, pupil in np.asarray(eyes, float):
        mid = (left + right) * 0.5
        look = pupil - mid
        goal = np.array(target) - mid
        if (
            np.linalg.norm(look) < 0.04 * np.linalg.norm(right - left)
            or np.linalg.norm(goal) == 0
        ):
            continue
        errors.append(
            np.dot(look, goal) / (np.linalg.norm(look) * np.linalg.norm(goal))
        )
    return float(np.median(errors)) if errors else None


def evaluate(path, checks, landmarks=None):
    path = str(path)
    info = qc.probe(path)
    fps = info["fps"]
    if not (1 <= fps <= 120 and 0 < info["duration"] <= 30):
        raise ValueError("Expected a short constant-frame-rate take")
    issues = []

    def flag(code, intervals, penalty, fix):
        issues.append(dict(code=code, intervals=intervals, penalty=penalty, fix=fix))

    cap = cv.VideoCapture(path)
    boxes = []
    signals = []
    kept = []
    frames = []
    gaze = []
    try:
        while True:
            ok, img = cap.read()
            if not ok:
                break
            fr = cv.resize(
                img,
                (360, round(360 * info["height"] / info["width"])),
                interpolation=cv.INTER_AREA,
            )
            if "prop" in checks:
                boxes.append(prop_boxes(fr, checks["prop"]))
            if "signal" in checks:
                signals.append(signal(fr, checks["signal"]))
            gray = cv.cvtColor(fr, cv.COLOR_BGR2GRAY)
            gray = gray[int(0.22 * len(gray)) : int(0.74 * len(gray))]
            if frames:
                kept.append(track(frames[-1], gray))
            row = (landmarks or {}).get(str(len(frames)))
            gaze.append(gaze_error(row["eyes"], row["target"]) if row else None)
            frames.append(gray)
    finally:
        cap.release()
    if len(frames) < 3:
        raise ValueError("Not enough decodable frames")
    data = np.stack(frames).astype("float32") / 255
    cuts = qc.cut_times(data, fps)
    static = spans(np.abs(np.diff(data, axis=0)).mean((1, 2)) < 0.002, fps, 0.5)
    loss = spans([v is not None and v < 0.55 for v in kept], fps, 0.12)
    flicker = qc.flicker(data)
    if cuts:
        flag("cut", cuts, 12, "Keep camera movement continuous with no splice.")
    if static:
        flag(
            "freeze",
            static,
            min(60, round(15 + 60 * sum(b - a for a, b in static) / info["duration"])),
            "Keep the subject alive with subtle motion through the ending.",
        )
    if loss:
        flag(
            "track_loss",
            loss,
            10,
            "Reduce camera jerk and occlusion. Maintain subject identity.",
        )
    if flicker > 0.015:
        flag("exposure", [], 8, "Lock exposure and lighting.")
    if abs(len(frames) / fps - 5) > 0.11:
        flag("length", [], 12, "Deliver five seconds.")
    if fps < 23.9:
        flag("cadence", [], 4, "Use at least 24 fps for delivery.")
    if min(info["height"], info["width"]) < 1080:
        flag("size", [], 3, "Deliver native 1080-pixel width if available.")
    metrics = dict(
        frames=len(frames),
        flicker=round(flicker, 5),
        track_samples=sum(v is not None for v in kept),
        gaze_samples=sum(x is not None for x in gaze),
    )
    if metrics["track_samples"] < len(frames) / 3:
        flag("untrackable", [], 8, "Maintain textured surfaces and subject detail.")
    if landmarks:
        miss = spans([v is not None and v < -0.35 for v in gaze], fps, 0.25)
        if miss:
            flag("gaze", miss, 9, "Orient both eyes toward the interaction.")
    if boxes:
        rule = checks["prop"]
        presence = np.mean([bool(x) for x in boxes])
        metrics["prop_presence"] = round(float(presence), 3)
        dup = spans([len(x) > rule["max_count"] for x in boxes], fps)
        if dup:
            i = round(dup[0][0] * fps)
            metrics["example_boxes_360px"] = boxes[i]
            flag("extra_prop", dup, 30, checks["continuity"])
        if presence < rule["min_presence"]:
            flag("unconfirmed_prop", [], 14, "Keep the prop visible and unobstructed.")
    if signals:
        rule = checks["signal"]
        hits = spans(np.array(signals) > rule["min_fraction"], fps)
        metrics["signal_intervals"] = hits
        if not hits or not rule["window"][0] <= hits[0][0] <= rule["window"][1]:
            flag("signal_timing", hits, 20, checks["continuity"])
    if info["audio"]:
        m = mix.measure_lufs(path)
        metrics["lufs"] = m["input_i"]
        metrics["true_peak"] = m["input_tp"]
        if abs(float(m["input_i"]) + 14) > 1.1 or float(m["input_tp"]) > -1:
            flag("mix", [], 6, "Master the audio after editing.")
    else:
        flag("silent", [], 6, "Add the sound bed in post.")
    with open(path, "rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return dict(
        file=Path(path).name,
        sha256=digest,
        info=info,
        metrics=metrics,
        issues=issues,
        score=max(0, 100 - sum(x["penalty"] for x in issues)),
        manual_review=[
            "identity and anatomy",
            "story and readability",
            "contact and chronology",
        ]
        + (
            ["eye direction"]
            if checks.get("gaze") != "none" and not metrics["gaze_samples"]
            else []
        ),
    )

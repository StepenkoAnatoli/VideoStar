"""The sunrise clip came back with the tower dark, and the story needs it lit. This paints the light
into the gap and its glow and reflection into the water, following the camera's slow rise.

  python productions/imagine_grok/light.py DAWN.mp4 OUT.mp4      (from versions/V41)

The numbers are measured on that one clip (1280x720, 120 frames); another clip needs its own.
"""
import subprocess, sys
import cv2
import numpy as np

W, H, FRAMES = 1280, 720, 120


def light(img: np.ndarray, i: int) -> np.ndarray:
    u, k = i / (FRAMES - 1), np.clip((i - 14) / 34, 0, 1)
    k = k * k * (3 - 2 * k)
    left, right, top = 628 - u, 655 - 3 * u, 117 + 11 * u
    g = img.astype(np.float32)
    x, y = np.arange(W, dtype=np.float32)[None], np.arange(H, dtype=np.float32)[:, None]
    m = np.zeros((H, W), np.float32)
    m[int(top):386, int(left) + 1:int(right)] = 1
    m[372:386] *= np.linspace(1, 0.25, 14, dtype=np.float32)[:, None]
    m = cv2.GaussianBlur(m, (0, 0), 1.1)
    lum = g.mean(2) / 255
    core = m * np.where(y > 300, np.clip((lum - 0.22) * 4, 0, 1), 1)          # the people stay in front of it
    glow = cv2.GaussianBlur(m, (0, 0), 9) * 0.8 + cv2.GaussianBlur(m, (0, 0), 38) * 1.7 + cv2.GaussianBlur(m, (0, 0), 95) * 2.0
    water = np.exp(-((x - (left + right) / 2) / 26) ** 2) * np.clip((y - 392) / 10, 0, 1) * np.exp(-np.clip(y - 392, 0, None) / 150) * np.clip((lum - 0.20) * 2.6, 0, 1.2)
    add = (core * 235 + glow * 92)[..., None] * np.float32([0.80, 0.93, 1.0]) + water[..., None] * 150 * np.float32([0.72, 0.90, 1.0])
    return np.clip(255 - (255 - g) * (1 - np.clip(add * k / 255, 0, 0.985)), 0, 255).astype(np.uint8)


def main(src: str, out: str) -> None:
    cap = cv2.VideoCapture(src)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                           "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", "-c:a", "copy", out],
                          stdin=subprocess.PIPE)
    i = 0
    while True:
        ok, img = cap.read()
        if not ok:
            break
        if img.shape[:2] != (H, W):
            raise SystemExit(f"{src} is {img.shape[1]}x{img.shape[0]}; this is for {W}x{H}")
        ff.stdin.write(light(img, i).tobytes())
        i += 1
    ff.stdin.close()
    if ff.wait() or i != FRAMES:
        raise SystemExit(f"ffmpeg failed, or {src} has {i} frames instead of {FRAMES}")


if __name__ == "__main__":
    main(*sys.argv[1:])

"""Burn-in and screen-recording fit, with FFmpeg on synthetic clips. Skipped without FFmpeg."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import caption  # noqa: E402
import captions as C  # noqa: E402
import screen  # noqa: E402

HAVE_FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", *args], check=True)


def frame(path, t, w, h, crop=None):
    """Raw RGB bytes of the frame at time t, optionally cropped to (x, y, cw, ch)."""
    vf = f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}" if crop else "null"
    out = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{t}", "-i", path, "-frames:v", "1",
                          "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return out


def mean_abs_diff(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / max(1, len(a))


@unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg and ffprobe")
class Burn(unittest.TestCase):
    def test_captions_appear_only_while_their_cue_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = os.path.join(tmp, "a dir: with, [odd] 'chars'")
            os.makedirs(tmp)
            src, out, srt = (os.path.join(tmp, n) for n in ("in.mp4", "out.mp4", "c.srt"))
            ff("-f", "lavfi", "-i", "color=c=0x202830:s=540x960:r=30:d=3",
               "-f", "lavfi", "-i", "sine=f=440:d=3", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-c:a", "aac", src)
            with open(srt, "w", encoding="utf-8") as f:
                f.write(C.to_srt([C.Cue(1.0, 2.0, ["Hold short."])]))
            caption.burn(src, srt, out, size=48, margin=150)
            band = (0, 960 - 150 - 120, 540, 140)       # lower third, where the caption sits
            before, during, after = (frame(p, t, 540, 960, band) for p, t in ((out, 0.5), (out, 1.5), (out, 2.6)))
            plain = frame(src, 1.5, 540, 960, band)
            self.assertLess(mean_abs_diff(before, plain), 1.0)
            self.assertLess(mean_abs_diff(after, plain), 1.0)
            self.assertGreater(mean_abs_diff(during, plain), 5.0)
            # Audio is copied, not dropped.
            streams = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type",
                                      "-of", "csv=p=0", out], capture_output=True, text=True).stdout.split()
            self.assertEqual(sorted(streams), ["audio", "video"])

    def test_font_folder_is_found(self):
        self.assertTrue(os.path.isfile(os.path.join(caption.FONTS, "SpaceGrotesk_700Bold.ttf")))


@unittest.skipUnless(HAVE_FFMPEG, "needs ffmpeg and ffprobe")
class ScreenFit(unittest.TestCase):
    def make_recording(self, tmp, audio=True):
        src = os.path.join(tmp, "rec.mp4")
        args = ["-f", "lavfi", "-i", "testsrc2=s=1280x720:r=24:d=2"]
        if audio:
            args += ["-f", "lavfi", "-i", "sine=f=300:d=2", "-shortest", "-c:a", "aac"]
        ff(*args, "-c:v", "libx264", "-pix_fmt", "yuv420p", src)
        return src

    def test_landscape_recording_becomes_vertical_cfr(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = self.make_recording(tmp)
            out = os.path.join(tmp, "fit.mp4")
            info = screen.fit(src, out, size=(540, 960), fps=30, pad=20)
            self.assertEqual((info["width"], info["height"]), (540, 960))
            self.assertAlmostEqual(info["fps"], 30.0)
            self.assertAlmostEqual(info["avg_fps"], 30.0, places=1)
            self.assertAlmostEqual(info["duration"], 2.0, delta=0.1)
            self.assertTrue(info["audio"])
            # The picture fills the width less the pad and sits in the middle: the centre of the
            # output matches the centre of the recording, scaled.
            w = 540 - 40
            h = round(720 * w / 1280 / 2) * 2
            mid = frame(out, 1.0, 540, 960, (20 + w // 4, (960 - h) // 2 + h // 4, w // 2, h // 2))
            ref_path = os.path.join(tmp, "ref.mp4")
            ff("-i", src, "-vf", f"scale={w}:{h},fps=30", "-an", "-c:v", "libx264", "-crf", "18", ref_path)
            ref = frame(ref_path, 1.0, w, h, (w // 4, h // 4, w // 2, h // 2))
            self.assertLess(mean_abs_diff(mid, ref), 12.0)
            # Above the picture is the blurred fill, not black bars.
            top = frame(out, 1.0, 540, 960, (0, 0, 540, 100))
            self.assertGreater(sum(top) / len(top), 15)

    def test_focus_and_trim(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = self.make_recording(tmp, audio=False)
            out = os.path.join(tmp, "fit.mp4")
            info = screen.fit(src, out, size=(540, 960), focus="0,0,640,360", start=0.5, end=1.5)
            self.assertAlmostEqual(info["duration"], 1.0, delta=0.1)
            self.assertFalse(info["audio"])

    def test_bad_input_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = self.make_recording(tmp, audio=False)
            with self.assertRaises(ValueError):
                screen.fit(src, os.path.join(tmp, "x.mp4"), focus="1200,0,200,200")
            with self.assertRaises(ValueError):
                screen.parse_size("1081x1920")
            with self.assertRaises(ValueError):
                screen.fit(src, os.path.join(tmp, "x.mp4"), start=1.0, end=0.5)


if __name__ == "__main__":
    unittest.main()

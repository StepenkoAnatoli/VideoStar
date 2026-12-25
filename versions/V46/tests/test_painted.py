"""Tests of the painter's own files. No picture is painted. Run in versions/V46: python -m unittest tests.test_painted -v"""
import importlib.util
import os
import signal
import subprocess
import sys
import tempfile
import unittest

PAINTED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "painted")
TORCH = all(importlib.util.find_spec(m) for m in ("torch", "safetensors", "accelerate"))


class Whole(unittest.TestCase):
    """The small copy of the model takes minutes to write. A run that is killed meanwhile must not leave half of it under its name."""

    def start(self, folder, body):
        return subprocess.run([sys.executable, "-c", f"import os, signal, sys\nsys.path.insert(0, {PAINTED!r})\nfrom whole import whole\nPATH = {os.path.join(folder, 'm.safetensors')!r}\n{body}"], capture_output=True, text=True)

    def test_a_killed_writer_leaves_nothing_under_the_name_and_the_next_one_works(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "m.safetensors")
            r = self.start(d, "def half(p):\n    f = open(p, 'wb'); f.write(b'half'); f.flush()\n    assert not os.path.exists(PATH)\n    os.kill(os.getpid(), signal.SIGKILL)\nwhole(PATH, half)")
            self.assertEqual(r.returncode, -signal.SIGKILL, r.stderr)
            self.assertFalse(os.path.exists(path))
            self.assertTrue(os.listdir(d))                                  # it did write something
            r = self.start(d, "whole(PATH, lambda p: open(p, 'wb').write(b'all of it'))")
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(path, "rb") as f:
                self.assertEqual(f.read(), b"all of it")
            self.assertEqual(os.listdir(d), ["m.safetensors"])

    def test_the_painter_keeps_nothing_another_way(self):
        with open(os.path.join(PAINTED, "klein.py"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.count("save_file("), 1)
        self.assertIn("whole(path, lambda p: save_file(out, p))", text)
        self.assertIn("whole(key(p), lambda f: torch.save(x, f))", text)       # what it keeps of each description

    @unittest.skipUnless(TORCH, "needs torch, safetensors and accelerate: run it with the painter's Python")
    def test_the_real_loader_starts_again_after_a_kill(self):
        body = """
import os, signal, sys
sys.argv = ["klein.py"]
sys.path.insert(0, %r)
src = open(os.path.join(%r, "klein.py"), encoding="utf-8").read()
g = {"__name__": "klein"}
exec(compile(src[:src.index("\\n\\n\\n", src.index("def fill("))], "klein.py", "exec"), g)
import torch
M = lambda: torch.nn.Sequential(torch.nn.Linear(8, 4))
home = os.environ["KLEIN"] + "/m"
if not os.path.exists(home):
    os.makedirs(home); g["save_file"](M().state_dict(), home + "/x.safetensors")
if sys.stdin.read() == "kill":
    def dies(o, p):
        open(p, "wb").write(b"half"); os.kill(os.getpid(), signal.SIGKILL)
    g["save_file"] = dies
m = M().to("meta"); g["fill"](m, "m"); print("loaded", type(m[0]).__name__)
""" % (PAINTED, PAINTED)
        with tempfile.TemporaryDirectory() as d:
            env = {**os.environ, "KLEIN": d, "KLEIN_INT8": os.path.join(d, "i8"), "MALLOC_ARENA_MAX": "2"}
            run = lambda word: subprocess.run([sys.executable, "-c", body], input=word, capture_output=True, text=True, env=env)
            self.assertEqual(run("kill").returncode, -signal.SIGKILL)
            r = run("")
            self.assertIn("loaded", r.stdout, r.stderr[-600:])


if __name__ == "__main__":
    unittest.main()

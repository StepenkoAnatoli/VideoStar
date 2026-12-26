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

    def twice(self, body, **env):
        """Ask for the same prompt in two processes. The first is killed half way through writing it down."""
        with tempfile.TemporaryDirectory() as d:
            kept = os.path.join(d, "i8", "prompts")
            run = lambda word: subprocess.run([sys.executable, "-c", f"PAINTED = {PAINTED!r}\n" + body], input=word, capture_output=True, text=True,
                                              env={**os.environ, "KLEIN": os.path.join(d, "home"), "KLEIN_INT8": os.path.join(d, "i8"), "MALLOC_ARENA_MAX": "2", **env})
            r = run("kill")
            self.assertEqual(r.returncode, -signal.SIGKILL, r.stderr[-900:])
            self.assertEqual([n for n in os.listdir(kept) if n.endswith(".pt")], [], "half a file has the name of a whole one")
            self.assertEqual(len(os.listdir(kept)), 1)                      # it did write something
            r = run("")
            self.assertIn("same prompt loaded", r.stdout, r.stderr[-900:])
            self.assertEqual(len([n for n in os.listdir(kept) if n.endswith(".pt")]), 1)
            r = run("kill")                                                 # it is there now: nothing is written, so nothing dies
            self.assertIn("same prompt loaded", r.stdout, r.stderr[-900:])

    def test_a_prompt_is_kept_again_after_a_kill(self):
        """The painter's own encode(), with stand-ins for the libraries, so that it runs on every machine."""
        self.twice("""
import os, pickle, signal, sys
from unittest.mock import MagicMock
torch = MagicMock(); torch.nn.Module = object
for name in ("torch", "torch.nn", "torch.nn.functional", "accelerate", "safetensors", "safetensors.torch", "transformers", "diffusers"):
    sys.modules[name] = MagicMock()
sys.modules["torch"], sys.modules["torch.nn"] = torch, torch.nn
class Any:
    def __init__(self, *a):
        pass
enc = Any(); enc.model = Any(); enc.model.rotary_emb = Any()
sys.modules["transformers"].Qwen3ForCausalLM = lambda cfg: enc
sys.modules["diffusers"].Flux2KleinPipeline._get_qwen3_prompt_embeds = lambda enc, tok, p, **k: ["numbers for", p]
kill = sys.stdin.read() == "kill"
def save(x, p):
    data = pickle.dumps(x)
    with open(p, "wb") as f:
        f.write(data[:len(data) // 2] if kill else data)
    if kill:
        os.kill(os.getpid(), signal.SIGKILL)
def load(p):
    with open(p, "rb") as f:
        return pickle.load(f)
torch.save, torch.load = save, load
sys.path.insert(0, PAINTED)
import klein
klein.fill = lambda *a: None
assert klein.encode(["a red door"]) == {"a red door": ["numbers for", "a red door"]}
print("same prompt loaded")
""")

    @unittest.skipUnless(TORCH and all(importlib.util.find_spec(m) for m in ("transformers", "diffusers")), "needs the painter's Python")
    def test_a_prompt_is_kept_again_after_a_kill_with_the_real_libraries(self):
        """The same with a real, very small text model: its words, its layers, torch.save and torch.load."""
        self.twice("""
import json, os, signal, sys
import torch
from transformers import PreTrainedTokenizerFast, Qwen3Config, Qwen3ForCausalLM
from tokenizers import Tokenizer, models, pre_tokenizers
home = os.environ["KLEIN"]
if not os.path.exists(home):
    t = Tokenizer(models.WordLevel({"[PAD]": 0, "[UNK]": 1, "a": 2, "red": 3, "door": 4}, "[UNK]")); t.pre_tokenizer = pre_tokenizers.Whitespace()
    t = PreTrainedTokenizerFast(tokenizer_object=t, pad_token="[PAD]", unk_token="[UNK]")
    t.chat_template = "{% for m in messages %}{{ m['content'] }}{% endfor %}"; t.save_pretrained(home + "/tokenizer")
    torch.manual_seed(1)
    Qwen3ForCausalLM(Qwen3Config(vocab_size=8, hidden_size=16, intermediate_size=16, num_hidden_layers=28, num_attention_heads=2, num_key_value_heads=2, head_dim=8)).save_pretrained(home + "/text_encoder")
kill, real = sys.stdin.read() == "kill", torch.save
def save(x, p):
    real(x, p)
    if kill:
        os.truncate(p, os.path.getsize(p) // 2); os.kill(os.getpid(), signal.SIGKILL)
torch.save = save
sys.path.insert(0, PAINTED)
import klein
x = klein.encode(["a red door"])["a red door"]
assert x.shape == (1, 512, 48) and torch.isfinite(x).all(), x.shape
print("same prompt loaded")
""")


if __name__ == "__main__":
    unittest.main()

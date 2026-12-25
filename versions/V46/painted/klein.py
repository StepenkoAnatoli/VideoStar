"""FLUX.2 klein 4B on a processor without a graphics card. Weights are kept as 8-bit integers (half the
memory) and multiplied as bfloat16, which AMX processors do in hardware. The text encoder and the
picture model are never in memory together.

    python klein.py jobs.json      [{"out", "prompt", "w", "h", "seed", "steps", "refs": [png, ...]}]
"""
import gc, glob, hashlib, json, os, sys, time
if os.environ.get("MALLOC_ARENA_MAX") != "2":                              # give freed memory back at once: it is the narrowest thing here
    os.environ.update(MALLOC_MMAP_THRESHOLD_="262144", MALLOC_TRIM_THRESHOLD_="262144", MALLOC_ARENA_MAX="2"); os.execv(sys.executable, [sys.executable, *sys.argv])
import torch, torch.nn as nn, torch.nn.functional as F
from accelerate import init_empty_weights
from safetensors import safe_open
from safetensors.torch import save_file, load_file

HOME = os.environ.get("KLEIN", "/home/claude/x/models/klein")
INT8 = os.environ.get("KLEIN_INT8", "/home/claude/x/models/klein-int8")
PASSES = int(os.environ.get("PASSES", "2"))
AMX = "amx_int8" in open("/proc/cpuinfo").read()
BF = torch.bfloat16 if AMX else torch.float32          # without AMX, bfloat16 is emulated and 15 times slower than whole numbers
torch.set_num_threads(int(os.environ.get("THREADS", "2"))); torch.set_grad_enabled(False)
torch.backends.quantized.engine = "fbgemm"                         # onednn is a little faster but keeps a second copy of every weight


def trim():
    import ctypes
    gc.collect(); ctypes.CDLL("libc.so.6").malloc_trim(0)


class Int8Linear(nn.Module):
    def __init__(self, weight, scale, bias):
        super().__init__()
        self.weight, self.scale, self.bias = weight, scale, bias
        self.out_features, self.in_features = weight.shape

    def forward(self, x):
        y = F.linear(x.to(BF), self.weight.to(BF)) * self.scale.to(BF)
        return (y if self.bias is None else y + self.bias.to(BF)).to(x.dtype)


class VnniLinear(nn.Module):
    """Weights and input as 8-bit whole numbers, for processors with VNNI and no AMX."""
    def __init__(self, weight, scale, bias):
        super().__init__()
        self.out_features, self.in_features = weight.shape
        q = torch._make_per_channel_quantized_tensor(weight, scale.double(), torch.zeros(weight.shape[0], dtype=torch.long), 0)
        self.p, self.b = torch.ops.quantized.linear_prepack(q, None), None if bias is None else bias.float()

    def forward(self, x):
        """Each row has its own scale, because a few tokens are a thousand times larger than the rest; then what the
        rounding lost goes through once more. One pass alone turns the painting into noise."""
        z = x.reshape(-1, x.shape[-1]); y = torch.empty(z.shape[0], self.out_features, dtype=x.dtype); q = torch.ops.quantized.linear_dynamic
        for i in range(0, z.shape[0], 512):                                  # in parts: the working copies stay small
            r = z[i:i + 512].float(); c = r.abs().amax(1, keepdim=True).clamp_min(1e-12); r = r / c
            out = q(r, self.p)
            for _ in range(PASSES - 1 if self.in_features > self.out_features else 0):   # the narrowing layers lose the most
                k, o = torch._choose_qparams_per_tensor(r, False); r = r - ((r / k).round().add_(o).clamp_(0, 255).sub_(o)).mul_(k)
                if float(r.abs().max()) > 0:
                    out += q(r, self.p)
            y[i:i + 512] = out
            y[i:i + 512] *= c
            if self.b is not None:
                y[i:i + 512] += self.b
        return y.reshape(*x.shape[:-1], -1)


def fill(model, name, skip=lambda k: False):
    """Load a model made on the meta device, linear layers as int8. The int8 file is made once."""
    path, lin = f"{INT8}/{name}.safetensors", {n for n, m in model.named_modules() if isinstance(m, nn.Linear)}
    if not os.path.exists(path):
        os.makedirs(INT8, exist_ok=True); out = {}
        for f in sorted(glob.glob(f"{HOME}/{name}/*.safetensors")):
            with safe_open(f, "pt") as s:
                for k in s.keys():
                    if skip(k):
                        continue
                    t, m = s.get_tensor(k), k.rsplit(".", 1)
                    if m[0] in lin and m[1] == "weight":
                        t = t.float(); c = t.abs().amax(1).clamp_min(1e-12) / 127
                        out[k], out[m[0] + ".scale"] = (t / c[:, None]).round().clamp(-127, 127).to(torch.int8), c
                    else:
                        out[k] = t.to(BF).clone()
        save_file(out, path + ".part"); os.replace(path + ".part", path); del out; gc.collect()       # a half file is never taken for a whole one
    with safe_open(path, "pt") as sd:                                        # one tensor at a time: the file never sits in memory whole
        keys, done = set(sd.keys()), set()
        for n in sorted(lin):
            if n + ".scale" in keys:
                parent, leaf = n.rsplit(".", 1) if "." in n else ("", n); names = [n + e for e in (".weight", ".scale", ".bias")]
                w, c, bias = (sd.get_tensor(k) if k in keys else None for k in names); done |= set(names)
                setattr(model.get_submodule(parent), leaf, (Int8Linear if AMX else VnniLinear)(w, c, bias)); del w
        for k in keys - done:
            parent, leaf = k.rsplit(".", 1); mod, t = model.get_submodule(parent), sd.get_tensor(k)
            t = t.to(BF) if t.is_floating_point() else t.clone()
            mod._parameters[leaf] = nn.Parameter(t, requires_grad=False) if leaf in mod._parameters else t
    return model.eval()


def encode(prompts):
    from transformers import AutoTokenizer, AutoConfig, Qwen3ForCausalLM
    from diffusers import Flux2KleinPipeline as P
    cache = f"{INT8}/prompts"; os.makedirs(cache, exist_ok=True)
    key = lambda p: f"{cache}/{hashlib.sha256(p.encode()).hexdigest()[:24]}.pt"
    todo = [p for p in dict.fromkeys(prompts) if not os.path.exists(key(p))]
    if todo:
        tok, cfg = AutoTokenizer.from_pretrained(f"{HOME}/tokenizer"), AutoConfig.from_pretrained(f"{HOME}/text_encoder")
        cfg._attn_implementation = "sdpa"; cfg.num_hidden_layers = 27          # the picture model reads layers 9, 18 and 27
        with init_empty_weights():
            enc = Qwen3ForCausalLM(cfg)
        drop = lambda k: k.startswith("model.layers.") and int(k.split(".")[2]) >= 27 or k.startswith("lm_head")
        enc.lm_head = nn.Identity(); fill(enc, "text_encoder", drop)
        enc.model.norm = nn.Identity()                                       # hidden state 27 is taken before the last norm
        enc.model.rotary_emb = type(enc.model.rotary_emb)(cfg)
        for p in todo:
            torch.save(P._get_qwen3_prompt_embeds(enc, tok, p, dtype=BF, device="cpu"), key(p))
        del enc; gc.collect()
    return {p: torch.load(key(p)) for p in prompts}


def main(jobs):
    """Three rounds, so that the picture model and the big buffers of the encoder and decoder are never in memory together:
    reference pictures in, all paintings, pictures out. A job whose reference is painted here waits for the next batch."""
    from diffusers import Flux2KleinPipeline, Flux2Transformer2DModel, AutoencoderKLFlux2, FlowMatchEulerDiscreteScheduler
    from PIL import Image
    emb = encode([j["prompt"] for j in jobs]); t0 = time.time()
    def coder():
        v = AutoencoderKLFlux2.from_pretrained(f"{HOME}/vae", torch_dtype=BF); v.decoder.to(memory_format=torch.channels_last); return v
    while jobs:
        vae = coder(); real = vae.encode
        outs = {j["out"] for j in jobs}
        now = [j for j in jobs if not set(j.get("refs", [])) & outs]; jobs = [j for j in jobs if j not in now]; seen = {}
        key = lambda x: hashlib.sha256(x.float().numpy().tobytes()).hexdigest()

        class Stop(Exception):
            pass

        def first(x, *a, **k):
            seen[key(x)] = real(x, *a, **k); raise Stop
        net = None; mk = lambda n: Flux2KleinPipeline(scheduler=FlowMatchEulerDiscreteScheduler.from_pretrained(f"{HOME}/scheduler"), vae=vae, text_encoder=None, tokenizer=None, transformer=n, is_distilled=True)

        def paint(pipe, j, **k):
            refs = [Image.open(r).convert("RGB") for r in j.get("refs", [])] or None
            return pipe(image=refs, prompt_embeds=emb[j["prompt"]], width=j["w"], height=j["h"], num_inference_steps=j.get("steps", 4), guidance_scale=1.0,
                        generator=torch.Generator().manual_seed(j.get("seed", 0)), output_type="latent", **k).images
        with init_empty_weights():
            net = Flux2Transformer2DModel.from_config(Flux2Transformer2DModel.load_config(f"{HOME}/transformer"))
        vae.encode = first
        for j in now:
            if len(j.get("refs", [])) > 1:
                raise ValueError("one reference picture a job")
            if j.get("refs"):
                try:
                    paint(mk(net), j)
                except Stop:
                    pass
        vae.encode = lambda x, *a, **k: seen[key(x)]; del real; vae.decoder = nn.Identity(); vae.encoder = nn.Identity(); trim(); print(f"references {time.time() - t0:.0f} s", flush=True)
        t0 = time.time(); fill(net, "transformer"); trim(); print(f"model {time.time() - t0:.0f} s", flush=True)
        pipe, lat = mk(net), []; pipe.set_progress_bar_config(disable=True)
        for j in now:
            t0 = time.time(); last = [t0]
            def tick(p, i, t, kw):
                print(f"  step {i + 1} {time.time() - last[0]:.0f} s", flush=True); last[0] = time.time(); return kw
            lat.append(paint(pipe, j, callback_on_step_end=tick)); torch.save(lat[-1], j["out"] + ".latent"); print(f"painted {j['out']} {time.time() - t0:.0f} s", flush=True)
        del pipe, net, vae; trim(); vae = coder()
        for j, x in zip(now, lat):
            y = vae.decode(x if torch.is_tensor(x) else x[0][None], return_dict=False)[0]
            Image.fromarray(((y[0].float().clamp(-1, 1) + 1) * 127.5).round().byte().permute(1, 2, 0).numpy()).save(j["out"]); os.unlink(j["out"] + ".latent"); print(j["out"], flush=True); del y; gc.collect()
        t0 = time.time()


if __name__ == "__main__":
    import fcntl
    lock = open("/tmp/klein.lock", "w"); fcntl.flock(lock, fcntl.LOCK_EX)          # one at a time: two would not fit in memory
    main(json.load(open(sys.argv[1])))

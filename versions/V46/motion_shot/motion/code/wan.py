"""Wan 2.1 VACE 1.3B (open weights, Apache 2.0) on a processor without a graphics card.
Same idea as klein.py: linear weights kept as 8-bit integers, multiplied as bfloat16 (AMX), attention done in slices
so memory stays flat. The text encoder is never loaded here: prompts are encoded once by t5.py.

    python wan.py job.json
    job = {"out": "x.mp4", "prompt": "king_walk", "w": 320, "h": 576, "frames": 33, "seed": 0,
           "first": png, "last": png, "ref": [png], "control": folder_or_mp4, "control_prefix": "d_", "keys": {"32": png}, "init": "small.mp4.latent.pt", "init_steps": 1, "init_slice": [8, 17], "offset": 32, "steps": "dmd3" | "euler:8", "cfg": 1.0}
"""
import gc, json, math, os, resource, subprocess, sys, time
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from accelerate import init_empty_weights
from safetensors import safe_open
from safetensors.torch import save_file, load_file
from PIL import Image

HOME = os.environ.get("WAN", "/home/claude/x/motion/w")
BASE = os.environ.get("WAN_BASE", "fastwan")                     # which base weights the VACE layers sit on
BF = torch.bfloat16
torch.set_num_threads(int(os.environ.get("THREADS", "2"))); torch.set_grad_enabled(False)

RENAME = [("time_embedding.0", "condition_embedder.time_embedder.linear_1"), ("time_embedding.2", "condition_embedder.time_embedder.linear_2"),
          ("text_embedding.0", "condition_embedder.text_embedder.linear_1"), ("text_embedding.2", "condition_embedder.text_embedder.linear_2"),
          ("time_projection.1", "condition_embedder.time_proj"), ("head.modulation", "scale_shift_table"), ("head.head", "proj_out"),
          ("modulation", "scale_shift_table"), ("ffn.0", "ffn.net.0.proj"), ("ffn.2", "ffn.net.2"),
          ("norm2", "norm__placeholder"), ("norm3", "norm2"), ("norm__placeholder", "norm3"),
          ("self_attn.q", "attn1.to_q"), ("self_attn.k", "attn1.to_k"), ("self_attn.v", "attn1.to_v"), ("self_attn.o", "attn1.to_out.0"),
          ("self_attn.norm_q", "attn1.norm_q"), ("self_attn.norm_k", "attn1.norm_k"),
          ("cross_attn.q", "attn2.to_q"), ("cross_attn.k", "attn2.to_k"), ("cross_attn.v", "attn2.to_v"), ("cross_attn.o", "attn2.to_out.0"),
          ("cross_attn.norm_q", "attn2.norm_q"), ("cross_attn.norm_k", "attn2.norm_k"), ("before_proj", "proj_in"), ("after_proj", "proj_out")]


def rename(k):
    k = k.removeprefix("model.diffusion_model.").removeprefix("diffusion_model.")
    for a, b in RENAME:
        k = k.replace(a, b)
    return k


class Int8Linear(nn.Module):
    def __init__(self, weight, scale, bias):
        super().__init__()
        self.weight, self.scale, self.bias = weight, scale, bias
        self.out_features, self.in_features = weight.shape

    def forward(self, x):
        y = F.linear(x.to(BF), self.weight.to(BF)) * self.scale.to(BF)
        return (y if self.bias is None else y + self.bias.to(BF)).to(x.dtype)


def sliced_attention(query, key, value, attn_mask=None, dropout_p=0.0, is_causal=False, scale=None, **kw):
    """The same result as torch's attention, a slice of the queries at a time: the full table would not fit in memory."""
    rows = max(64, int(float(os.environ.get("ATTN_MB", "600")) * 2**20 / (2 * query.shape[1] * key.shape[-2] * query.element_size())))
    if attn_mask is not None or query.shape[-2] <= rows:
        return _sdpa(query, key, value, attn_mask=attn_mask, dropout_p=dropout_p, is_causal=is_causal, scale=scale, **kw)
    return torch.cat([_sdpa(query[..., i:i + rows, :], key, value, scale=scale) for i in range(0, query.shape[-2], rows)], -2)


_sdpa = F.scaled_dot_product_attention
F.scaled_dot_product_attention = sliced_attention


def int8_file():
    """Base network and VACE layers in one file with diffusers names; the big linear layers as int8. Made once."""
    path = f"{HOME}/int8/vace_{BASE}.safetensors"
    if os.path.exists(path):
        return path
    os.makedirs(f"{HOME}/int8", exist_ok=True); out = {}
    for src in (f"{HOME}/src/{BASE}.safetensors", f"{HOME}/src/vace_module.safetensors"):
        with safe_open(src, "pt") as s:
            for k in s.keys():
                n = rename(k); t = s.get_tensor(k)
                if n.startswith("model_type") or "to_gate_compress" in n:       # FastWan's sparse-attention gate: unused with full attention
                    continue
                if n.endswith(".weight") and t.ndim == 2 and n.startswith(("blocks.", "vace_blocks.")):
                    t = t.float(); c = t.abs().amax(1).clamp_min(1e-12) / 127
                    out[n], out[n[:-7] + ".scale"] = (t / c[:, None]).round().clamp(-127, 127).to(torch.int8), c
                else:
                    out[n] = t.to(BF).clone()
    save_file(out, path); del out; gc.collect()
    return path


def network():
    from diffusers import WanVACETransformer3DModel
    with init_empty_weights():
        net = WanVACETransformer3DModel.from_config(json.load(open(f"{HOME}/transformer_config.json")))
    want = set(net.state_dict().keys()); sd = load_file(int8_file())
    have = {k for k in sd if not k.endswith(".scale")}
    assert want == have, (sorted(want - have)[:8], sorted(have - want)[:8])
    for n, m in list(net.named_modules()):
        if isinstance(m, nn.Linear) and n + ".scale" in sd:
            parent, leaf = n.rsplit(".", 1)
            setattr(net.get_submodule(parent), leaf, Int8Linear(sd.pop(n + ".weight"), sd.pop(n + ".scale"), sd.pop(n + ".bias", None)))
    for k, t in sd.items():
        parent, leaf = k.rsplit(".", 1) if "." in k else ("", k)
        mod = net.get_submodule(parent) if parent else net
        mod._parameters[leaf] = nn.Parameter(t, requires_grad=False) if leaf in mod._parameters else t
    return net.eval()


def fit(path, w, h):
    """Picture scaled to cover w x h, centre crop."""
    im = Image.open(path).convert("RGB"); s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def frames_of(src, w, h, n, prefix="", offset=0):
    if os.path.isdir(src):
        files = sorted(f for f in os.listdir(src) if f.lower().endswith((".png", ".jpg")) and f.startswith(prefix))[offset:offset + n]
        return [fit(f"{src}/{f}", w, h) for f in files]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-frames:v", str(n), "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    return [Image.fromarray(x) for x in a]


def sigmas_of(spec, shift):
    kind, _, n = spec.partition(":")
    if kind.startswith("dmd"):                                    # the few-step student's own steps, warped by the shift
        raw = {"dmd3": [1.0, 0.757, 0.522], "dmd4": [1.0, 0.75, 0.5, 0.25]}[kind]
    else:
        raw = list(np.linspace(1.0, 0.0, int(n) + 1)[:-1])
    return kind, [shift * s / (1 + (shift - 1) * s) for s in raw]


def run(job, pipe, say=print):
    w, h, n = job["w"], job["h"], job["frames"]; t0 = time.time()
    log = lambda s: say(f"{s}   [peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20:.1f} GB]")
    grey, black, white = Image.new("RGB", (w, h), (128, 128, 128)), Image.new("L", (w, h), 0), Image.new("L", (w, h), 255)
    video = frames_of(job["control"], w, h, n, job.get("control_prefix", ""), job.get("offset", 0)) if job.get("control") else [grey] * n
    assert len(video) == n, (len(video), n)
    mask = [white] * n
    for key, i in (("first", 0), ("last", n - 1)):
        if job.get(key):
            video[i], mask[i] = fit(job[key], w, h), black
    for i, p in (job.get("keys") or {}).items():                 # extra key drawings at chosen frames
        video[int(i)], mask[int(i)] = fit(p, w, h), black
    refs = [Image.open(p).convert("RGB") for p in job.get("ref", [])] or None
    emb = torch.load(f"{HOME}/emb/{job['prompt']}.pt")[None]
    cfg = job.get("cfg", 1.0); neg = torch.load(f"{HOME}/emb/{job.get('neg', 'neg')}.pt")[None] if cfg > 1 else None
    g = torch.Generator().manual_seed(job.get("seed", 0))
    video, mask, refs = pipe.preprocess_conditions(video, mask, refs, 1, h, w, n, torch.float32, "cpu")
    nref = len(refs[0]); c = pipe.vae.config
    mean, std = torch.tensor(c.latents_mean).view(1, -1, 1, 1, 1), torch.tensor(c.latents_std).view(1, -1, 1, 1, 1)

    def enc(v):                                                   # the latent of an all-grey clip depends only on its size: kept
        blank = f"{HOME}/int8/blank_{v.shape[2]}x{v.shape[3]}x{v.shape[4]}.pt"
        if v.abs().max() == 0 and os.path.exists(blank):
            return torch.load(blank)
        z = (pipe.vae.encode(v.to(BF).contiguous(memory_format=torch.channels_last_3d)).latent_dist.mode().float() - mean) / std
        if v.abs().max() == 0:
            torch.save(z, blank)
        return z
    m = (mask > 0.5).float()
    lat = torch.cat([enc(video * (1 - m)), enc(video * m)], 1)    # what is given, what is to be repainted
    for r in refs[0]:
        z = enc(r[None, :, None]); lat = torch.cat([torch.cat([z, torch.zeros_like(z)], 1), lat], 2)
    cond = torch.cat([lat, pipe.prepare_masks(mask, refs, g)], 1).to(BF)
    log(f"  conditions encoded {time.time() - t0:.0f} s  {tuple(cond.shape)}"); del video, mask, lat
    x = pipe.prepare_latents(1, 16, h, w, n + nref * 4, torch.float32, "cpu", g, None)
    kind, sig = sigmas_of(job.get("steps", "dmd3"), job.get("shift", 8.0))
    scale = torch.full((15,), float(job.get("control_scale", 1.0)), dtype=BF)
    start = 0
    if job.get("init"):                                           # second pass: an earlier, smaller result, enlarged, noised again, last step(s) only
        z = torch.load(job["init"]).float(); start = len(sig) - int(job.get("init_steps", 1))
        if job.get("init_slice"):                                 # part of a longer clip: latent frames a to b of it
            z = z[:, :, job["init_slice"][0]:job["init_slice"][1]]
        assert z.shape[2] == x.shape[2] - nref, (z.shape, x.shape)
        z = F.interpolate(z[0].transpose(0, 1), size=x.shape[-2:], mode="bicubic", align_corners=False).transpose(0, 1)[None]
        noise = x; x = sig[start] * noise
        x[:, :, nref:] = (1 - sig[start]) * z + sig[start] * noise[:, :, nref:]
    for i, s in enumerate(sig):
        if i < start:
            continue
        t1 = time.time(); t = torch.tensor([s * 1000.0])
        call = lambda e: pipe.transformer(hidden_states=x.to(BF), timestep=t, encoder_hidden_states=e.to(BF), control_hidden_states=cond,
                                          control_hidden_states_scale=scale, return_dict=False)[0].float()
        v = call(emb)
        if neg is not None:
            u = call(neg); v = u + cfg * (v - u)
        nxt = sig[i + 1] if i + 1 < len(sig) else 0.0
        if kind.startswith("dmd"):                                # predict the clean clip, then add fresh noise for the next step
            x0 = x - s * v
            x = x0 if nxt == 0 else (1 - nxt) * x0 + nxt * torch.randn(x.shape, generator=g)
        else:
            x = x + (nxt - s) * v
        log(f"  step {i + 1}/{len(sig)} sigma {s:.3f}  {time.time() - t1:.0f} s")
    x = x[:, :, nref:]
    torch.save(x, job["out"] + ".latent.pt")
    if job.get("last_job"):                                       # decoding needs up to 4 GB more at 480x832: let the network go first
        pipe.transformer = None; gc.collect()
    t1 = time.time()
    out = pipe.vae.decode((x * std + mean).to(BF).contiguous(memory_format=torch.channels_last_3d), return_dict=False)[0][0].float()   # [3, frames, h, w]
    out = ((out.clamp(-1, 1) + 1) * 127.5).round().byte().permute(1, 2, 3, 0).contiguous().numpy()
    log(f"  decoded {time.time() - t1:.0f} s")
    save(out, job["out"], job.get("fps", 16)); log(f"{job['out']} {time.time() - t0:.0f} s")
    return out


def save(a, path, fps=16):
    n, h, w, _ = a.shape
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                    "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", path], input=a.tobytes(), check=True)
    pick = np.linspace(0, n - 1, min(n, 12)).round().astype(int)        # contact sheet: up to 12 frames in a row
    sheet = np.concatenate([a[i] for i in pick], 1)
    Image.fromarray(sheet).save(path.rsplit(".", 1)[0] + "_sheet.jpg", quality=90)
    np.save(path.rsplit(".", 1)[0] + ".npy", a)


def pipeline():
    from diffusers import WanVACEPipeline, AutoencoderKLWan, UniPCMultistepScheduler
    t0 = time.time(); net = network(); print(f"model {time.time() - t0:.0f} s", flush=True)
    vae = AutoencoderKLWan.from_pretrained(f"{HOME}/vae", torch_dtype=BF)     # measured: 0.11/255 from float32, 3.5 to 5 times faster
    for m in vae.modules():
        if isinstance(m, nn.Conv3d):
            m.weight.data = m.weight.data.to(memory_format=torch.channels_last_3d)
    return WanVACEPipeline(tokenizer=None, text_encoder=None, vae=vae, transformer=net, scheduler=UniPCMultistepScheduler(prediction_type="flow_prediction", use_flow_sigmas=True, flow_shift=3.0))


if __name__ == "__main__":
    import fcntl
    lock = open("/tmp/klein.lock", "w"); fcntl.flock(lock, fcntl.LOCK_EX)          # one heavy job at a time on this machine
    jobs = json.load(open(sys.argv[1])); jobs = jobs if isinstance(jobs, list) else [jobs]
    pipe = pipeline()
    for j in jobs:
        j["last_job"] = j is jobs[-1]
        run(j, pipe, lambda s: print(s, flush=True))

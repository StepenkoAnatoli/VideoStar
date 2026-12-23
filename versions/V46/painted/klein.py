"""FLUX.2 klein 4B on a processor without a graphics card. Weights are kept as 8-bit integers (half the
memory) and multiplied as bfloat16, which AMX processors do in hardware. The text encoder and the
picture model are never in memory together.

    python klein.py jobs.json      [{"out", "prompt", "w", "h", "seed", "steps", "refs": [png, ...]}]
"""
import gc, glob, hashlib, json, os, sys, time
import torch, torch.nn as nn, torch.nn.functional as F
from accelerate import init_empty_weights
from safetensors import safe_open
from safetensors.torch import save_file, load_file

HOME = os.environ.get("KLEIN", "/home/claude/x/models/klein")
INT8 = os.environ.get("KLEIN_INT8", "/home/claude/x/models/klein-int8")
BF = torch.bfloat16
torch.set_num_threads(int(os.environ.get("THREADS", "2"))); torch.set_grad_enabled(False)


class Int8Linear(nn.Module):
    def __init__(self, weight, scale, bias):
        super().__init__()
        self.weight, self.scale, self.bias = weight, scale, bias
        self.out_features, self.in_features = weight.shape

    def forward(self, x):
        y = F.linear(x.to(BF), self.weight.to(BF)) * self.scale.to(BF)
        return (y if self.bias is None else y + self.bias.to(BF)).to(x.dtype)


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
        save_file(out, path); del out; gc.collect()
    sd = load_file(path)
    for n in lin:
        if n + ".scale" in sd:
            parent, leaf = n.rsplit(".", 1) if "." in n else ("", n)
            setattr(model.get_submodule(parent), leaf, Int8Linear(sd.pop(n + ".weight"), sd.pop(n + ".scale"), sd.pop(n + ".bias", None)))
    for k, t in sd.items():
        parent, leaf = k.rsplit(".", 1)
        mod = model.get_submodule(parent)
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
    from diffusers import Flux2KleinPipeline, Flux2Transformer2DModel, AutoencoderKLFlux2, FlowMatchEulerDiscreteScheduler
    from PIL import Image
    t0 = time.time(); emb = encode([j["prompt"] for j in jobs]); print(f"prompts {time.time() - t0:.0f} s", flush=True)
    with init_empty_weights():
        net = Flux2Transformer2DModel.from_config(Flux2Transformer2DModel.load_config(f"{HOME}/transformer"))
    t0 = time.time(); fill(net, "transformer"); print(f"model {time.time() - t0:.0f} s", flush=True)
    vae = AutoencoderKLFlux2.from_pretrained(f"{HOME}/vae", torch_dtype=BF)
    vae.decoder.to(memory_format=torch.channels_last)
    pipe = Flux2KleinPipeline(scheduler=FlowMatchEulerDiscreteScheduler.from_pretrained(f"{HOME}/scheduler"), vae=vae, text_encoder=None, tokenizer=None, transformer=net, is_distilled=True)
    pipe.set_progress_bar_config(disable=True)
    for j in jobs:
        t0 = time.time(); last = [t0]
        def tick(p, i, t, kw):
            print(f"  step {i + 1} {time.time() - last[0]:.0f} s", flush=True); last[0] = time.time(); return kw
        refs = [Image.open(r).convert("RGB") for r in j.get("refs", [])] or None
        img = pipe(image=refs, prompt_embeds=emb[j["prompt"]], width=j["w"], height=j["h"], num_inference_steps=j.get("steps", 4), guidance_scale=1.0,
                   generator=torch.Generator().manual_seed(j.get("seed", 0)), callback_on_step_end=tick, output_type="pil").images[0]
        img.save(j["out"]); print(f"{j['out']} {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    import fcntl
    lock = open("/tmp/klein.lock", "w"); fcntl.flock(lock, fcntl.LOCK_EX)          # one at a time: two would not fit in memory
    main(json.load(open(sys.argv[1])))

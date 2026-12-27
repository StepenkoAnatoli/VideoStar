"""umT5-XXL text encoder for Wan, read one block at a time from the 8-bit float file, so it needs about 1 GB of
memory instead of 7. Prompts are encoded once and kept as small files. If the weight file is not on disk it is
read straight from Hugging Face, one block at a time, and nothing is stored (6.7 GB passes through, about 2 minutes).

    python t5.py prompts.json outdir
"""
import json, math, os, struct, subprocess, sys, time
import torch, torch.nn.functional as F
from safetensors import safe_open
from tokenizers import Tokenizer

W = os.environ.get("UMT5", "/home/claude/x/motion/w/umt5/umt5-xxl-enc-fp8_e4m3fn.safetensors")
TOK = os.environ.get("UMT5_TOK", "/home/claude/x/motion/w/tok/tokenizer.json")
URL = os.environ.get("UMT5_URL", "https://huggingface.co/Kijai/WanVideo_comfy/resolve/main/umt5-xxl-enc-fp8_e4m3fn.safetensors")
torch.set_grad_enabled(False); torch.set_num_threads(2)


class Remote:
    """The few calls of safe_open that are used here, over HTTP range requests."""
    DT = {"F8_E4M3": torch.float8_e4m3fn, "BF16": torch.bfloat16, "F32": torch.float32, "F16": torch.float16}

    def __init__(self, url):
        self.url = url; n = struct.unpack("<Q", self.get(0, 8))[0]
        self.head = json.loads(self.get(8, n)); self.head.pop("__metadata__", None); self.base = 8 + n

    def get(self, start, size):
        for attempt in range(8):
            raw = subprocess.run(["curl", "-sL", "--max-time", "300", "-r", f"{start}-{start + size - 1}", self.url], capture_output=True).stdout
            if len(raw) == size:
                return raw
            time.sleep(5 * (attempt + 1))                        # the host sometimes refuses for a while
        raise IOError(f"could not read {size} bytes at {start}")

    def keys(self):
        return self.head.keys()

    def get_tensor(self, k):
        h = self.head[k]; a, b = h["data_offsets"]
        return torch.frombuffer(bytearray(self.get(self.base + a, b - a)), dtype=torch.uint8).view(self.DT[h["dtype"]]).reshape(h["shape"])

    def __enter__(self): return self
    def __exit__(self, *a): pass
HEADS, BUCKETS, MAXD = 64, 32, 128


def norm(x, w):
    return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + 1e-6) * w


def buckets(n):
    rel = torch.arange(n)[None] - torch.arange(n)[:, None]
    nb = BUCKETS // 2
    out = (rel > 0).long() * nb
    rel = rel.abs(); exact = nb // 2
    large = exact + (torch.log(rel.float().clamp_min(1) / exact) / math.log(MAXD / exact) * (nb - exact)).long()
    return out + torch.where(rel < exact, rel, large.clamp_max(nb - 1))


def encode(texts):
    tok = Tokenizer.from_file(TOK)
    xs = []
    with (safe_open(W, "pt") if os.path.exists(W) else Remote(URL)) as f:
        g = lambda k: f.get_tensor(k).float()
        if isinstance(f, Remote):                                  # the word table (2 GB) goes to disk once: only a few rows are needed
            import numpy as np
            table = os.path.dirname(W) + "/token_embedding.raw"; h = f.head["token_embedding.weight"]; a, b = h["data_offsets"]
            if not os.path.exists(table) or os.path.getsize(table) != b - a:
                os.makedirs(os.path.dirname(W), exist_ok=True)
                subprocess.run(["curl", "-sL", "--retry", "4", "-r", f"{f.base + a}-{f.base + b - 1}", "-o", table, URL], check=True)
            assert h["dtype"] == "BF16"
            emb = np.memmap(table, np.int16, "r", shape=tuple(h["shape"]))
            row = lambda ids: torch.from_numpy(np.stack([emb[i] for i in ids])).view(torch.bfloat16).float()
        else:
            emb = f.get_tensor("token_embedding.weight"); row = lambda ids: emb[torch.tensor(ids)].float()
        for t in texts:
            xs.append(row(tok.encode(" ".join(t.split())).ids[:512])[None])
        del emb, row
        nblocks = 1 + max(int(k.split(".")[1]) for k in f.keys() if k.startswith("blocks."))
        for b in range(nblocks):
            p = f"blocks.{b}."
            w = {k: g(p + k) for k in ["attn.q.weight", "attn.k.weight", "attn.v.weight", "attn.o.weight", "ffn.fc1.weight", "ffn.fc2.weight",
                                       "ffn.gate.0.weight", "norm1.weight", "norm2.weight", "pos_embedding.embedding.weight"]}
            for i, x in enumerate(xs):
                n = x.shape[1]; h = norm(x, w["norm1.weight"])
                q, k, v = (F.linear(h, w[f"attn.{c}.weight"]).view(1, n, HEADS, -1).transpose(1, 2) for c in "qkv")
                a = q @ k.transpose(-1, -2) + w["pos_embedding.embedding.weight"][buckets(n)].permute(2, 0, 1)[None]
                h = (a.softmax(-1) @ v).transpose(1, 2).reshape(1, n, -1)
                x = x + F.linear(h, w["attn.o.weight"])
                h = norm(x, w["norm2.weight"])
                h = F.linear(h, w["ffn.fc1.weight"]) * F.gelu(F.linear(h, w["ffn.gate.0.weight"]), approximate="tanh")
                xs[i] = x + F.linear(h, w["ffn.fc2.weight"])
            del w
            print(f"block {b}", flush=True)
        wn = g("norm.weight")
        return [norm(x, wn)[0] for x in xs]


if __name__ == "__main__":
    prompts = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    todo = {k: v for k, v in prompts.items() if not os.path.exists(f"{out}/{k}.pt")}
    t0 = time.time()
    for (k, _), e in zip(todo.items(), encode(list(todo.values()))):
        full = torch.zeros(512, e.shape[1]); full[: e.shape[0]] = e           # Wan pads the text with zeros to 512 tokens
        torch.save(full.to(torch.bfloat16), f"{out}/{k}.pt"); print(k, tuple(e.shape), f"mean {e.mean():.4f} std {e.std():.4f}")
    print(f"{time.time() - t0:.0f} s")

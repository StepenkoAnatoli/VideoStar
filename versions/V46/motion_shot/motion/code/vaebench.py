import sys, time, torch, numpy as np
from diffusers import AutoencoderKLWan
torch.set_grad_enabled(False); torch.set_num_threads(2)
n, h, w = 9, 160, 288
torch.manual_seed(0); x = torch.rand(1, 3, n, h, w) * 2 - 1
x = torch.nn.functional.avg_pool3d(x, (1, 8, 8)).repeat_interleave(8, 3).repeat_interleave(8, 4)      # blocky test clip
ref = None
for name, dt, cl in (("float32 channels_last", torch.float32, True), ("bfloat16", torch.bfloat16, False), ("bfloat16 channels_last", torch.bfloat16, True)):
    vae = AutoencoderKLWan.from_pretrained("/home/claude/x/motion/w/vae", torch_dtype=dt)
    if cl:
        for m in vae.modules():
            if isinstance(m, torch.nn.Conv3d): m.weight.data = m.weight.data.to(memory_format=torch.channels_last_3d)
    xi = x.to(dt); xi = xi.to(memory_format=torch.channels_last_3d) if cl else xi
    t = time.time(); z = vae.encode(xi).latent_dist.mode(); te = time.time() - t
    t = time.time(); y = vae.decode(z if ref is None else ref.to(dt)).sample.float(); td = time.time() - t
    if ref is None: ref, yref = torch.load("/tmp/vb_ref.pt")
    print(f"{name:24s} encode {te:6.1f} s  decode {td:6.1f} s   latent diff {(z.float() - ref).abs().mean() / ref.abs().mean():.4f}  picture diff {(y - yref).abs().mean() * 127.5:.3f} /255", flush=True)

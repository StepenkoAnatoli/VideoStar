"""Decode a saved latent clip (x.mp4.latent.pt from wan.py) with only the video decoder in memory.
    python decode.py x.mp4.latent.pt x.mp4
"""
import sys, time, resource, torch
sys.path.insert(0, "/home/claude/x/motion/code")
import wan
from diffusers import AutoencoderKLWan
import fcntl
lock = open("/tmp/klein.lock", "w"); fcntl.flock(lock, fcntl.LOCK_EX)
vae = AutoencoderKLWan.from_pretrained(f"{wan.HOME}/vae", torch_dtype=wan.BF)
for m in vae.modules():
    if isinstance(m, torch.nn.Conv3d):
        m.weight.data = m.weight.data.to(memory_format=torch.channels_last_3d)
c = vae.config; mean, std = torch.tensor(c.latents_mean).view(1, -1, 1, 1, 1), torch.tensor(c.latents_std).view(1, -1, 1, 1, 1)
x = torch.load(sys.argv[1]).float(); t = time.time()
out = vae.decode((x * std + mean).to(wan.BF).contiguous(memory_format=torch.channels_last_3d), return_dict=False)[0][0].float()
out = ((out.clamp(-1, 1) + 1) * 127.5).round().byte().permute(1, 2, 3, 0).contiguous().numpy()
wan.save(out, sys.argv[2]); print(f"decoded {time.time() - t:.0f} s, peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20:.1f} GB")

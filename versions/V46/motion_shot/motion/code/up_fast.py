"""Real-ESRGAN's small anime video model (realesr-animevideov3, 4x) on the processor, in bfloat16.
    python up_fast.py clip.npy out.mp4 [width height]     clip.npy: frames [n, h, w, 3] uint8 RGB
"""
import sys, time, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
torch.set_num_threads(2); torch.set_grad_enabled(False)


class Compact(nn.Module):
    def __init__(self, ch=64, convs=16, scale=4):
        super().__init__(); L = [nn.Conv2d(3, ch, 3, 1, 1), nn.PReLU(ch)]
        for _ in range(convs):
            L += [nn.Conv2d(ch, ch, 3, 1, 1), nn.PReLU(ch)]
        self.body = nn.ModuleList(L + [nn.Conv2d(ch, 3 * scale * scale, 3, 1, 1)]); self.scale = scale

    def forward(self, x):
        y = x
        for m in self.body:
            y = m(y)
        return F.pixel_shuffle(y, self.scale) + F.interpolate(x, scale_factor=self.scale, mode="nearest")


def load(path="/home/claude/x/up/realesr-animevideov3.pth"):
    sd = torch.load(path, weights_only=True, map_location="cpu"); sd = sd.get("params_ema", sd.get("params", sd))
    net = Compact(); net.load_state_dict(sd)
    return net.eval().to(torch.bfloat16).to(memory_format=torch.channels_last)


def up(net, frame):
    x = (torch.from_numpy(frame).permute(2, 0, 1)[None].to(torch.bfloat16) / 255).contiguous(memory_format=torch.channels_last)
    return net(x)[0].float().clamp(0, 1).mul(255).round().byte().permute(1, 2, 0).numpy()


if __name__ == "__main__":
    import cv2, subprocess
    a = np.load(sys.argv[1]); net = load(); t0 = time.time(); W, H = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (a.shape[2] * 4, a.shape[1] * 4)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "16", "-i", "-", "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", sys.argv[2]], stdin=subprocess.PIPE)
    for f in a:
        o = up(net, f); s = max(W / o.shape[1], H / o.shape[0]); o = cv2.resize(o, (round(o.shape[1] * s), round(o.shape[0] * s)), interpolation=cv2.INTER_AREA)
        y, x = (o.shape[0] - H) // 2, (o.shape[1] - W) // 2; p.stdin.write(o[y:y + H, x:x + W].tobytes())
    p.stdin.close(); p.wait(); print(f"{len(a)} frames {time.time() - t0:.0f} s, {(time.time() - t0) / len(a):.1f} s a frame")

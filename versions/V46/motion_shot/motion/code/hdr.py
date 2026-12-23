"""Print the header (tensor names, shapes, dtypes) of a remote safetensors file without downloading it."""
import json, struct, subprocess, sys
url = sys.argv[1]
def rng(a, b):
    return subprocess.run(["curl", "-sL", "--max-time", "60", "-r", f"{a}-{b}", url], capture_output=True).stdout
n = struct.unpack("<Q", rng(0, 7))[0]
h = json.loads(rng(8, 8 + n - 1))
meta = h.pop("__metadata__", None)
ks = sorted(h)
print(len(ks), "tensors; header", n, "bytes; meta", str(meta)[:300])
import collections
dt = collections.Counter(v["dtype"] for v in h.values()); print(dt)
tot = sum(v["data_offsets"][1] - v["data_offsets"][0] for v in h.values()); print("bytes", tot)
pat = sys.argv[2] if len(sys.argv) > 2 else ""
show = [k for k in ks if pat in k]
for k in show[: int(sys.argv[3]) if len(sys.argv) > 3 else 40]:
    print(" ", k, h[k]["dtype"], h[k]["shape"])

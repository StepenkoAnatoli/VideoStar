"""The engines, on a graphics card rented by the second in the owner's own Modal account:
Start (FLUX.2 klein 4B) paints the start pictures, Take (Wan 2.2 I2V-A14B at full strength) makes them move,
Lead (Wan 2.2 VACE Fun A14B) makes the takes in which placed bodies are led from the first picture to the last,
Finish (Real-ESRGAN x2plus and RIFE) enlarges the chosen parts and brings 16 pictures a second to 24.

`modal run film/cloud.py::fetch` once (it stores the models), then `modal deploy film/cloud.py`.
VIDEOSTAR_IMAGE, VIDEOSTAR_FINISH: ids of images built from the two Dockerfiles beside this file (none: they are built)."""
import modal, os

HERE = os.path.dirname(os.path.abspath(__file__))


def image(var, name):
    if not modal.is_local(): return modal.Image.debian_slim()
    i = os.environ.get(var); i = modal.Image.from_id(i) if i else modal.Image.from_dockerfile(os.path.join(HERE, name))
    for n in ("stage.py", "hands.py", "human.py", "human.npz", "moves.py", "close.py"): i = i.add_local_file(os.path.join(HERE, n), "/root/" + n)
    return i


IMAGE, FINISH = image("VIDEOSTAR_IMAGE", "Dockerfile"), image("VIDEOSTAR_FINISH", "Dockerfile.finish")
app = modal.App("videostar-film")
M = modal.Volume.from_name("videostar-models", create_if_missing=True); V = modal.Volume.from_name("videostar", create_if_missing=True)
MODELS = (("Wan-AI/Wan2.2-I2V-A14B-Diffusers", None, "wan22"), ("black-forest-labs/FLUX.2-klein-4B", ["*.json", "*/*", "LICENSE*"], "klein"),
          ("aidealab/AnimeGen-I2V", ["transformer/*", "transformer_2/*"], "animegen"),
          ("alibaba-pai/Wan2.2-VACE-Fun-A14B", ["high_noise_model/*", "low_noise_model/*"], "vace"), ("Wan-AI/Wan2.1-VACE-14B-diffusers", ["transformer/config.json"], "vace"),
          ("depth-anything/Depth-Anything-V2-Small-hf", ["*.json", "*.safetensors"], "depth"))
kw = dict(volumes={"/m": M, "/v": V}, restrict_modal_access=True, scaledown_window=30, max_containers=1, retries=0)


STORE, SHELF = "/v", "/m"                          # here.py puts its own folders in their place


def open_jobs(jobs):
    """The jobs whose result is not there yet: one that was asked for twice is done once."""
    V.reload(); return [j for j in jobs if not os.path.exists(f"{STORE}/{j['out']}")]


def half(out):
    p = f"{STORE}/{out}.part{os.path.splitext(out)[1]}"; os.makedirs(os.path.dirname(p), exist_ok=True); return p


def keep(path, out, n=0):
    """Gives a result its name, once every picture of it can be read. What has a name here is whole."""
    if n:
        import cv2
        c = cv2.VideoCapture(path); k = 0
        while c.read()[0]: k += 1
        if k != n: raise RuntimeError(f"{out} is not whole: {k} pictures of {n}")
    os.replace(path, f"{STORE}/{out}"); V.commit()


def fitted(name, w=832, h=480):
    """A picture of the store, or one already open, cut to the shape of a take."""
    from PIL import Image
    i = Image.open(f"{STORE}/{name}").convert("RGB") if isinstance(name, str) else name; k = max(w / i.width, h / i.height); q = i.resize((round(i.width * k), round(i.height * k)), Image.LANCZOS)
    x, y = (q.width - w) // 2, (q.height - h) // 2; return q.crop((x, y, x + w, y + h))


def clip(F, j):
    """Writes the pictures of a take and gives it its name."""
    import imageio, numpy as np
    p = half(j["out"])
    with imageio.get_writer(p, fps=16, codec="libx264", output_params=["-crf", "10"], macro_block_size=None) as wr:
        for x in F: wr.append_data((np.clip(x, 0, 1) * 255).astype(np.uint8))
    keep(p, j["out"], j["frames"])


def figures(plate, bodies, people, place, view=None):
    """The place with the jointed figures in it, over which the painter paints."""
    try: from film import stage
    except ImportError: import stage                                        # on Modal it lies beside this file
    import numpy as np; from PIL import Image
    return Image.fromarray(stage.draw(np.array(plate)[:, :, ::-1].copy(), bodies, people, place, view)[:, :, ::-1].copy())


def ground(picture):
    """How near everything is in a picture of the empty place: 1 / distance, in no known measure."""
    import numpy as np
    from transformers import pipeline
    return np.asarray(pipeline("depth-estimation", model=SHELF + "/depth", device=-1)(picture)["predicted_depth"].squeeze().float().cpu(), dtype=np.float32)


def tail(j):
    """The last pictures of the take from which this one goes on."""
    import cv2
    from PIL import Image
    c = cv2.VideoCapture(f"{STORE}/{j['before']}"); F = []
    while len(F) <= j["to"]:
        ok, x = c.read()
        if not ok: raise ValueError(f'{j["before"]} has {len(F)} pictures')
        F.append(x)
    return [fitted(Image.fromarray(x[:, :, ::-1].copy())) for x in F[j["to"] + 1 - j["keep"]:]]


def led(p, j, known):
    """The pictures of a take that is shown more than its first one (moves.py): at its ends stand the painted ones, or the last ones of the take before it, and between them the model p sees
    the depth of the moving bodies, or plain grey, where it may do what the words say. known: {plate: its ground}."""
    try: from film import moves
    except ImportError: import moves
    import torch; from PIL import Image
    n = j["frames"]; q = j.get("plate"); K = tail(j) if "before" in j else []; known_ones = set(range(len(K) or 2))
    if q and q not in known: known[q] = ground(Image.open(f"{STORE}/{q}").convert("RGB"))
    D = [Image.fromarray(d).convert("RGB") for d in moves.depths(j["guide"], n, known[q])] if q else [Image.new("RGB", (832, 480), (128, 128, 128))] * n
    D[:len(known_ones)] = K or [fitted(j["first"])] * 2                                          # two at each end: the model looks at every fourth of the masks, and not at the first
    if "last" in j: D[-1] = D[-2] = fitted(j["last"]); known_ones |= {n - 2, n - 1}
    mask = [Image.new("L", (832, 480), 0 if k in known_ones else 255) for k in range(n)]
    F = p(video=D, mask=mask, prompt=j["prompt"], negative_prompt=j["no"], width=832, height=480, num_frames=n, guidance_scale=3.5, guidance_scale_2=3.5, num_inference_steps=20, generator=torch.Generator("cuda").manual_seed(j["seed"]), output_type="np").frames[0]
    return moves.tuned(F, K, "last" in j) if K else F


def mend(p, im, j):
    """A picture whose hands were painted anew, each in a large window of its own: small in a wide picture a hand has no room for five fingers. p: the painter. Where bodies stand in the plan, he is shown the hand of the figure beside it."""
    try: from film import hands, stage
    except ImportError: import hands, stage
    import numpy as np, torch; from PIL import Image
    S = 768; im = np.array(im)[:, :, ::-1].copy(); h, w = im.shape[:2]; g = j.get("stage"); W = hands.where(**g) if g else {}; F = stage.draw(None, size=(w * 2, h * 2), **g) if g else None; pic = lambda x: Image.fromarray(x[:, :, ::-1].copy())
    for k, m in enumerate(j["mend"]):
        if isinstance(m, str) and m not in W: continue                                       # it is outside the picture
        at = W[m] if isinstance(m, str) else (*m, .15)
        new = p(prompt=j["prompt"], image=[pic(hands.window(q, *at, S)) for q in ([im, F] if g else [im])], width=S, height=S, num_inference_steps=4, guidance_scale=1.0, generator=torch.Generator("cuda").manual_seed(j["seed"] + k)).images[0]
        im = hands.mended(im, np.array(new.convert("RGB").resize((S, S)))[:, :, ::-1], *at)
    return pic(im)


TRIES = 4


def wrong(im, **staged):
    """How many hands of a painted picture belong to nobody."""
    try: from film import hands
    except ImportError: import hands
    import numpy as np
    try: hands.finder(SHELF); return len(hands.odd(np.array(im.convert("RGB"))[:, :, ::-1].copy(), **staged))
    except ValueError as e: print(f"the hands were not counted: {e}"); return 0


@app.function(image=IMAGE, volumes={"/m": M}, cpu=4, memory=8192, timeout=7200, restrict_modal_access=True)
def fetch():
    from huggingface_hub import snapshot_download
    for repo, allow, to in MODELS: snapshot_download(repo, allow_patterns=allow, local_dir="/m/" + to); M.commit()


@app.cls(image=IMAGE, gpu="L40S", cpu=4, memory=32768, timeout=900, **kw)
class Start:
    @modal.enter()
    def up(s):
        import torch
        from diffusers import Flux2KleinPipeline
        s.p = Flux2KleinPipeline.from_pretrained("/m/klein", torch_dtype=torch.bfloat16).to("cuda")

    @modal.method()
    def go(s, jobs):
        todo = open_jobs(jobs)
        if todo: import torch; from PIL import Image
        for j in todo:
            refs = [Image.open(f"{STORE}/{r}").convert("RGB") for r in j["refs"]]
            if "mend" in j: i = mend(s.p, refs[0], j); p = half(j["out"]); i.save(p); keep(p, j["out"]); continue
            if "stage" in j: refs[0] = figures(refs[0], **j["stage"])
            best = None
            for k in range(TRIES if "stage" in j else 1):                  # a third hand is a matter of luck: another throw, but not for ever
                i = s.p(prompt=j["prompt"], image=refs or None, width=1280, height=720, num_inference_steps=4, guidance_scale=1.0, generator=torch.Generator("cuda").manual_seed(j["seed"] + 1000 * k)).images[0]
                n = wrong(i, **j["stage"]) if "stage" in j else 0
                if best is None or n < best[0]: best = n, i
                if not n: break
                print(f'{j["out"]}: {n} wrong hands at try {k + 1}', flush=True)
            i = best[1]
            p = half(j["out"]); i.save(p); keep(p, j["out"])
        return [j["out"] for j in jobs]


@app.cls(image=IMAGE, gpu="H100", cpu=4, memory=81920, timeout=1500, **kw)
class Take:
    model: str = modal.parameter(default="real")

    @modal.enter()
    def up(s):
        import torch
        from diffusers import WanImageToVideoPipeline, AutoencoderKLWan, UniPCMultistepScheduler, WanTransformer3DModel
        own = {n: WanTransformer3DModel.from_pretrained("/m/animegen", subfolder=n, torch_dtype=torch.bfloat16) for n in ("transformer", "transformer_2")} if s.model == "anime" else {}
        v = AutoencoderKLWan.from_pretrained("/m/wan22", subfolder="vae", torch_dtype=torch.float32)
        s.p = WanImageToVideoPipeline.from_pretrained("/m/wan22", vae=v, torch_dtype=torch.bfloat16, **own)
        s.p.scheduler = UniPCMultistepScheduler.from_config(s.p.scheduler.config, flow_shift=5.0); v.enable_tiling()
        s.p.enable_model_cpu_offload()                       # the reader of the words and both painters do not fit on the card together

    @modal.method()
    def go(s, jobs):
        """24 steps with guidance on both halves: the quick four-step way loses the movement."""
        todo = open_jobs(jobs); w, h = 832, 480
        if todo: import torch
        for j in todo:
            f = s.p(image=fitted(j["first"]), **({"last_image": fitted(j["last"])} if "last" in j else {}), prompt=j["prompt"], negative_prompt=j["no"], width=w, height=h, num_frames=j["frames"], guidance_scale=3.5, guidance_scale_2=3.5, num_inference_steps=24, generator=torch.Generator("cuda").manual_seed(j["seed"]), output_type="np").frames[0]
            clip(f, j); torch.cuda.empty_cache()                                 # each take is kept as soon as it is there
        return [j["out"] for j in jobs]


@app.cls(image=IMAGE, gpu="H100", cpu=4, memory=81920, timeout=1500, **kw)
class Lead:
    """A class of its own, not another model of Take: an app that was deployed before it existed then refuses such a take, and does not make another one under its name."""
    @modal.enter()
    def up(s):
        import torch
        from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanVACEPipeline, WanVACETransformer3DModel
        from transformers import AutoTokenizer, UMT5EncoderModel
        half = lambda n: WanVACETransformer3DModel.from_single_file(f"{SHELF}/vace/{n}_noise_model/diffusion_pytorch_model.safetensors", config=SHELF + "/vace", subfolder="transformer", torch_dtype=torch.bfloat16)
        w = SHELF + "/wan22"; v = AutoencoderKLWan.from_pretrained(w, subfolder="vae", torch_dtype=torch.float32); v.enable_tiling()
        s.p = WanVACEPipeline(tokenizer=AutoTokenizer.from_pretrained(w + "/tokenizer"), text_encoder=UMT5EncoderModel.from_pretrained(w + "/text_encoder", torch_dtype=torch.bfloat16), vae=v,
                              scheduler=UniPCMultistepScheduler.from_pretrained(w, subfolder="scheduler", flow_shift=5.0), transformer=half("high"), transformer_2=half("low"), boundary_ratio=.875)
        s.p.enable_model_cpu_offload(); s.known = {}

    @modal.method()
    def go(s, jobs):
        todo = open_jobs(jobs)
        if todo: import torch
        for j in todo: clip(led(s.p, j, s.known), j); torch.cuda.empty_cache()
        return [j["out"] for j in jobs]


@app.cls(image=IMAGE, cpu=4, memory=8192, timeout=900, **kw)
class Hands:
    """Lays the hands of the figures into painted pictures of a drawn film (close.py). It needs no card."""
    @modal.method()
    def go(s, jobs):
        import cv2
        try: from film import close
        except ImportError: import close
        for j in open_jobs(jobs): p = half(j["out"]); cv2.imwrite(p, close.still(cv2.imread(f"{STORE}/{j['refs'][0]}"), **j["stage"])); keep(p, j["out"])
        return [j["out"] for j in jobs]


class Enlarge:
    @modal.enter()
    def up(s):
        import torch, ccvfi, ccrestoration as R
        os.makedirs(SHELF + "/finish", exist_ok=True); d = torch.device("cuda"); k = dict(device=d, fp16=True, model_dir=SHELF + "/finish")
        s.big = R.AutoModel.from_pretrained(R.ConfigType.RealESRGAN_RealESRGAN_x2plus_2x, tile=None, **k); s.R, s.k = R, k; s.mid = ccvfi.AutoModel.from_pretrained(ccvfi.ConfigType.RIFE_IFNet_v426_heavy, **k); M.commit()

    def draw(s, x):
        """One drawing of an anime film, enlarged by a model that keeps lines sharp and colours flat."""
        import cv2
        if not hasattr(s, "lines"): s.lines = s.R.AutoModel.from_pretrained(s.R.ConfigType.RealESRGAN_RealESRGAN_x4plus_anime_6B_4x, tile=None, **s.k); M.commit()
        return cv2.resize(s.lines.inference_image(x), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)

    def between(s, a, b, u):
        import torch, numpy as np
        t = lambda x: torch.from_numpy(x[:, :, ::-1].copy()).permute(2, 0, 1).cuda().half() / 255
        I = torch.stack([t(a), t(b)]); h, w = I.shape[-2:]; I = torch.nn.functional.pad(I, (0, -w % 64, 0, -h % 64))[None]
        with torch.inference_mode(): z = s.mid.inference(I, u, 1.0)[0, :, :h, :w]
        return np.ascontiguousarray((z.float().permute(1, 2, 0).clamp(0, 1) * 255).round().byte().cpu().numpy()[:, :, ::-1])

    @modal.method()
    def go(s, jobs):
        import cv2, subprocess
        for j in open_jobs(jobs):
            c = cv2.VideoCapture(f"{STORE}/{j['clip']}"); F = []
            while True:
                ok, x = c.read()
                if not ok: break
                F.append(x)
            B = []; to = half(j["out"])
            if len(F) <= j["b"]: raise ValueError(f'{j["clip"]} has {len(F)} pictures')
            G = {i: s.draw(F[i]) for i in sorted(set(j["picks"]))} if "picks" in j else {}
            if G and "guide" in j:
                try: from film import close
                except ImportError: import close
                G = close.redrawn(G, j["guide"], j["of"])                 # after enlarging: the lines of the new hands are as fine as those around them
            for x in [] if G else F[j["a"]:j["b"] + 1]:                   # a third of the plain enlargement stays in: the skin keeps its grain
                y = s.big.inference_image(x); B.append(cv2.addWeighted(y, .62, cv2.resize(x, (y.shape[1], y.shape[0]), interpolation=cv2.INTER_LANCZOS4), .38, 0))
            p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "13", "-preset", "medium", "-pix_fmt", "yuv420p", to], stdin=subprocess.PIPE)
            for n in range(j["frames"]):
                if G: y = G[j["picks"][n]]
                else: q = n * j["fps"] / 24; i = min(int(q + 1e-9), len(B) - 1); u = q - i; y = s.between(B[i], B[i + 1], u) if u > 1e-3 and i + 1 < len(B) else B[i]
                h, w = y.shape[:2]; g = min(h, round(w * 9 / 16)); o = (h - g) // 2; p.stdin.write(cv2.resize(y[o:o + g], (1920, 1080), interpolation=cv2.INTER_LANCZOS4).tobytes())
            p.stdin.close()
            if p.wait(): raise RuntimeError("ffmpeg failed on " + j["out"])
            keep(to, j["out"], j["frames"])
        return [j["out"] for j in jobs]


@app.cls(image=FINISH, gpu="L40S", cpu=4, memory=16384, timeout=1800, **kw)
class Finish(Enlarge):
    """Parts as they are."""


@app.cls(image=FINISH, gpu="L40S", cpu=4, memory=16384, timeout=1800, **kw)
class FinishHands(Enlarge):
    """Parts into which the hands of the figures are laid. It does what Finish does: but an app that was deployed before these hands existed does not know this name and refuses, where its Finish would leave them out and be paid."""

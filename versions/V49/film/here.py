"""The three engines on this machine's own NVIDIA card: a PC, or the free notebook that kaggle.py sends the work to.

They do the work of cloud.py, whose code is used as it is, without Modal. Only the loading differs, so that everything fits
on cards of 16 GB: the painter's parts take turns on the card, and the two video models come compressed to four bits, one
on each card where there are two. A film made this way is a little less fine, and takes many times longer."""
import gc, importlib.util, os, shutil, sys, types

SHELF = os.path.join(os.path.expanduser("~"), "videostar-models")                     # or VIDEOSTAR_MODELS
WAN = ("Wan-AI/Wan2.2-I2V-A14B-Diffusers", ["model_index.json", "scheduler/*", "tokenizer/*", "text_encoder/*", "vae/*", "*/config.json"], "wan22")
FILES = {"start": [("black-forest-labs/FLUX.2-klein-4B", ["*.json", "*/*"], "klein")],
         "real": [WAN, ("QuantStack/Wan2.2-I2V-A14B-GGUF", ["HighNoise/*HighNoise-Q4_K_M.gguf", "LowNoise/*LowNoise-Q4_K_M.gguf"], "wan22-q4")],
         "anime": [WAN, ("NullpoLab/AnimeGen-I2V-GGUF", ["I2V_high_noise_Q4_K_M.gguf", "I2V_low_noise_Q4_K_M.gguf"], "animegen-q4")], "finish": []}
PACKED = {"real": ("wan22-q4/HighNoise/Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf", "wan22-q4/LowNoise/Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf"),
          "anime": ("animegen-q4/I2V_high_noise_Q4_K_M.gguf", "animegen-q4/I2V_low_noise_Q4_K_M.gguf")}


def without_modal(store, shelf):
    """cloud.py, with a Modal that does nothing."""
    same = lambda *a, **k: lambda c: c; m = types.ModuleType("modal"); m.is_local = lambda: False; m.enter = m.method = same; m.parameter = lambda default: default
    m.Image = types.SimpleNamespace(debian_slim=lambda: None); m.App = lambda n: types.SimpleNamespace(function=same, cls=same)
    m.Volume = types.SimpleNamespace(from_name=lambda *a, **k: types.SimpleNamespace(reload=lambda: None, commit=lambda: None))
    spec = importlib.util.spec_from_file_location("film_engines", os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloud.py")); c = importlib.util.module_from_spec(spec); old = sys.modules.get("modal")
    sys.modules["modal"] = m
    try: spec.loader.exec_module(c)
    finally:
        if old is None: del sys.modules["modal"]
        else: sys.modules["modal"] = old
    c.STORE, c.SHELF = store, shelf; return c


def cards():
    """How many cards there are; a sentence if there is none that will do."""
    try: import torch
    except ImportError: raise ValueError("this needs torch and the model libraries (README, \"Without Modal\")") from None
    if not torch.cuda.is_available(): raise ValueError("there is no NVIDIA card here (`nvidia-smi` names it where there is one). Without a card: --on kaggle, which is free")
    big = [torch.cuda.get_device_properties(k).total_memory / 1e9 for k in range(torch.cuda.device_count())]
    if big[0] < 14: raise ValueError(f"the card here has {big[0]:.0f} GB, and 16 are needed. Without such a card: --on kaggle, which is free")
    return sum(b >= 14 for b in big)


def words(shelf):
    """The reader of the words. It stays off the card, where the painters need the room."""
    import torch
    from diffusers import WanImageToVideoPipeline, UniPCMultistepScheduler
    from transformers import AutoTokenizer, UMT5EncoderModel
    p = WanImageToVideoPipeline(tokenizer=AutoTokenizer.from_pretrained(shelf + "/wan22/tokenizer"), text_encoder=UMT5EncoderModel.from_pretrained(shelf + "/wan22/text_encoder", torch_dtype=torch.bfloat16), vae=None, transformer=None, scheduler=UniPCMultistepScheduler())
    known = {}

    def read(text):
        if text not in known:
            with torch.no_grad(): known[text] = p.encode_prompt(text, do_classifier_free_guidance=False, max_sequence_length=512, device="cpu")[0]                 # 512 as in cloud.py; left alone it cuts at 226
        return known[text]
    return read


def packed(path, config, part):
    import torch
    from diffusers import GGUFQuantizationConfig, WanTransformer3DModel
    return WanTransformer3DModel.from_single_file(path, config=config, subfolder=part, quantization_config=GGUFQuantizationConfig(compute_dtype=torch.float16), torch_dtype=torch.float16)


def mover(shelf, kind, n, first="cuda:0", second="cuda:1"):
    """The pipeline that moves a picture, called as cloud.Take calls its own. n: cards."""
    import torch
    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanImageToVideoPipeline

    class Mover(WanImageToVideoPipeline):
        _execution_device = property(lambda s: torch.device(first))                     # its parts lie on two cards; the work begins and ends on this one
    a, b = (packed(f"{shelf}/{p}", shelf + "/wan22", part).to(to) for p, part, to in zip(PACKED[kind], ("transformer", "transformer_2"), (first, second) if n > 1 else ("cpu", "cpu")))      # one after the other: a notebook has little memory of its own
    v = AutoencoderKLWan.from_pretrained(shelf + "/wan22", subfolder="vae", torch_dtype=torch.float32); v.enable_tiling()
    p = Mover.from_pretrained(shelf + "/wan22", tokenizer=None, text_encoder=None, vae=v, transformer=a, transformer_2=b); p.scheduler = UniPCMultistepScheduler.from_config(p.scheduler.config, flow_shift=5.0)
    if n > 1:
        from accelerate.hooks import AlignDevicesHook, add_hook_to_module
        v.to(first); add_hook_to_module(b, AlignDevicesHook(execution_device=second, io_same_device=True))
    else: p.enable_model_cpu_offload()
    read = words(shelf); return lambda prompt, negative_prompt, **k: p(prompt_embeds=read(prompt).to(first), negative_prompt_embeds=read(negative_prompt).to(first), **k)


def painter(shelf, card="cuda", n=1):
    """The pipeline that paints a picture, called as cloud.Start calls its own. An older card such as the T4 knows no bfloat16 where
    pictures look at each other, and what it does instead needs more room than it has: there the painter works in float16. n: cards; with two of them the
    reader of the words has one for itself, and nothing has to be carried to and fro (a picture of the first run took 85 seconds, then 67)."""
    import torch
    from diffusers import Flux2KleinPipeline
    new = card == "cuda" and torch.cuda.is_bf16_supported(including_emulation=False); two = card == "cuda" and n > 1 and not new

    class Painter(Flux2KleinPipeline):
        if two: _execution_device = property(lambda s: torch.device("cuda:0"))      # its parts lie on two cards; the work is done on this one
    p = Painter.from_pretrained(shelf + "/klein", torch_dtype=torch.bfloat16)
    if card == "cuda" and not two: p.enable_model_cpu_offload()
    if new: return p
    p.transformer.to(torch.float16); p.vae.to(torch.float32)
    if two: p.text_encoder.to("cuda:1"); p.transformer.to("cuda:0"); p.vae.to("cuda:0")
    reader, card = ("cuda:1", "cuda:0") if two else (card, card)
    develop = p.vae.decode; p.vae.decode = lambda z, *a, **k: develop(z.to(torch.float32), *a, **k)

    def paint(prompt, **k):
        with torch.no_grad(): e = p.encode_prompt(prompt=prompt, device=reader)[0].to(card, torch.float16)
        r = p(prompt_embeds=e, **k); low, high = r.images[0].convert("L").getextrema()
        if high - low < 8: raise RuntimeError("the painter gave an empty picture on this card")                          # float16 overran; it must not pass for a result
        return r
    return paint


class Here:
    """Stands where make.Modal stands. store: a folder that keeps every result under its mark."""
    free = True

    def __init__(s, store, shelf=None):
        s.n = cards(); s.store = store; s.shelf = shelf or os.environ.get("VIDEOSTAR_MODELS") or SHELF; s.c = without_modal(store, s.shelf); s.at = s.on = None

    def path(s, far): return os.path.join(s.store, *far.split("/"))
    def has(s, far): return os.path.exists(s.path(far))
    def get(s, far, to): shutil.copyfile(s.path(far), to)

    def put(s, files):
        for far, x in files.items():
            os.makedirs(os.path.dirname(s.path(far)), exist_ok=True)
            with open(s.path(far), "wb") as f: f.write(x)

    def do(s, part, job):
        k = part, job.get("model", "real") if part == "takes" else part
        if s.at != k: s.on = s.at = None; gc.collect(); s.fetch(k[1]); s.on = s.engine(part, k[1]); s.at = k                    # one at a time: a card holds no more
        s.on.go([job])

    def fetch(s, kind):
        from huggingface_hub import snapshot_download
        for repo, only, to in FILES[kind]: snapshot_download(repo, allow_patterns=only, local_dir=os.path.join(s.shelf, to))

    def engine(s, part, kind):
        import torch
        torch.cuda.empty_cache()
        if part == "takes": e = s.c.Take(); e.p = mover(s.shelf, kind, s.n); return e
        if part == "finish": e = s.c.Finish(); e.up(); return e
        e = s.c.Start(); e.p = painter(s.shelf, n=s.n); return e

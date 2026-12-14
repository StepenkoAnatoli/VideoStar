"""All backends accept the same natural-language prompt. No provider called on import."""

from pathlib import Path
from urllib.request import urlopen
import shutil


def job(provider, prompt, seed=0):
    common = dict(provider=provider, prompt=prompt)
    if provider == "grok":
        return dict(
            **common,
            model="grok-imagine-video-1.5",
            duration=5,
            resolution="1080p",
            aspect_ratio="9:16"
        )
    if provider == "wan":
        return dict(
            **common,
            model="Wan-AI/Wan2.1-T2V-1.3B-Diffusers",
            seed=seed,
            width=480,
            height=832,
            num_frames=81,
            fps=16
        )
    if provider == "ltx":
        return dict(
            **common,
            model="Lightricks/LTX-Video",
            seed=seed,
            width=512,
            height=896,
            num_frames=121,
            fps=24
        )
    raise ValueError("Select grok, wan or ltx")


class Generator:
    def __init__(self, provider, allow_paid=False):
        self.provider = provider
        self.allow_paid = allow_paid
        self.pipe = None

    def render(self, prompt, target, seed=0):
        cfg = job(self.provider, prompt, seed)
        cfg.pop("provider")
        target = Path(target)
        if target.exists():
            raise FileExistsError(target)
        if self.provider == "grok":
            if not self.allow_paid:
                raise PermissionError("Requires explicit paid generation opt-in")
            import xai_sdk

            result = xai_sdk.Client().video.generate(**cfg)
            with urlopen(result.url, timeout=120) as stream, target.open("xb") as out:
                shutil.copyfileobj(stream, out)
        else:
            import torch, diffusers
            from diffusers.utils import export_to_video

            if not torch.cuda.is_available():
                raise RuntimeError("Use a CUDA worker for this adapter")
            model = cfg.pop("model")
            if self.pipe is None:
                pipeline = (
                    diffusers.WanPipeline
                    if self.provider == "wan"
                    else diffusers.LTXPipeline
                )
                self.pipe = pipeline.from_pretrained(model, torch_dtype=torch.bfloat16)
                self.pipe.enable_model_cpu_offload()
            fps = cfg.pop("fps")
            if self.provider == "ltx":
                cfg["frame_rate"] = fps
            cfg["generator"] = torch.Generator(device="cpu").manual_seed(
                cfg.pop("seed")
            )
            frames = self.pipe(**cfg).frames[0]
            export_to_video(frames, str(target), fps=fps)
        return target

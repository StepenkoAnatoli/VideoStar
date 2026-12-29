FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir torch==2.9.1 torchvision "diffusers>=0.38" "transformers>=4.57,<6" accelerate safetensors peft ftfy sentencepiece imageio imageio-ffmpeg opencv-python-headless pillow
RUN python -c "import torch,diffusers,transformers;from diffusers import Flux2KleinPipeline,WanImageToVideoPipeline;print(torch.__version__,diffusers.__version__,transformers.__version__)"

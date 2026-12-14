set -eu
mkdir -p models/asr
base=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.int8.onnx voices-v1.0.bin; do
    curl -fL --retry 3 "$base/$f" -o "models/$f"
done
curl -fL --retry 3 https://huggingface.co/hexgrad/Kokoro-82M/resolve/main/config.json -o models/config.json
for f in config.json model.bin tokenizer.json vocabulary.txt; do
    curl -fL --retry 3 "https://huggingface.co/Systran/faster-whisper-tiny.en/resolve/main/$f" -o "models/asr/$f"
done
sha256sum -c models.sha256

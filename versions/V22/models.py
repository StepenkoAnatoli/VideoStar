"""Download only the pinned public inference assets, verify before use."""
from pathlib import Path
from hashlib import sha256
import os,subprocess
repo='https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
asr='https://huggingface.co/Systran/faster-whisper-tiny.en/resolve/main/'
files={
 'kokoro-v1.0.int8.onnx':(repo+'kokoro-v1.0.int8.onnx','6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb'),
 'voices-v1.0.bin':(repo+'voices-v1.0.bin','bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d'),
 'config.json':('https://huggingface.co/hexgrad/Kokoro-82M/resolve/main/config.json','5abb01e2403b072bf03d04fde160443e209d7a0dad49a423be15196b9b43c17f'),
 'asr/config.json':(asr+'config.json','14b1b421a90349bc551b881461426b561a874049cb9e4c4864f2ca384f6a7cc5'),
 'asr/model.bin':(asr+'model.bin','1a5afae06a4db91c975c9a9d78be5cc110ee4ea022ad57d55492e4550e936b2a'),
 'asr/tokenizer.json':(asr+'tokenizer.json','929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df'),
 'asr/vocabulary.txt':(asr+'vocabulary.txt','ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf')}
if __name__=='__main__':
    for file,(url,digest) in files.items():
        p=Path(os.environ.get('VOICE_DIR','models'))/file
        p.parent.mkdir(exist_ok=True,parents=True)
        tmp=p if p.exists() else p.with_suffix(p.suffix+'.part')
        if tmp!=p:subprocess.run(['curl','-fsSL','--retry','2',url,'-o',tmp],check=True)
        if sha256(tmp.read_bytes()).hexdigest()!=digest:raise ValueError(file+' checksum changed')
        if tmp!=p:tmp.replace(p)

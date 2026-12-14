"""Offline ASR is a review cue. No vocabulary prompt or script supplied."""
import numpy as np,subprocess
from pathlib import Path
from faster_whisper import WhisperModel
import os,sys,json
model=WhisperModel(str(Path(os.environ.get('VOICE_DIR','models'))/'asr'),device='cpu',compute_type='int8',cpu_threads=3)
for p in sys.argv[1:]:
    audio=np.frombuffer(subprocess.check_output(['ffmpeg','-loglevel','error','-i',p,'-ar','16000','-ac','1','-f','f32le','-']),np.float32).copy()
    segments,_=model.transcribe(audio,language='en',beam_size=4,vad_filter=False,condition_on_previous_text=False)
    words=' '.join(seg.text.strip() for seg in segments)
    print(p,words,flush=True)
    Path((Path(p).parent.name if Path(p).stem=='mix' else Path(p).stem)+'-recognition.json').write_text(json.dumps({'model':'faster-whisper-tiny.en','heard':words},indent=2))

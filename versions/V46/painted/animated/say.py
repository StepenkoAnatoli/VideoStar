"""Emotional voices: Chatterbox (MIT), run here. The speaker is copied from our own synthetic voices, never from a real person."""
import sys,time,fcntl,types,torch,soundfile as sf,numpy as np
L=open('/tmp/klein.lock','w'); fcntl.flock(L,fcntl.LOCK_EX); torch.set_num_threads(2)
from pathlib import Path
from chatterbox.tts import ChatterboxTTS
m=ChatterboxTTS.from_local(Path('/home/claude/x/cb/m'),'cpu'); O='/home/claude/x/gate/v2/voice/'
R='/home/claude/x/gate/v2/ref/'
# name, text, speaker, exaggeration, cfg, temperature, tries
LINES=[('v03a','DOHA!','sera',1.3,.3,.9,3),('v03b','You have no power! Get back!','sera',1.3,.3,.9,3),('v07','KNEEL!','king',1.1,.3,.8,4),('v05','Who dares... stand before MY gate?','king',.8,.3,.7,2),('v08','My... lord.','king',.6,.3,.7,2),
('v09','What... what are you?','sera',.9,.3,.8,2),('v01','Everyone else ran.','doha',.55,.4,.7,2),('v02','I was tired of running.','doha',.55,.4,.7,2),('v04',"That's what I told them.",'doha',.65,.4,.7,2),('v10a','Oh... I forgot to mention.','doha',.7,.4,.7,2),('v10b','The gate... is mine.','doha',.65,.3,.7,2)]
for n,t,s,e,c,T,k in LINES:
    for i in range(k):
        a=time.time(); torch.manual_seed(100+i); w=m.generate(t,audio_prompt_path=R+s+'.wav',exaggeration=e,cfg_weight=c,temperature=T).squeeze().numpy(); sf.write(f'{O}{n}_{i}.wav',w,m.sr); print(n,i,round(len(w)/m.sr,2),'s took',round(time.time()-a),flush=True)

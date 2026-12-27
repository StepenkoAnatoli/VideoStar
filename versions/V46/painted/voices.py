import sys,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
from scipy.signal import resample_poly,butter,sosfilt
k=Kokoro('kokoro-v1.0.onnx','voices-v1.0.bin'); S=k.get_voice_style
doha=S('am_fenrir')*.55+S('am_michael')*.45; sera=S('af_bella')*.7+S('af_heart')*.3; king=S('am_onyx')*.6+S('bm_george')*.4
L=[('v01','Everyone else ran.',doha,.86,0),('v02','I was tired of running.',doha,.86,0),('v03a','Doha!',sera,1.0,1),('v03b','You have no power! Get back!',sera,1.18,1),
('v04',"That's what I told them.",doha,.9,0),('v05','Who dares, stand before my gate?',king,.85,-5),('v07','Kneel!',king,.8,-6),('v08','My lord.',king,.72,-5),
('v09','What... are you?',sera,.8,0),('v10a','Forgot to mention.',doha,.92,0),('v10b','The gate, is mine.',doha,.8,-.5)]
for n,t,v,s,p in L:
    x,sr=k.create(t,voice=v,speed=s*2**(-p/12),lang='en-us'); x=x.astype(np.float64)
    f=2**(-p/12); y=resample_poly(x,int(48000*f/100),sr//100)
    i=np.where(np.abs(y)>.012)[0]; y=y[max(0,i[0]-900):i[-1]+4000]; y/=np.abs(y).max()
    if v is sera and p: y=np.tanh(y*2.2)/np.tanh(2.2)
    if v is king:
        lo=resample_poly(y,3,2)[:len(y)] ; lo=sosfilt(butter(2,500,fs=48000,output='sos'),np.interp(np.arange(len(y))*.75,np.arange(len(y)),y)); y=np.tanh(1.5*(y+.35*lo)); y/=np.abs(y).max()
    sf.write(f'/home/claude/x/gate/voice/{n}.wav',y*.9,48000); print(n,round(len(y)/48000,2),t)

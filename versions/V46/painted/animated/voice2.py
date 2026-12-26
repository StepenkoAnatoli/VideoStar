"""Best take of each line, cut out word by word, and the mouth shape for every film frame."""
import numpy as np,soundfile as sf,json,os
from scipy.signal import resample_poly,butter,sosfilt
V='/home/claude/x/gate/v2/takes/'; SR=48000
#  line : take, from, to (seconds in the take), pitch change in semitones, character
CUT={'v01':('v0102_e0.6_c0.5_t0.6_s60',0,1.2,-.7,'doha'),'v02':('v0102_e0.6_c0.5_t0.6_s60',1.36,2.82,-.7,'doha'),
'v03a':('v03_e1.1_c0.5_t0.6_s14',0,.98,0,'sera'),'v03b':('v03_e1.1_c0.5_t0.6_s14',1.0,3.86,0,'sera'),
'v04':('v04_e0.7_c0.5_t0.6_s70',2.1,3.26,-.7,'doha'),'v05':('v05_e1.0_c0.5_t0.6_s31',0,2.02,-4,'king'),
'v07':('v07_e1.2_c0.6_t0.6_s41',0,.84,-4.5,'king'),'v08':('v08_e0.7_c0.5_t0.6_s51',1.20,2.12,-4,'king'),
'v09':('v09_e0.8_c0.5_t0.6_s21',1.44,2.38,0,'sera'),'v10a':('../takes10/v10_e0.7_c0.5_t0.6_s82',0,1.60,-.7,'doha'),'v10b':('../takes10/v10_e0.7_c0.5_t0.6_s82',1.62,3.05,-1,'doha')}
def line(n):
    f,a,b,p,who=CUT[n]; x,sr=sf.read(V+f+'.wav'); x=x[int(a*sr):int(b*sr)]; k=2**(-p/12)
    y=resample_poly(x,int(round(SR*k/100)),sr//100)               # lower and, for the king, slower
    e=np.convolve(np.abs(y),np.ones(480)/480,'same'); i=np.where(e>e.max()*.03)[0]; y=y[max(0,i[0]-700):i[-1]+2400].copy(); q=300; y[:q]*=np.linspace(0,1,q); y[-1200:]*=np.linspace(1,0,1200)
    if who=='king':
        t=np.arange(len(y)); lo=np.interp(t*.75,t,y); lo=sosfilt(butter(2,420,fs=SR,output='sos'),lo); y=y/np.abs(y).max(); y=np.tanh(1.5*(y+.45*lo/np.abs(lo).max()))
    y=y+.5*sosfilt(butter(1,2500,'high',fs=SR,output='sos'),y) if who=='king' else y      # consonants stay crisp when the voice goes down
    r=np.sqrt((y[np.abs(y)>.02*np.abs(y).max()]**2).mean()); return y/r*.16
def mouth(y,fps=24):
    """0 shut, 1 half, 2 open; drawn on twos like hand animation, and always shut before and after."""
    n=int(np.ceil(len(y)/SR*fps)); e=np.array([np.sqrt((y[int(i*SR/fps):int((i+1)*SR/fps)]**2).mean()+1e-9) for i in range(n)]); e/=np.percentile(e,92)
    s=np.where(e>.72,2,np.where(e>.2,1,0)); s=np.repeat([max(s[i:i+2]) if i%4 else int(np.median(s[i:i+2])) for i in range(0,n,2)],2)[:n]; return s.tolist()
if __name__=='__main__':
    json.dump({n:mouth(line(n)) for n in CUT},open('lips.json','w'))
    for n in CUT:
        try: y=line(n); print(n,round(len(y)/SR,2),''.join(map(str,mouth(y)))); sf.write(f'/tmp/L_{n}.wav',y/np.abs(y).max()*.9,SR)
        except Exception as e: print(n,'missing',type(e).__name__)

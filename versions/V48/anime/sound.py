"""The sound of a film, from the cues in its plan. A cue: {"at": seconds after the shot begins, "what", "db", "pan", ...}."""
import numpy as np, synth as Y
from scipy import signal
def _pre(f): return lambda k,c: (f(k,hall=False,pre=.25),-.25)          # these begin a quarter of a second before the blow itself
WHAT={'clash':_pre(Y.clash),'armour':_pre(Y.armour),
 'step':lambda k,c:(Y.step(k),0),'drum':lambda k,c:(Y.drum(k,c.get('f',58)),0),'string':lambda k,c:(Y.string(k,c.get('f',220),c.get('long',2.2),c.get('bright',.5)),0),
 'breath in':lambda k,c:(Y.breath(k,False,c.get('long',.4)),0),'breath out':lambda k,c:(Y.breath(k,True,c.get('long',.5)),0),
 'whoosh':lambda k,c:(Y.whoosh(np.random.default_rng(k),c.get('long',.4),c.get('low',220),c.get('high',3200)),-c.get('long',.4)),   # ends at "at"
 'grind':lambda k,c:(Y.grind(k,c.get('long',1.5)),0),'current':lambda k,c:(Y.current(k,c.get('long',2.5)),0),
 'roll':lambda k,c:(roll(k,c.get('long',2.0)),0),'silence':None}
MUSIC={'drum','string','roll'}
def roll(k,d):
    """Drums that run up to something."""
    g=np.random.default_rng(k); o=np.zeros((int((d+.4)*Y.SR),2)); T=np.arange(0,d,.125)
    for i,at in enumerate(T): Y.place(o,Y.drum(k*31+i,[58,78,70,92][i%4]),at+g.uniform(0,.004),-11+9*i/len(T)+(0 if i%4 else 2),.35*(-1)**i)
    return o
def make(film,times,out):
    """times: what cut.make gave back. Writes a WAV file."""
    L=times['length']+.4; n=int(L*Y.SR); t=np.arange(n)/Y.SR; mu,fx=np.zeros((n+4*Y.SR,2)),np.zeros((n+4*Y.SR,2)); hole=np.ones(n); k=1; w=film.get('wind',-36)
    for s in film['shots']:
        for c in s.get('sound',[]):
            at=times['shots'][s['id']]+c.get('at',0); k+=1
            if c['what']=='silence': a=int(max(0,at)*Y.SR); hole[a:a+int(c.get('long',.05)*Y.SR)]=.03; continue
            x,off=WHAT[c['what']](c.get('seed',k),c); at+=off
            if at<0: x=x[int(-at*Y.SR):]; at=0
            Y.place(mu if c['what'] in MUSIC else fx,x,at,c.get('db',-6),c.get('pan',0))
    bed=Y.wind(3,L)[:n]; bed*=Y.lin(w)/np.sqrt((bed**2).mean()); x=bed+Y.in_room(mu[:n],Y.HALL,-14)[:n]*.9+Y.in_room(fx[:n],Y.HALL,-15)[:n]; hole=np.convolve(hole,np.ones(96)/96,'same')
    x*=(hole*np.interp(t,[L-.5,L],[1,0]))[:,None]
    for c in range(2): x[:,c]=signal.sosfiltfilt(signal.butter(2,34,'hp',fs=Y.SR,output='sos'),x[:,c])
    Y.write(out,Y.limit(x/max(1e-9,np.abs(x).max())*Y.lin(5.5),-1.5))

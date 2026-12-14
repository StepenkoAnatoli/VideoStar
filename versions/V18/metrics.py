"""Measure local support, projection, pitch and continuity on the baked frames."""
import numpy as np,sys,json
from pathlib import Path
def measure(n):
    z=np.load(Path('work')/n/'geo.npz')
    v,m,c=[z[k] for k in ('v','m','cam')]
    ctr=m[0,:,:3,3]/.05
    def near(p):
        i=np.linalg.norm(ctr-p,axis=1).argmin()
        if np.linalg.norm(ctr[i]-p)>.064:raise ValueError((p,ctr[i]))
        return i
    def local(i):
        return v[v[:,6]==i,:3]
    def extrema(i):
        pts=local(i)
        return np.array([pts.min(0),pts.max(0)])
    def project(i,frames):
        pts=extrema(i)
        corners=np.array([[x,y,w,1] for x in pts[:,0] for y in pts[:,1] for w in pts[:,2]]).T
        cam=c[frames];mm=m[frames,i]
        view=np.linalg.inv(cam[:,:16].reshape(-1,4,4))@mm@corners
        x=.5-cam[:,16,None]/24*view[:,0]/view[:,2]
        y=.5+cam[:,16,None]/24*9/16*view[:,1]/view[:,2]
        return np.ptp(x,axis=1),np.stack((x.min(1),x.max(1),y.min(1),y.max(1)),1)
    support={};drift={}
    def contact(label,a,b,start=0):
        rel=np.linalg.inv(m[:,b])@m[:,a]
        gap=(rel[:,2,3]+extrema(a)[0,2]-extrema(b)[1,2])*1000
        support[label]=[round(float(gap[start:].min()),3),round(float(gap[start:].max()),3)]
        drift[label]=round(float(np.ptp(rel[start:,:2,3],axis=0).max()*1000),4)
    if n=='Watch':
        card=near([.37,-1.8,1.393]);base=near([.37,-1.18,.896]);job=near([.37,-1.18,1.393])
        contact('job',job,base);contact('review',near([.37,-1.18,11.063]),job,147)
    else:
        ship=n.startswith('Islands')
        deck=near([0,0,-.126] if ship else [-1.18,0,-.113])
        for k,x in enumerate([-1.62,-.72]):
            foot=near([x,-.155,.192]);contact('foot'+str(k),foot,deck)
        def band(h):
            ids=np.where(np.linalg.norm(ctr-[1.48,0,h],axis=1)<.05)[0]
            return min(ids,key=lambda i:np.ptp(local(i)[:,0]))
        job=band(1.274)
        fee=band(4.61 if ship else 11.29)
        contact('job',job,near([1.44,0,.54]))
        contact('review',fee,job,147)
        card=near([1.48,-.966,1.274])
    width,xy=project(card,slice(147,180))
    centers=np.array([extrema(i).mean(0) for i in range(len(ctr))])
    actual=np.einsum('ntij,tj->nti',m[:,:,:3,:3],centers)+m[:,:,:3,3]
    active=np.linalg.norm(np.diff(actual,axis=0),axis=2)
    jumps=np.max(active,axis=1)
    r={'mesh_count':len(ctr),'travel_x':float(np.ptp(c[:,3])),'moving':int(np.sum(active.max(0)>1e-5)),'support_mm':support,'slip_mm':drift,'min_width':round(float(width.min()),4),'clip_frames':(147+np.where(((xy<.035)|(xy>.965)).any(1))[0]).tolist(),'largest_world_step_frame':int(jumps.argmax()+1),'largest_step_m':float(jumps.max()),'step_review':(1+np.where(jumps>.101)[0]).tolist()}
    Path(n+'-geometry.json').write_text(json.dumps(r,indent=2))
    return r
if __name__=='__main__':
    for n in sys.argv[1:]:print(n,measure(n))

"""Read evaluated scene transforms without importing Blender in the editor."""
from pathlib import Path
import numpy as np,json,sys
def analyze(n):
    geo=np.load(Path('work')/n/'geo.npz')
    v,m,c=[geo[k] for k in ['v','m','cam']]
    first=m[0,:,:3,3]/.05
    def at(x,y,z):
        dist=np.linalg.norm(first-[x,y,z],axis=1)
        idx=dist.argmin()
        if dist[idx]>.05:raise ValueError((x,y,z,first[idx]))
        return idx
    def world(i):
        pts=v[v[:,6]==i,:3]
        bounds=np.array([pts.min(0),pts.max(0)])
        return np.einsum('ijk,lk->ilj',m[:,i,:3,:3],bounds)/.05+m[:,i,None,:3,3]/.05
    def span(a,b,l,r):
        gap=world(a)[l:r,:,2].min(1)-world(b)[l:r,:,2].max(1)
        return [round(float(x),5) for x in [min(gap),max(gap)]]
    def width(i,l,r):
        points=world(i)[l:r]*.05
        vp=np.linalg.inv(c[l:r,:16].reshape(-1,4,4))
        q=np.einsum('ijk,ilk->ilj',vp[:,:3,:3],points)+vp[:,None,:3,3]
        px=.5-q[:,:,0]/q[:,:,2]*c[l:r,None,16]/24
        return [round(float(x),4) for x in [px.min(),px.max(),np.ptp(px,axis=1).min()]]
    pieces={}
    if n.startswith('Pip'):
        pieces['foot_deck']=span(at(-1.62,-.155,.23),at(-1.9,0,-.102),0,360)
        pieces['work_base']=span(at(1.48,0,1.274),at(1.44,0,.54),0,360)
        # Select the thin vertical wrapping bands by the smallest local X span.
        def ribbon(z):
            ids=np.where(np.linalg.norm(first-[1.48,0,z],axis=1)<.03)[0]
            return min(ids,key=lambda i:np.ptp(v[v[:,6]==i,0]))
        pieces['work_base']=span(ribbon(1.274),at(1.44,0,.54),0,360)
        pieces['review_work']=span(ribbon(11.292),ribbon(1.274),146,360)
        pieces['label']=width(at(1.48,-.966,1.274),146,180)
    elif n=='Factory':
        pieces['work_belt']=span(at(-2.5,0,1.8185),at(-1.25,0,1.188),0,360)
        pieces['review_work']=span(at(0,0,10.5085),at(-2.5,0,1.8185),146,360)
        pieces['press_review']=span(at(0,0,13.01),at(0,0,10.5085),248,360)
        pieces['label']=width(at(-2.5,-.85,1.8185),146,180)
    else:
        def coin(i):
            z=.861+i*.32+(6.45 if i>=6 else 0)
            return max(np.where(np.linalg.norm(first-[0,-.79,z],axis=1)<.03)[0],key=lambda x:np.ptp(v[v[:,6]==x,2]))
        for i in range(11):pieces['coin'+str(i+1)]=span(coin(i),coin(i-1) if i else at(0,-.79,.591),182,360)
    origin=m[:,:,:3,3]/.05
    steps=np.linalg.norm(np.diff(origin,axis=0),axis=2)
    pieces['mesh_count']=len(first)
    pieces['moving_meshes']=int((steps.max(0)>.00001).sum())
    pieces['largest_step']=[int(steps.max(1).argmax())+1,round(float(steps.max()),4)]
    pieces['camera_travel']=round(float(np.ptp(c[:,3]/.05)),3)
    pieces['unsupported']=[k for k,v in pieces.items() if isinstance(v,list) and len(v)==2 and k!='largest_step' and max(abs(x) for x in v)>.005]
    return pieces
if __name__=='__main__':
    for n in sys.argv[1:]:
        result=analyze(n);print(n,result)
        Path(n+'-geometry.json').write_text(json.dumps(result,indent=2))

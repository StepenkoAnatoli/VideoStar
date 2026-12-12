from pathlib import Path
import numpy as np,json
def measure(name):
    a=np.load(Path(__file__).parent/'work'/name/'geo.npz')
    v,m,c=a['v'],a['m'],a['cam']
    def points(i):
        p=v[v[:,6]==i,:3]
        return np.c_[p,np.ones(len(p))]@m[:,i].transpose(0,2,1)
    def plaque(z):
        ids=np.where(np.linalg.norm(m[322,:,:3,3]-.05*np.array([1.48,-.966,z]),axis=1)<1e-5)[0]
        i,=ids
        return points(i),points(i-1)
    work,bottom=plaque(1.276)
    review,top=plaque(2.493)
    gap=(top[:,:,2].min(1)-bottom[:,:,2].max(1))*1000
    assert gap.min()>-0.001 and gap[-1]<.2
    span=slice(265,324)
    widths=[]
    for p in (work,review):
        cam=c[span]
        xyz=p[span]@np.linalg.inv(cam[:,:16].reshape(-1,4,4)).transpose(0,2,1)
        uv=[540,960]+xyz[:,:,:2]*[1,-1]*1080*cam[:,None,16:17]/(-24*xyz[:,:,2:3])
        assert (uv>[90,476]).all() and (uv<[990,1420]).all()
        widths.extend(np.ptp(uv[:,:,0],axis=1))
    return dict(mean_plaque_px=round(float(np.mean(widths)),1),min_gap_mm=round(float(gap.min()),3),settled_gap_mm=round(float(gap[-1]),3))
if __name__=='__main__':
    d={n:measure(n) for n in ['Pip','Final']}
    d['width_ratio']=round(d['Final']['mean_plaque_px']/d['Pip']['mean_plaque_px'],2)
    assert d['width_ratio']>1.45
    print(json.dumps(d,indent=2))

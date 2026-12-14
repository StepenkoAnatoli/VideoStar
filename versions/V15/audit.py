"""Compare unoccluded prices with decoded footage, including all lift frames."""
from sample import *
from direct import get,run
import re
def check(a):
    regions=[(slice(217,246),slice(161,222)),(slice(272,293),slice(174,209))]
    stats=[]
    for y,x in regions:
        region=a[:,y,x].astype('int16')
        ref=region[350]
        change=(np.max(abs(region[376:492]-ref),axis=-1)>54).mean((1,2))
        stats.append(dict(flagged=int(sum(change>.08)),peak=round(float(max(change)),4),frame=376+int(change.argmax())))
    return stats
def measure(name):
    path=r/(name+'-V15.mp4')
    proc=sp.run(['ffmpeg','-hide_banner','-i',str(path),'-af','ebur128=peak=true','-f','null','-'],capture_output=True,check=True)
    summary=proc.stderr.decode().split('Summary:')[-1]
    return [float(re.search(k+r':\s+(-?[0-9.]+)',summary)[1]) for k in ('I','Peak')]
def audit():
    selection=run()
    assert selection['winner']=='Pip'
    results={}
    for name in ['Gauge','Measure','Pip','Final','Clean']:
        q=get(name)
        assert not q['blockers'] and q['frames']==576 and q['size']==[1080,1920]
        a=read(name)
        stats=dict(distinct=len({x.tobytes() for x in a}),lufs_and_peak=measure(name))
        if name in ('Pip','Final','Clean'):
            stats['prices']=check(a)
            for i in (290,350,386,390,391,392,399,410):
                Image.fromarray(a[i]).save(r/'frames'/f'{name}{i}.png')
            if name=='Final':
                broken=a.copy()
                broken[390,217:246,161:222]=0
                assert check(broken)[0]['flagged']>=1
                # Caption rectangle starts below the cost copy.
                assert (a[350,371:399,25:228].mean(axis=2)>190).sum()>100
        results[name]=stats
        del a
    print(json.dumps(results,indent=2))
    assert results['Pip']['prices'][0]['flagged']>0
    assert all(v['flagged']==0 for n in ('Final','Clean') for v in results[n]['prices'])
if __name__=='__main__':audit()

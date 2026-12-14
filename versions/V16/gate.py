"""Scene and delivery checks. Run after rendering. The optional --history needs V15 films."""
import json,sys,hashlib,itertools
from sample import *
def data(name):return json.loads((r/(name+'.json')).read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(q):
    rules={'meshes':100,'triangles':30000,'thick':80,'lights':3,'materials':8,'camera_travel':.12,'parts':2,'motion_unique':480}
    for k,v in rules.items():
        if q[k]<v:raise ValueError(k)
    if q['name'] in ['Pip','Final'] and q['bones']<8:raise ValueError('rig')
    if q['reopen_error']>.0002:raise ValueError('scene')
    if q['max_repeat']>4 or q['blockers']:raise ValueError('cadence')
    if q['mae']>9:raise ValueError('frame mismatch')
    if q['format']!=[1080,1920,24,576]:raise ValueError('format')
    return True
def inspect(n):
    from film import overlay,Stage
    work=r/'work'/n;movie=r/(n+'-V16.mp4')
    report=data(n);q=data(n+'-scene')
    assert report['sha256']==sha(movie)
    a=read(n);h=[hashlib.sha256(x.tobytes()).digest() for x in a[:492]]
    stage=Stage(n)
    frames=[16,119,226,310,355,430]
    def crop(a):return a[106:351].astype('f')
    ref=np.array([crop(np.array(overlay(stage.draw(i),i,n).resize((270,480),Image.Resampling.BOX))) for i in frames])
    def error(x):return round(float(abs(ref-np.array([crop(x[i]) for i in frames])).mean(axis=(1,2,3)).max()),3)
    q.update(name=n,movie_sha=sha(movie),blend_sha=sha(work/(n+'.blend')),triangles=len(np.load(work/'geo.npz')['ix'])//3,
        parts=int((np.max(np.abs(stage.m[:492]-stage.m[0]),axis=(0,2,3))>.003).sum()),
        camera_travel=float(np.linalg.norm(np.ptp(stage.view[:492,[3,7,11]],axis=0))),
        motion_unique=len(set(h)),max_repeat=max(len(list(g)) for _,g in itertools.groupby(h)),
        mae=error(a),frames_checked=frames,blockers=report['blockers'],format=[*report['size'],report['fps'],report['frames']])
    assert Image.open(work/'portrait.png').size==(1080,1920)
    check(q)
    if '--history' in sys.argv:
        raw=sp.check_output(['ffmpeg','-v','error','-xerror','-i',str(r.parent/'V15'/(n+'-V15.mp4')),'-an','-vf','scale=270:480:flags=area','-pix_fmt','rgb24','-f','rawvideo','-'])
        old=error(np.frombuffer(raw,dtype='uint8').reshape(a.shape))
        try:check(dict(q,mae=old))
        except ValueError as e:
            assert str(e)=='frame mismatch'
            q.update(v15_mae=old,previous_clip_rejected=True)
        else:raise ValueError('accepted V15')
    (r/(n+'-gate.json')).write_text(json.dumps(q,indent=2))
    print(n,'passed')
def choose():
    plan=data('brief');ratings=data('reviews');scores={}
    assert set(ratings)=={'Gauge','Measure','Pip'}
    for n,d in ratings.items():
        q=data(n+'-gate');check(q)
        assert q['movie_sha']==sha(r/(n+'-V16.mp4')) and q['blend_sha']==sha(r/'work'/n/(n+'.blend'))
        assert d['observation'] and all(type(d[k])==int and 1<=d[k]<=5 for k in plan['weights'])
        if all(d[k]>=v for k,v in plan['minimum'].items()):scores[n]=sum(d[k]*w for k,w in plan['weights'].items())/5
    return dict(scores=scores,winner=max(scores,key=lambda n:(scores[n],ratings[n]['story'],ratings[n]['silent'])),editorial=True)
if __name__=='__main__':
    if sys.argv[1]=='choose':print(json.dumps(choose(),indent=2))
    else:inspect(sys.argv[1])

"""The anime section: a plan's faults, the order of the work, the held drawings, the hand-made frames, the sound. No model, no network."""
import copy,json,os,subprocess,sys,tempfile,unittest
import cv2,numpy as np
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,HERE)
from anime import board,cut,hand,plan,sound
FILM=plan.load(os.path.join(HERE,'anime','films','the_winner.json'))
def small():
    """Two drawings, a blow and a clip, small enough to cut in a second."""
    return dict(title='t',size=[256,256],fps=24,style='ink',people={'ann':{'sheet':'a woman'}},shots=[
        dict(id='one',seconds=.5,first=dict(draw='ann',see=['ann']),last=dict(draw='ann turned',see=['one.first']),frames=17,move='she turns',sound=[dict(at=0,what='drum')]),
        dict(id='hit',seconds=.2,blow=dict(to='one'),sound=[dict(at=-.05,what='silence',long=.05),dict(at=0,what='clash')])])
class Plan(unittest.TestCase):
    def test_the_film_in_the_folder_has_no_faults(self): self.assertEqual(plan.faults(FILM),[])
    def test_each_fault_is_named(self):
        def bad(f,word):
            x=small(); f(x); F=plan.faults(x); self.assertTrue(any(word in q for q in F),(word,F))
        bad(lambda x:x.update(size=[1280,719]),'size'); bad(lambda x:x.update(size=[True,256]),'size'); bad(lambda x:x.update(style=' '),'style'); bad(lambda x:x['shots'][0].update(frames=18),'frames one of')
        bad(lambda x:x['shots'][0].update(id='ann'),'taken'); bad(lambda x:x['shots'][0]['first'].update(see=['bob']),'not drawn before'); bad(lambda x:x['shots'][0]['first'].update(see=['one.last']),'not drawn before')
        bad(lambda x:x['shots'][1]['blow'].update(to='nobody'),'blow needs'); bad(lambda x:x['shots'][0].pop('move'),'say what moves'); bad(lambda x:x['shots'][0].pop('first'),'no first drawing'); bad(lambda x:x['shots'][0].update(step=4),'step')
        bad(lambda x:x['shots'][0].update(to=17),'outside the clip'); bad(lambda x:x['shots'][0].update({'from':9,'to':3}),'not before'); bad(lambda x:x['shots'][0].update(speed=2),'not known'); bad(lambda x:x['shots'][0]['sound'].append({'what':'trumpet'}),'not known'); bad(lambda x:x['shots'][0].update(seconds=float('nan')),'seconds')
        bad(lambda x:x['shots'][0].update(leave=[5]),'leave'); bad(lambda x:x['shots'][0].update(push=[1,2]),'push')
    def test_what_is_no_film_is_a_fault_and_no_crash(self):
        for x in(None,[],{}, {'shots':[None]}, {'people':{'a':None},'shots':[{'id':3}]}, {'size':'big','shots':[{'id':'a','seconds':'1','first':3,'blow':7}]}): self.assertTrue(plan.faults(x))
    def test_a_clip_too_big_for_the_card_is_refused(self):
        x=small(); x['size']=[1920,1088]; x['shots'][0]['frames']=41; self.assertTrue(any('do not fit' in q for q in plan.faults(x)))
    def test_nothing_is_drawn_before_what_it_looks_at(self):
        seen=set()
        for j in plan.draw_jobs(FILM,'d'):
            for r in j['refs']: self.assertIn(r,seen)
            seen.add(j['out'])
        for j in plan.move_jobs(FILM,'d'): self.assertIn(j['first'],seen); self.assertIn(j.get('last',j['first']),seen)
class Held(unittest.TestCase):
    def test_drawings_are_held_on_twos_and_end_on_the_last(self):
        P=cut.picks(24,21,2); self.assertEqual(P[::2],P[1::2]); self.assertEqual((P[0],P[-1]),(0,20)); self.assertEqual(P,sorted(P))
    def test_a_streak_lasts_four_frames_however_long_the_hidden_part_is(self):
        P=cut.picks(48,33,2,leave=[11,25]); self.assertEqual(P.count(None),4); a=P.index(None); self.assertEqual(P[a:a+4],[None]*4); self.assertLess(P[a-1],11); self.assertGreater(P[a+4],25); self.assertEqual((P[0],P[-1],len(P)),(0,32,48))
class Hand(unittest.TestCase):
    def test_same_seed_same_drawing(self):
        a,b,c=(hand.blow(320,176,160,88,s) for s in(3,3,4)); self.assertTrue((a==b).all()); self.assertFalse((a==c).all())
    def test_the_glow_leaves_the_drawing_in_a_bright_moon(self):
        im=np.full((360,640,3),60,np.uint8); cv2.circle(im,(320,180),150,(236,238,240),-1); cv2.circle(im,(300,170),40,(205,208,212),-1); o=hand.cel(im,0,grain=0).astype(int); self.assertGreater(o[180,420].mean()-o[170,300].mean(),14)
class Flash(unittest.TestCase):
    def test_a_blow_flashes_twice_at_most(self):
        with tempfile.TemporaryDirectory() as d:
            g=np.random.default_rng(1); cv2.imwrite(f'{d}/one.first.png',cv2.resize(g.integers(0,255,(24,24,3),np.uint8),(256,256),interpolation=cv2.INTER_CUBIC)); f=small(); f['shots'][1]['seconds']=.34; P=[np.full((256,256,3),110,np.uint8)]+cut.shot(f,f['shots'][1],d,5)+[np.full((256,256,3),40,np.uint8)]
        lum=[float((((p[...,::-1]/255.)**2.2)@np.array([.2126,.7152,.0722])).mean()) for p in P]; turns=0; last=lum[0]; way=0
        for v in lum[1:]:                                              # a flash is a pair of opposite changes of a tenth or more
            if abs(v-last)>=.1 and min(v,last)<.8:
                w=1 if v>last else -1; turns+=w!=way; way=w; last=v
            elif (v-last)*way>0: last=v
        self.assertLessEqual(turns/2,2,[round(v,2) for v in lum])
class Cut(unittest.TestCase):
    def test_a_small_film_from_plan_to_file(self):
        f=small(); self.assertEqual(plan.faults(f),[])
        with tempfile.TemporaryDirectory() as d:
            g=np.random.default_rng(0)
            for n in('one.first','one.last'): cv2.imwrite(f'{d}/{n}.png',cv2.resize(g.integers(0,255,(16,16,3),np.uint8),(256,256)))
            p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s','256x256','-r','16','-i','-','-c:v','libx264','-pix_fmt','yuv420p',f'{d}/one.mp4'],stdin=subprocess.PIPE)
            for k in range(17): p.stdin.write(np.full((256,256,3),k*12,np.uint8).tobytes())
            p.stdin.close(); self.assertEqual(p.wait(),0)
            with open(f'{d}/f.json','w') as q: json.dump(f,q)
            r=subprocess.run([sys.executable,'-m','anime','cut',f'{d}/f.json',d,f'{d}/o.mp4'],cwd=HERE,capture_output=True,text=True); self.assertEqual(r.returncode,0,r.stderr); T=json.loads(r.stdout); self.assertEqual(T['shots'],{'one':0.0,'hit':.5})
            s=json.loads(subprocess.run(['ffprobe','-v','error','-show_streams','-of','json',f'{d}/o.mp4'],capture_output=True,text=True).stdout)['streams']; self.assertEqual(sorted(x['codec_type'] for x in s),['audio','video']); self.assertEqual(int(next(x for x in s if x['codec_type']=='video')['nb_frames']),12+5+20)
            board.board(f,d,f'{d}/b.jpg'); self.assertEqual(cv2.imread(f'{d}/b.jpg').shape[0],2*448)
    def test_every_sound_can_be_made(self):
        for n,f in sound.WHAT.items():
            if f: x,off=f(3,{}); self.assertTrue(np.isfinite(x).all() and np.abs(x).max()>.1,n); self.assertLessEqual(off,0)
if __name__=='__main__': unittest.main()

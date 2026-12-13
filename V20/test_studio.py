import unittest
from acting import mouth
from verify import performance,read,clock
from film import captions
import numpy as np
class Tests(unittest.TestCase):
    def setUp(self):
        self.takes=read('work/GlowPlus/takes.json')
        self.tracks=read('work/GlowPlus/performance.json')
    def test_reopen(self):
        self.assertEqual(len(performance(self.takes,self.tracks)),8)
    def test_mute(self):
        for row in self.tracks['Pip']:row['jaw']=0
        with self.assertRaisesRegex(ValueError,'wrong speaker'):performance(self.takes,self.tracks)
    def test_listener(self):
        self.tracks['Moss'][10]['jaw']=.4
        with self.assertRaisesRegex(ValueError,'wrong speaker'):performance(self.takes,self.tracks)
    def test_crop(self):
        self.tracks['Pip'][10]['mouth'][0]=1.03
        with self.assertRaisesRegex(ValueError,'out of frame'):performance(self.takes,self.tracks)
    def test_overlap(self):
        self.takes[1]['start']=.45
        with self.assertRaisesRegex(ValueError,'overlap'):performance(self.takes,self.tracks)
    def test_closed(self):
        for phoneme in ('m','b','p'):
            self.assertEqual(mouth(.01,{'phones':[[phoneme,0,.06],['aa',.06,.15]]}),(0,0))
    def test_sync(self):
        w=np.random.default_rng(19).normal(size=48000)
        for shift in [-2400,2400]:
            self.assertAlmostEqual(clock(w,np.roll(w,shift))[1],shift/48,places=1)
        with self.assertRaisesRegex(ValueError,'silence'):clock(w,w*0)
    def test_caption(self):
        for (a,b,_,line),take in zip(captions(self.takes),self.takes):
            self.assertLessEqual(a,take['start'])
            self.assertGreaterEqual(b,take['end'])
            self.assertLess(len(line)/(b-a),20)
    def test_editorial(self):
        r=read('selection.json')
        for n in ('V19','Glow','Fold','Snow'):
            self.assertEqual(np.dot(list(r['weights'].values()),r[n]['marks'])/5,r[n]['total'])
        self.assertEqual(max(('Glow','Snow','Fold'),key=lambda n:r[n]['total']),r['winner'])
    def test_dp_looks_ahead(self):
        from director import choose
        # Spending one point at the start avoids an identical framing at the cut.
        _,path=choose([[0,1],[0,5]],[[[0,0,1],[2,0,1]],[[0,0,1],[2,0,1]]])
        self.assertEqual(path,[1,0])
    def test_repair(self):
        r=read('repair-report.json')
        self.assertGreater(r['before']['outside'],0)
        self.assertEqual(r['after']['outside'],0)
    def test_early_reply(self):
        from acting import edit
        self.assertEqual(edit('GlowPlus')[-2],300)
        self.assertEqual(edit('Fold')[-2],303)
        self.assertEqual(edit('Final-V20'),edit('GlowPlus'))
    def test_direction(self):
        for name in ['Glow','Fold','Snow','GlowPlus']:
            d=read(name+'-direction.json')
            self.assertEqual(len(d['chosen']),8)
            for j,c in enumerate(d['chosen']):
                self.assertEqual(d['alternatives'][j][c]['crop'],0)
                self.assertEqual(d['alternatives'][j][c]['occlusion'],0)
    def test_choices(self):
        for name in ['Glow','Fold','Snow','GlowPlus']:
            for take in read(name+'-voices.json'):
                self.assertEqual(len(take['variants']),2)
                p=[v['penalty'] for v in take['variants']]
                self.assertEqual(p[take['selected']],min(p))

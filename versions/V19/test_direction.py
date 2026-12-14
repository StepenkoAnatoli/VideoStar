import unittest
from acting import mouth
from verify import performance,read,clock
from film import captions
import numpy as np
class Tests(unittest.TestCase):
    def setUp(self):
        self.takes=read('work/WishPlus/takes.json')
        self.tracks=read('work/WishPlus/performance.json')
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
        for n in ('V18','Reef','Comet','Wish'):
            self.assertEqual(np.dot(list(r['weights'].values()),r[n]['marks'])/5,r[n]['total'])
        self.assertEqual(max(('Wish','Reef','Comet'),key=lambda n:r[n]['total']),r['winner'])

from check import read,verify
from dynamics import release,pendulum,ribbon
import unittest,numpy as np
class Studio(unittest.TestCase):
    def test_substeps(self):
        for h in [.106,.44]:
            trace=[]
            z,hit=release(h,trace=trace)
            self.assertTrue(min(trace)>=0 and z[137]>0 and z[139]>z[138])
            # A substep may land before the 24 Hz sample. Test the actual impact.
            k=trace.index(0.)
            self.assertIn(k,[2759,2760])
            self.assertGreater(trace[k-1],0)
            self.assertGreater(trace[k+1],0)
            self.assertLessEqual(z[138]*.05,.23*(2*9.81*h)**.5/480)
            self.assertLess(abs(hit[0][0]-5.75),.003)
            self.assertTrue(all(b[1]<a[1] for a,b in zip(hit,hit[1:])))
            self.assertEqual(max(z[147:]),0)
    def test_flag(self):
        r=np.array(ribbon());self.assertEqual(np.max(abs(r[:,0])),0)
        self.assertLess(np.abs(np.linalg.norm(np.diff(r,axis=1),axis=2)-.19).max(),.027)
    def test_stop(self):
        self.assertLess(max(map(abs,pendulum()[-24:])),.0001)
    def test_rubric(self):
        d=read('selection')
        for k in ['Rain','Watch','Islands','V17']:
            self.assertEqual(np.dot(d[k]['marks'],list(d['weights'].values()))/5,d[k]['total'])
    def test_gate(self):
        s=read('IslandsPlus-scene');g=read('IslandsPlus-geometry');m=read('Final-V18')
        self.assertFalse(verify(g,s,m,True))
        for k,bad in [('moving',0),('travel_x',.001),('min_width',.2),('clip_frames',[148]),('support_mm',{'left':[0,1.03]}),('slip_mm',{'right':.4})]:
            self.assertTrue(verify({**g,k:bad},s,m,True))
        for k,bad in [('bones',0),('thick',1),('reopen_error',.4)]:
            self.assertTrue(verify(g,{**s,k:bad},m,True))
        self.assertTrue(verify(g,s,{**m,'measured':{'input_i':-16,'input_tp':0}},True))

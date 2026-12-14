import unittest,random,json
from pathlib import Path
from panel import allocate,analyze,interval,arms
from timeline import cuts
class Studio(unittest.TestCase):
    def test_balance(self):
        seq=list(allocate(7,random.Random(3)).values())
        self.assertEqual(len(seq),42)
        for i in range(0,42,6):self.assertCountEqual(seq[i:i+6],arms)
    def test_missing(self):
        s=analyze({'x':'21s','y':'21s'},[dict(id='x',arm='21s',seconds=8,ended=False,max='11',paid='0',cause='limit',end='give')])
        self.assertEqual(s['21s']['correct_if_missing_fail_or_pass'],[1,2])
        self.assertEqual(s['21s']['completed'],0)
        self.assertEqual(s['21s']['reached'],{3:1,8:1,12:0})
        self.assertIsNone(interval(0,0))
        self.assertEqual(interval(1,1),[.2065,1])
    def test_reverse(self):
        r=dict(id='x',arm='BA',choice='first',reason='clarity')
        self.assertEqual(analyze({'x':'BA'},[r])['BA']['B'],1)
        for bad in [[r,r],[dict(r,choice='invalid')],[dict(r,arm='AB')]]:
            with self.assertRaises(ValueError):analyze({'x':'BA'},bad)
    def test_scores(self):
        log=json.loads(Path('selection.json').read_text())
        for k in ['V20 Glow','Star','Tram','Scoop']:
            self.assertEqual(sum(x*y for x,y in zip(log[k]['marks'],log['weights'].values())),log[k]['total']*5)
    def test_timeline(self):
        for k in ['StarPlus','Star','Tram','Scoop']:
            c=cuts(k)
            self.assertEqual(c,sorted(set(c)))
            self.assertEqual((0,360),(c[0],c[-1]))
        self.assertLessEqual(cuts('StarPlus')[5],9.12*24+1)

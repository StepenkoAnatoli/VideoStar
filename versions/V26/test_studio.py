import unittest,struct
from director import *

class Test(unittest.TestCase):
    def test_prompts(self):
        for s in BRIEFS.values():
            p=plan(s)
            self.assertAlmostEqual(sum(d for a,k,d in timing(p)),1)
            for i in range(0,432,3):
                raw=frame(p,i/432)
                header=struct.unpack('14f',raw[:56])
                self.assertEqual(len(raw),56+60*int(header[-1]))
    def test_causality(self):
        for s in ['hatch and chase egg','revive and give flower','answer and call calf','spot egg and collapse','spot flower and chase']:
            with self.assertRaises(ValueError):plan('jade bird desert '+s)
    def test_identity(self):
        p=plan('violet bird garden look and rest flower',3)
        self.assertEqual(frame(p,.32),frame(p,.32))
        self.assertNotEqual(frame(p,.32),frame(p,.59))
    def test_cross_cast(self):
        for r in RIG:
            for w in PLACES:
                for g,actions in zip(TARGETS,('approach give bloom','spot chase hatch','call answer reunite')):
                    p=plan(' '.join(('jade',r,w,g,actions)))
                    self.assertEqual(p['actions'],actions.split())
                    for a,t,d in timing(p): self.assertTrue(frame(p,t+d*.5))

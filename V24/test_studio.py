import unittest,json
from studio import *
from edit import cut
class Production(unittest.TestCase):
 def test_intent(self):
    b=propose({'prompt':'45-second anime about a desert, 21:9'},[])
    self.assertEqual((b['seconds'],b['style'],b['aspect']),(45,'anime','21:9'))
 def test_long(self):self.assertEqual(propose({'prompt':'5 minute documentary'},[])['frames'][-1],7200)
 def test_continuity(self):
    a={'prompt':'stop-motion farmer'}
    b=propose(a,[]);self.assertTrue(propose(a,[b])['review_similarity'])
    self.assertFalse(propose(dict(a,continuity=True),[b])['review_similarity'])
 def test_repeat(self):
    a=propose({'prompt':'Orchard'},[])
    self.assertNotEqual(propose({'prompt':'Orchard'},[a])['style'],a['style'])
 def test_unsupported(self):
    with self.assertRaises(ValueError):typography(propose({'prompt':'anime'},[]),'never.mp4')
 def test_hebrew(self):
    b=propose(json.loads(Path('hebrew.json').read_text()),[])
    self.assertEqual(b['frames'],[0,48,96,144])
 def test_limits(self):
    for x in [dict(prompt=''),dict(prompt='x',seconds=-1),dict(prompt='foo',cards=[]),dict(prompt='x',aspect='3:5')]:
        with self.assertRaises(ValueError):propose(x,[])
 def test_size(self):
    with self.assertRaises(ValueError):cut({'size':[3,2]},'never.mp4')
 def test_editorial(self):
    a=json.loads(Path('selection.json').read_text())
    for k,row in a['scores'].items():self.assertEqual(sum(i*j for i,j in zip(row,a['weights']))/5,a['totals'][k])
 def test_styles(self):
    self.assertTrue(all(len(row)==len(keys) for row in styles.values()))
if __name__=='__main__':unittest.main()

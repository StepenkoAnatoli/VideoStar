import unittest,json
from pathlib import Path
from unittest.mock import patch
from timeline import brief,cuts,refs,gap,melody
class TestStudio(unittest.TestCase):
    def test_all_briefs(self):
        for f in Path('briefs').glob('*.json'):
            b=brief(f.stem);c=cuts(f.stem)
            self.assertTrue(all(lo<=i<hi for lo,i,hi in zip(c,refs(f.stem),c[1:])))
            self.assertEqual(len(b['intent']),len(b['lines']))
    def test_bad_edit(self):
        b=json.loads(Path('briefs/Encore.json').read_text())
        b['cuts'][1]=b['cuts'][2]
        with patch.object(Path,'read_text',side_effect=[json.dumps(b),Path('looks.json').read_text()]):
            with self.assertRaises(ValueError):brief('Encore')
    def test_articulation(self):
        row=dict(who='Iris',phones=[('m',1,1.15),('ɑ',1.15,1.3)])
        self.assertEqual(gap(1,[row],'Iris'),0)
        self.assertGreater(gap(1.18,[row],'Iris'),.9)
        self.assertEqual(gap(1.18,[row],'Pip'),0)
    def test_score(self):
        score=json.loads(Path('selection.json').read_text())
        for n in ['Deep','Glaze','Encore','Lumen']:
            self.assertEqual(score[n]['total']*5,sum(x*y for x,y in zip(score['weights'].values(),score[n]['marks'])))
    def test_duet(self):
        notes=list(melody())
        self.assertEqual(len(notes),13)
        self.assertTrue(all(0<a<a+d<15 and f>0 for k,a,d,f in notes))
        self.assertEqual(len(set(a for k,a,d,f in notes if k=='Pip') & set(a for k,a,d,f in notes if k=='Iris')),4)
    def test_reopen(self):
        for n in ['Encore','EncorePlus','Glaze','Deep']:
            self.assertLess(json.loads(Path(n+'-scene.json').read_text())['reopen_error'],.0002)
            r=json.loads(Path(n+'-checks.json').read_text())
            if r['keyed_meshes']:self.assertLess(r['measures']['morph_vertex_error']['high'],.00001)

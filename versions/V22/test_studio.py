import unittest,json
from pathlib import Path
from unittest.mock import patch
from timeline import brief,cuts,refs,gap
class Studio(unittest.TestCase):
    def test_briefs(self):
        for f in Path('briefs').glob('*.json'):
            b=brief(f.stem);c=cuts(f.stem)
            self.assertTrue(all(a<=i<z for a,i,z in zip(c,refs(f.stem),c[1:])))
            self.assertTrue(b['audience'] and b['promise'])
    def test_invalid(self):
        for fields in [dict(cuts=[0,100,100,360]),dict(camera=[]),dict(sound='none'),dict(lines=[[2,'Unknown','a','a',1]])]:
            obj=json.loads(Path('briefs/Coral.json').read_text());obj.update(fields)
            art=Path('looks.json').read_text()
            with patch.object(Path,'read_text',side_effect=[json.dumps(obj),art]):
                with self.assertRaises(ValueError):brief('Demo')
    def test_closed(self):
        self.assertEqual(gap(1,[dict(who='Rue',phones=[('m',1,1.1)])],'Rue'),0)
    def test_editorial(self):
        o=json.loads(Path('selection.json').read_text())
        for k in ('Star','Coral','Lumen','Moon'):
            self.assertEqual(o[k]['total']*5,sum(x*y for x,y in zip(o[k]['marks'],o['weights'].values())))
    def test_reuse(self):
        a,b=brief('Seconds'),brief('Coral')
        self.assertEqual(a['set'],b['set'])
        for k in ['look','sound','cuts','audience','lines']:self.assertNotEqual(a[k],b[k])

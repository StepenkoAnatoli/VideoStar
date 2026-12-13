import unittest
from itertools import product
from studio import plan, GROUPS

class DirectorTest(unittest.TestCase):
    def test_matrix(self):
        for indices in product(*(range(len(g)) for g in GROUPS.values())):
            prompt=' '.join(group[i].split()[0] for group,i in zip(GROUPS.values(),indices))
            p=plan(prompt,19)
            self.assertEqual(tuple(p[k] for k in GROUPS),indices)
            self.assertFalse(p['inferred'])
    def test_invalid(self):
        for text in ('octopus','fox bear','bear in a cyan scarf','fox in the forest by the sea'):
            with self.assertRaises(ValueError):
                plan(text)
    def test_identity(self):
        self.assertEqual(plan('bear',17)['coat'],plan('bear in forest',17)['coat'])
        self.assertEqual(plan('bear'),plan('bear'))

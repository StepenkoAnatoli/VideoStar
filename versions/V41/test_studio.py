import unittest
if __package__:
    from .studio import showings,rank,calibrate,learn
else:
    from studio import showings,rank,calibrate,learn


class Studio(unittest.TestCase):
    def test_blind(self):
        public,key=showings("missing source","run gate","commit blocked",8)
        self.assertEqual(len(set(key.values())),3)
        self.assertTrue(all(len(x)==3 for x in public.values()))
        self.assertIsNone(rank(["ABC","BCA","CAB"])["winner"])
        self.assertEqual(rank(["ABC","BAC","ACB"])["winner"],"A")
        with self.assertRaises(ValueError):
            rank(["ABC","AAC","CAB"])

    def test_calibrate(self):
        score=lambda p:-sum((x-.9)**2 for x in p.values())
        best,log=calibrate(score)
        self.assertEqual(len(log),25)
        self.assertGreater(score(best),log[0][0])
        self.assertTrue(all(.75<=x<=1.25 for _,p in log for x in p.values()))
        with self.assertRaises(ValueError):
            calibrate(lambda p:float("nan"))

    def test_feedback(self):
        a=dict(id="1",format="decision",views=100,held=40,qualified=1,follows=6)
        self.assertEqual(learn([a]),[])
        self.assertEqual(learn([a,dict(a,id="2")]),[((10,.4,60),"decision")])
        with self.assertRaises(ValueError):
            learn([a,a])

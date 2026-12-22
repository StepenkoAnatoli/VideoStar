import os, shutil, unittest
from director import ROOT, brief, film, soundtrack, takes
from director.files import load
from studio import film as v40, render

P = os.path.join(ROOT, "productions")


class Productions(unittest.TestCase):
    """The saved films still fit the tools. Their footage is not in Git, so nothing is cut here."""

    def test_the_trailer(self):
        d = os.path.join(P, "imagine_grok")
        f = load(os.path.join(d, "film.json"))
        self.assertEqual(film.validate(f), [])
        self.assertEqual(brief.validate(load(os.path.join(d, "brief.json"))), [])
        self.assertEqual(soundtrack.validate(load(os.path.join(d, "sound.json"))), [])
        shots, sent = load(os.path.join(d, "shots.json")), load(os.path.join(d, "prompts_as_sent.json"))
        ids = [t["id"] for t in takes.compile_(shots)]
        self.assertEqual(ids, [t["id"] for t in sent["takes"]])
        self.assertEqual(set(ids), {s["take"] for s in f["shots"] if s["kind"] == "clip"})
        self.assertEqual(set(ids), set(load(os.path.join(d, "media", "media.json"))))

    @unittest.skipUnless(shutil.which("node") and os.path.isdir(os.path.join(ROOT, "node_modules", "three")), "needs node and npm ci")
    def test_the_code_made_films(self):
        for name in ("buy_and_train", "make_grok_better"):
            f = load(os.path.join(P, name, "film.json"))
            self.assertEqual(v40.validate(f, ROOT), [])
            for s in f["shots"]:
                self.assertTrue(render.sources(ROOT, s["scene"]))      # every import is there

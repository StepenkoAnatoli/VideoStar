"""The run: every step in order, the two stops, and what the owner reads."""
from __future__ import annotations
import contextlib
import functools
import os
import re
import cv2
import numpy as np
from director.files import digest
from writer import checks, llm, room
from . import board, cut, folder, paint, shoot, sound, story, times, words

FPS = 24
TRIES = 3                                           # how often a picture is painted before the best one is shown as it is
NOT_SHOWN = "what lies in the folder is not what he was shown: run go again, show him what it names, and ask him then"
PICTURES = """You look at the paintings of a short film before the owner does. The picture {sheet} shows them, each with its number.

THE PEOPLE
{people}

WHAT EACH PAINTING SHOULD SHOW
{pictures}

Compare each painting with its words. Count: people, heads, arms, fingers, swords and whatever the words give a number. A fault is something a viewer would notice: too many or too few people, somebody who should not be there, a person who looks unlike the others of the same name, a wrong hand, a thing held by nobody or by two, a place that is not the one in the words, a face far away that should be near, letters, something taken literally that was meant as a comparison. Taste is not a fault. Say it as the painter needs it: what is there, and what there should be.
Answer with one JSON object: {{"faults": [{{"picture": number, "what": "one plain sentence"}}]}}, and an empty list if nothing is wrong."""
SEE = """You look at a finished short film before the owner does. The picture {sheet} shows it, two frames a second, with the seconds written on each frame.

THE WORDS, in order
{lines}

WHAT EACH SHOT SHOULD SHOW
{shots}

Look at every frame. A fault is something a viewer would notice: a wrong hand, a face that changes from shot to shot, a different person, clothes or place, words over a face or hard to read, letters painted in the picture, a picture that does not fit its words, a tear or a bend in the picture. Taste is not a fault.
Answer with one JSON object: {{"about": "what the film says, in one sentence, from the frames and the words alone", "faults": [{{"shot": "id", "what": "one plain sentence"}}]}}"""


class ByHand(room.ByHand):
    """V46's questions as files, which hold text only: here a picture is named by its place on the disk and by
    its content, so that an answer about an older picture does not count for a new one."""
    def send(self, req: llm.Request) -> llm.Reply:
        turns = [{**t, "parts": [p if "text" in p else {"text": f"(Open this picture: {p['image']}, version {folder.file_hash(p['image'])[:10]})"} for p in t["parts"]]} for t in req.turns]
        return super().send(llm.Request(req.system, turns, req.want, req.tool, req.max_tokens, req.tag))

    def forget(self, tag: str) -> None:
        """The answers to this question were of no use: put them aside, so that it is asked afresh."""
        name = re.sub(r"[^a-z0-9]+", "-", tag.lower()).strip("-")
        for n in os.listdir(self.folder) if os.path.isdir(self.folder) else []:
            if re.fullmatch(re.escape(name) + r"-[0-9a-f]{6}\.(json|txt)", n):
                os.replace(os.path.join(self.folder, n), os.path.join(self.folder, n + ".no-use"))


class Maker:
    def __init__(self, path: str, tools, brain=None, eyes=None, tell=print, size: tuple[int, int] = (1080, 1920), meter: llm.Meter | None = None):
        self.f, self.tools, self.tell, self.size = folder.Folder(path), tools, tell, size
        self.brain = brain or ByHand(self.f.at("ask"), "by hand")
        self.eyes = eyes or ByHand(self.f.at("ask-somebody-else"), "somebody else, by hand")
        self.meter = meter or llm.Meter(self.f.at("calls.jsonl"))

    # ---- the beginning
    def new(self, request: str = "", script: str = "", subject: dict | None = None, seconds: float = 25, asks: dict | None = None) -> None:
        if self.f.has("film.json"):
            raise ValueError("there is already a film in this folder")
        if bool(request.strip()) == bool(script.strip()):
            raise ValueError("give a sentence or a script, one of the two")
        lines = board.lines_of(script) if script.strip() else None      # a script that cannot be read leaves the folder free
        self._letters(lines or [])
        for left in ("lines.json", "asks.json"):        # from a start that was killed before there was a film
            if self.f.has(left):
                os.unlink(self.f.at(left))
        if lines:
            self.f.write("lines.json", lines)
        if asks:
            self.f.write("asks.json", asks)
        self.f.write("film.json", {"request": request.strip(), "subject": subject or {}, "seconds": seconds, "says": (subject or {}).get("say_as", {}), "by": "owner" if script.strip() else "writer"})       # last: with it, there is a film

    def _letters(self, lines: list[dict]) -> None:
        """Everything said or shown is written on the film: a letter the font lacks would be a box, and a long line too small.
        And a voice reads 3/4 or No. 5 as it happens: such a line is to be written in words."""
        for x in lines:
            if "say" in x and (signs := checks.doubtful(x["say"])):
                raise ValueError(f"a voice can only guess how to read {', '.join(signs)} in this line: {x['say']} Write it in words, as it is to be said (three quarters, the third of April, number five, nine to five), and a telephone number after the word: Call 555-1234")
            if "see" not in x and (gone := words.missing(board.words(x))):
                raise ValueError(f"the font has no letter {' '.join(gone)} for this line: {board.words(x)}. Write it without")
            if "show" in x and words.fit(x["show"], *self.size, words.LINE, False)[0] < words.LEAST * self.size[1]:
                raise ValueError(f"this is too long to be read on the screen: {x['show']}. Make it two lines, or let somebody say it")

    @functools.cached_property
    def film(self) -> dict:
        if not self.f.has("film.json"):
            raise folder.Trouble("There is no film in this folder yet.")
        return self.f.read("film.json")

    @contextlib.contextmanager
    def _afresh(self):
        """Answers of no use, given by hand, would be read again at every go."""
        try:
            yield
        except llm.GaveUp as e:
            for who in (self.brain, self.eyes):
                if isinstance(who, ByHand):
                    who.forget(e.tag)
            e.args = (f"{e}\nRun go again: it is asked afresh.",)
            raise

    def _ask(self, who, tag: str, text: str, check, pictures=()) -> dict:
        path, key = f"asked/{tag}.json", digest([text.replace(self.f.path, ""), [folder.file_hash(p) for p in pictures], who.name, getattr(who, "base_url", "")])      # the folder may be moved
        if self.f.has(path) and self.f.read(path)["asked"] == key and not llm.faults(self.f.read(path)["answer"], check):
            return self.f.read(path)["answer"]
        with self._afresh():
            a = llm.ask_json(who, self.meter, llm.Request("You are careful and concrete. You answer with one JSON object and nothing else.", [{"role": "user", "parts": [{"text": text}, *({"image": p} for p in pictures)]}],
                                                          "json", None, 6000, tag), check)
        self.f.write(path, {"asked": key, "answer": a})
        return a

    # ---- words
    def words(self) -> list[dict]:
        if self.f.has("lines.json"):
            return self.f.read("lines.json")
        if self.f.has("question.json") and len(self._answers()) > self.f.read("question.json")["before"]:
            os.unlink(self.f.at("question.json"))       # he answered, and the writer goes on with it
        if not self.film["subject"].get("name"):
            return self._stories()
        try:
            with self._afresh():
                out = room.Room(self.f.at("room"), self.film["request"], self.film["subject"], self.brain, self.eyes, self.film["seconds"]).run()
        except room.Question as e:
            self.f.write("question.json", {"question": e.question, "before": len(self._answers())})      # how many he answered before this one: that says which it is
            raise folder.Stop(f"The writer needs to know something only he can say: {e.question}\nWrite down what he says with: python -m maker answer FOLDER \"his words\"") from None
        scripts = [o["script"] for o in out]
        self.f.do("words", scripts, ["room/page.html", *(f"room/script-{i}.json" for i in range(1, len(scripts) + 1))], lambda: None)       # the page he is shown
        said = next((a for a in reversed(self.f.answers()) if a["what"] == "words" and a["shown"] == digest(scripts)), None)
        if not said:
            raise folder.Stop("Three scripts are ready: " + "; ".join(f"{i}. {s['title']}" for i, s in enumerate(scripts, 1)) + f".\nPage to show him: {self.f.at('room', 'page.html')}\nHe answers with a number. If none is right: start a new film, with what he said under \"rejected\" in the subject file.")
        lines = board.lines_from(scripts[said["choice"] - 1])
        self.f.write("lines.json", lines)
        return lines

    def _stories(self) -> list[dict]:
        """A film that sells nothing: three stories, and he chooses one."""
        back, stories = story.Room(self.film["request"], self.film["seconds"], lambda who, *a: self._ask(getattr(self, who), *a), self._letters).run()
        self.f.do("words", [back, stories], ["room/page.html", *(f"room/script-{i}.json" for i in (1, 2, 3))], lambda: story.save(self.f.at("room"), back, stories, folder.publish))
        said = next((a for a in reversed(self.f.answers()) if a["what"] == "words" and a["shown"] == digest(stories)), None)
        if not said:
            raise folder.Stop(f"I understood: {back}\nThree stories are ready: " + " ".join(f"{i}. {s['title']}: {s['idea']}" for i, s in enumerate(stories, 1)) + f"\nPage to show him: {self.f.at('room', 'page.html')}\nHe answers with a number. If none is right: start a new film, with what he said in the sentence.")
        lines = board.lines_of(stories[said["choice"] - 1]["text"])
        self.f.write("lines.json", lines)
        return lines

    def _answers(self) -> list:
        old = self.film["subject"].get("answers") or []
        return old if isinstance(old, list) else [old]

    def answer(self, said: str) -> None:
        """What he said to the writer's last question, kept with the question. Given again, it is the answer to that
        same question, until the writer goes on: it takes the place of the first. The same words to another question
        are another answer."""
        if not said.strip():
            raise ValueError("his own words are needed")
        with self.f.alone():
            if self.f.has("lines.json") or not self.f.has("question.json"):
                raise ValueError("the writer has not asked anything")
            q, film = self.f.read("question.json"), self.film
            film["subject"]["answers"] = [*self._answers()[:q["before"]], {"question": q["question"], "he said": said.strip()}]
            self.f.write("film.json", film)
            self.__dict__.pop("film", None)

    def yes(self, said: str, choice: int | None = None) -> str:
        """Write down his yes to what he was last shown. It counts for exactly that and nothing later, and it is
        refused when what lies in the folder is not what was made for him to see."""
        with self.f.alone():
            return self._yes(said, choice)

    def _yes(self, said: str, choice: int | None) -> str:
        if not self.f.has("lines.json"):
            scripts = [self.f.read("room", f"script-{i}.json") for i in (1, 2, 3) if self.f.has("room", f"script-{i}.json")]
            if not scripts:
                raise ValueError("he has not been shown any words yet")
            if not self.f.intact("words"):
                raise ValueError(NOT_SHOWN)
            if not choice or not 1 <= choice <= len(scripts):
                raise ValueError("which script does he want: 1, 2 or 3?")
            chosen = scripts[choice - 1]
            self._letters(board.lines_of(chosen["text"]) if "text" in chosen else board.lines_from(chosen))
            self.f.answer("words", scripts, said, choice=choice)
            return "words"
        if choice is not None:
            raise ValueError("the script is chosen already: a number is no yes to the pictures")
        if not self.f.state.get("sheet"):
            raise ValueError("he has not been shown the pictures yet")
        lines, b = self.f.read("lines.json"), self.f.read("board.json")["board"]
        if self._wishes() or not self.f.done("sheet", self._on_sheet(b, lines)):
            raise ValueError(NOT_SHOWN)
        self.f.answer("pictures", self._shown(), said)
        return "pictures"

    def _shown(self) -> dict:
        return self.f.hashes("sheet")

    # ---- the shot list
    def about(self) -> str:
        s, r = self.film["subject"], self.film["request"]
        return "\n".join(x for x in (r and f"He asked for: {r}", s.get("name") and f"{s['name']}: {s.get('one_line', '')} For {s.get('for_whom', '')}", "The script is the owner's own: every line stays as it is." if self.film["by"] == "owner" else "") if x) or "The script says it."

    def board(self, lines: list[dict]) -> dict:
        old = self.f.read("board.json") if self.f.has("board.json") else {}
        if old.get("lines") != digest(lines) or not board.faults(old["board"], lines) and times.crowded(old["board"], lines, *self.size):       # a list of an older version may hold too much
            b = self._ask(self.brain, "shots", board.ask(lines, self.about(), self.film["seconds"]), lambda a: board.faults(a, lines) or [*board.style(a, lines), *board.reused(a).values(), *times.crowded(a, lines, *self.size)])
            self.f.write("board.json", {"lines": digest(lines), "board": b})
        b = self.f.read("board.json")["board"]
        bad = (board.faults(b, lines) or times.crowded(b, lines, *self.size)) + [f"the font has no letter {c!r}" for c in words.missing("".join(board.words(x) for x in lines if "see" not in x))]
        if bad:
            raise folder.Trouble("The shot list cannot be used:\n- " + "\n- ".join(bad))
        return b

    def change(self, n: int, said: str) -> str:
        """He wants picture n changed: a new description, a new painting. Everything else stays."""
        with self.f.alone():
            return self._change(n, said)

    def _change(self, n: int, said: str) -> str:
        lines = self.words()
        b = self.board(lines)
        painted = [s for s in b["shots"] if s.get("same_as") is None]
        if not 1 <= n <= len(painted) or not said.strip():
            raise ValueError(f"give a number from 1 to {len(painted)} and what is wrong")
        self._seen(b)
        s, wishes = painted[n - 1], self._wishes()
        self._his_own(n, s)
        self._wish(wishes, s, said.strip(), digest(lines))
        self.f.write("wishes.json", wishes)             # first of all, and kept until it is done, whatever happens now
        self._mends({s["id"]: 0}, digest(lines))
        self.f.retire()
        self._grant(b, lines)
        return s["id"]

    def _seen(self, b: dict) -> None:
        """A number of his means a picture on the sheet he was shown. "shown" in board.json is the digest of the list that
        sheet was made for; it goes along with a change he asked for himself, and with nothing else."""
        if self.f.read("board.json").get("shown") != digest(b) or not self.f.intact("sheet"):
            raise ValueError("he has not been shown these pictures yet: run go again, and show him")

    def _his_own(self, n: int, s: dict) -> None:
        if self.f.has("pictures", f"given-{s['id']}.png"):
            raise ValueError(f"picture {n} is his own, and is not painted: put another one in the place of {self.f.at('pictures', 'given-' + s['id'] + '.png')}, or take it away and it will be")

    @staticmethod
    def _shot(w: dict, b: dict, of: str) -> dict | None:
        """The shot a wish is for. A new shot list may use the same name for another picture."""
        return next((x for x in b["shots"] if x["id"] == w["shot"] and x.get("same_as") is None and w.get("of", of) == of), None)

    def _wish(self, wishes: list[dict], s: dict, said: str, of: str, **more) -> None:
        """Add what he wants to the wishes for this shot. One that was just done and not yet crossed off is not added to:
        the same words again are that one, and other words are a new wish. of: the digest of the lines the list is for."""
        seed, there = int(s.get("seed", 1)), [w for w in wishes if w["shot"] == s["id"] and w.get("of", of) == of]
        if any(w["seed"] <= seed and w.get("last") == said for w in there):
            return
        old = next((w for w in there if w["seed"] > seed), None)
        if old:
            if old.get("last") != said:                             # the same again, before it was painted, is the same wish
                old["said"], old["last"] = old["said"] + "\n" + said, said
                if not more:
                    old.pop("mend", None)
        else:
            wishes[:] = [w for w in wishes if w not in there] + [{"shot": s["id"], "said": said, "last": said, "seed": seed + 1, "of": of, **more}]

    def wish(self, shot: str, n: int | None, said: str) -> str:
        """A wish for a picture the shot list no longer has: he says which picture it is for now. With n None he takes a
        change back: what is still waiting for this picture, all of it, or else the last one of this picture, which is then painted as it was.
        Returns the wish in his words."""
        with self.f.alone():
            lines = self.words()
            b, wishes, of = self.board(lines), self._wishes(), digest(lines)
            painted = [s for s in b["shots"] if s.get("same_as") is None]
            w = next((w for w in wishes if w["shot"] == shot and (n is None or self._shot(w, b, of) is None)), None)
            old, s = self._before().get(shot), next((x for x in b["shots"] if x["id"] == shot), None)
            if w is None and n is None and s and old and old["of"] == of:
                last = next((a for a in reversed(self.f.answers()[old.get("answers", 0):]) if a["what"] == "wish " + shot), {})          # since that change was done
                was = old.get("said", "his last change")
                if last.get("words") == said.strip() and last["shown"] != digest([old, n]):       # the same command once more
                    raise ValueError(f"that was taken back already. To take back the change before it too ({was}), say so in other words")
                uses = old.get("uses", {x["id"]: {"angle": old["was"]["angle"]} for x in b["shots"] if x.get("same_as") == s["id"] and x["angle"] == s["angle"]})       # a change from before the others went along
                bad = board.faults(board.changed(b, s, {**WHOLE, **old["was"]}, uses), lines)
                if bad:
                    raise ValueError(f"this change cannot be taken back alone ({was}): " + "; ".join(bad) + ". Take back the change of the other picture first, or ask for a new one")
                self.f.answer("wish " + shot, [old, n], said)
                self._redraw(b, lines, s, {**WHOLE, **old["was"]}, uses)
                self.f.write("before.json", {k: v for k, v in self._before().items() if k != shot})
                self.f.retire()
                return was
            if w is None:
                raise ValueError(f"no wish is waiting for a picture called {shot}, and no change of it to take back")
            if n is not None and not 1 <= n <= len(painted):
                raise ValueError(f"give a number from 1 to {len(painted)}, or none")
            if n is not None:
                self._seen(b)
                self._his_own(n, painted[n - 1])
            self.f.answer("wish " + shot, [w, n], said)
            wishes.remove(w)
            if n is not None:
                self._wish(wishes, painted[n - 1], w["said"] + "\n" + said.strip(), of)
            self.f.write("wishes.json", wishes)
            self.f.retire()
            return w["said"]

    def _wishes(self) -> list[dict]:
        return self.f.read("wishes.json") if self.f.has("wishes.json") else []

    def _grant(self, b: dict, lines: list[dict]) -> list[dict]:
        """Every change he asked for and has not got yet: a new description, and with it a new painting. Returns the
        wishes for a picture that is gone: they wait for his word."""
        gone = []
        for w in self._wishes():
            s = self._shot(w, b, digest(lines))
            if s is None:
                gone.append(w)
                continue
            if int(s.get("seed", 1)) < w["seed"] and not self._given(s["id"]):       # a picture he gave himself since is what he wanted
                self._describe(b, lines, s, w)
            self.f.write("wishes.json", [x for x in self._wishes() if x != w])
        return gone

    def _describe(self, b: dict, lines: list[dict], s: dict, w: dict) -> None:
        def check(a):
            small = [] if a.get("edit") is None else ["edit is one short order in words, or is left out"] if not isinstance(a["edit"], str) or not a["edit"].strip() else \
                ['with "edit" the size, the angle and the light stay as they are: leave edit out, or change none of them'] if any(a.get(k) != s[k] for k in ("size", "angle", "light")) else []
            return small + [f"{k} must be one of the allowed words" for k, ok in (("size", board.SIZES), ("angle", board.ANGLES), ("light", board.LIGHTS)) if a.get(k) not in tuple(ok)] + \
                ([] if isinstance(a.get("picture"), str) and len(board.tokens(a["picture"])) >= 8 else ["picture must be one or two full sentences"]) or \
                board.faults(board.changed(b, s, {k: a[k] for k in ("picture", "size", "angle", "light")}), lines)
        try:
            a = self._ask(self.brain, f"change-{s['id']}-{w['seed']}", board.ask_change(s, w["said"], b), check)
        except llm.GaveUp as e:
            e.args = (f"{e}\nIf he takes the change back: python -m maker wish FOLDER {s['id']} none \"his words\"",)
            raise
        now, kept = f"pictures/{s['id']}.png", f"refs/was-{s['id']}-{w['seed']}.png"
        small = bool(a.get("edit")) and self.f.has(now)
        if small:
            self.f.copy(self.f.at(now), kept)
        if not w.get("mend"):                           # a mending is no change of his: taken back, his change takes the mending of it with it
            self.f.write("before.json", {**self._before(), s["id"]: {"of": digest(lines), "said": w["said"], "answers": len(self.f.answers()), "was": {k: s.get(k) for k in LOOK},
                                                                           "uses": {x["id"]: {k: x[k] for k in ("size", "angle", "light")} for x in b["shots"] if x.get("same_as") == s["id"]}}})       # he may take it back
        self._redraw(b, lines, s, {**{k: a[k] for k in ("picture", "size", "angle", "light")}, "seed": w["seed"], "from": kept if small else None, "edit": a["edit"].strip() if small else None})

    def _before(self) -> dict:
        return self.f.read("before.json") if self.f.has("before.json") else {}

    def _redraw(self, b: dict, lines: list[dict], s: dict, new: dict, uses: dict | None = None) -> None:
        """Another description of a shot. The list stays the one he was shown, for he asked for this himself."""
        seen = self.f.read("board.json").get("shown") == digest(b)
        for x, y in zip(b["shots"], board.changed(b, s, new, uses)["shots"]):
            x.clear()
            x.update(y)
        self.f.write("board.json", {"lines": digest(lines), "board": b, **({"shown": digest(b)} if seen else {})})

    # ---- pictures
    def _took(self, kind: str, least: float) -> float:
        got = [v["took_s"] for k, v in self.f.state.items() if k.startswith(kind + ":")]
        return max(least, float(np.median(got))) if got else least

    def _paint(self, step: str, job: dict, shot: dict | None) -> bool:
        """One painting, tried again with another seed when code sees that it is wrong."""
        name = os.path.relpath(job["out"], self.f.path)
        made_from = {k: job[k] for k in ("prompt", "w", "h", "seed", "steps")} | {"refs": [folder.file_hash(r) for r in job["refs"]]}

        def work():
            best = None
            self.tools.rest()
            for k in range(TRIES):
                self.tools.paint([{**job, "seed": job["seed"] + 100 * k}])
                img = cv2.imread(job["out"])
                bad = paint.look(img, shot)
                if best is None or paint.bad(bad) < paint.bad(best[1]):
                    best = (img, bad, k)
                if not bad:
                    break
                self.tell(f"This one came out wrong ({bad[0]}). I paint it again.")
            if paint.bad(best[1]) == 2:
                raise folder.Trouble(f"The painter failed {TRIES} times on one picture: {best[1][0]}. The other pictures are safe.")
            paint.keep(job["out"], best[0])
            return "; ".join(best[1])
        return self.f.do(step, made_from, [name], work)

    def _given(self, name: str) -> bool:
        """Whether he gave this picture himself."""
        path = self.f.at("pictures", f"given-{name}.png")
        if not os.path.isfile(path):
            return False
        if cv2.imread(path) is None:
            raise folder.Trouble(f"I cannot open his picture {path}. Save it as a real PNG or JPEG picture under the same name, and run go again.")
        return True

    def _figure(self, person: str) -> tuple[np.ndarray, np.ndarray]:
        """A person's first picture and their cut-out in it."""
        png, know = f"pictures/person-{person}.png", f"refs/cut-{person}.png"
        self.f.do("figure:" + person, folder.file_hash(self.f.at(png)), [know], lambda: paint.keep(self.f.at(know), (np.clip(self.tools.cut(cv2.imread(self.f.at(png))), 0, 1) * 255).astype(np.uint8)))
        return cv2.imread(self.f.at(png)), cv2.imread(self.f.at(know), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255

    def _refs(self, s: dict) -> list[str]:
        """What a shot is painted from: the person's first picture, or the part of it that is as near as the shot, or
        two people side by side, or for a small change the painting that is changed."""
        if self._given(s["id"]):
            return []
        if s.get("from"):
            if not self.f.has(s["from"]):
                raise folder.Trouble(f"The painting that {s['id']} is changed from is gone: {s['from']}. Take the change back: python -m maker wish FOLDER {s['id']} none \"his words\"")
            return [self.f.at(s["from"])]
        whole = [f"pictures/person-{p}.png" for p in s["who"][:2]]
        if len(whole) == 2:
            name = f"refs/two-{'+'.join(s['who'][:2])}.png"
            self.f.do("two:" + name, [folder.file_hash(self.f.at(x)) for x in whole], [name], lambda: paint.keep(self.f.at(name), paint.side_by_side([self._figure(p) for p in s["who"][:2]])))
            return [self.f.at(name)]
        if not whole or s["size"] not in paint.PART or s["angle"] == "behind":
            return [self.f.at(x) for x in whole]
        img, figure = self._figure(s["who"][0])
        part = paint.near(figure, s["size"], s["angle"], next(iter(shoot.faces(img)), None))
        if part is None:
            return [self.f.at(x) for x in whole]
        x0, y0, x1, y1 = part
        name = f"refs/{s['size']}-{s['who'][0]}.png"
        self.f.do("near:" + name, [folder.file_hash(self.f.at(whole[0])), part], [name], lambda: paint.keep(self.f.at(name), cv2.resize(img[y0:y1, x0:x1], (paint.W, paint.H), interpolation=cv2.INTER_CUBIC)))
        return [self.f.at(name)]

    def pictures(self, b: dict) -> list[dict]:
        used = list(dict.fromkeys(p for s in b["shots"] if s.get("same_as") is None and not self._given(s["id"]) for p in s["who"][:2]))       # only for what is painted
        first = [{"id": p, "out": self.f.at("pictures", f"person-{p}.png"), "prompt": board.portrait(b, p), "w": paint.W, "h": paint.H, "seed": 1, "steps": 4, "refs": []} for p in used]
        for j in first:
            if self._given(j["id"]):
                self.f.copy(self.f.at("pictures", f"given-{j['id']}.png"), f"pictures/person-{j['id']}.png")            # his own picture of the person
            else:
                self._paint("person:" + j["id"], j, None)
        js = paint.jobs(b, lambda s: self.f.at("pictures", f"{s}.png"), self._refs)
        for i, j in enumerate(js, 1):
            given = self.f.at("pictures", f"given-{j['id']}.png")
            if self._given(j["id"]):
                self.f.do("picture:" + j["id"], {"given": folder.file_hash(given)}, [f"pictures/{j['id']}.png"], lambda: self.f.copy(given, f"pictures/{j['id']}.png"))
            elif self._paint("picture:" + j["id"], j, board.shot_of(b, j["id"])):
                left = (len(js) - i) * self._took("picture", 60) / 60
                self.tell(f"{i} of {len(js)} pictures are done." + (f" About {left:.0f} minutes to go." if left >= 1 else ""))
        return js

    def _items(self, b: dict, lines: list[dict]) -> list[tuple[str, str, list[str]]]:
        """What is on the sheet: each painting with its number and its words."""
        by_id, out = {x["id"]: x for x in lines}, []
        for i, p in enumerate((s for s in b["shots"] if s.get("same_as") is None), 1):
            shots = [s for s in b["shots"] if board.painting(b, s)["id"] == p["id"]]
            out.append((str(i), self.f.at("pictures", f"{p['id']}.png"), [("“" + board.words(by_id[x]) + "”") if "say" in by_id[x] else board.words(by_id[x]) for s in shots for x in s["lines"] if "see" not in by_id[x]]))
        return out

    def _on_sheet(self, b: dict, lines: list[dict]) -> list:
        """What the sheet is made from: the shot list too, because after a change the old paintings still lie there."""
        return [b, [[t, os.path.isfile(p) and folder.file_hash(p), w] for t, p, w in self._items(b, lines)]]

    def _sheet(self, b: dict, lines: list[dict]) -> None:
        items = self._items(b, lines)
        self.f.do("sheet", self._on_sheet(b, lines), ["pictures.jpg"], lambda: paint.sheet([(t, cv2.imread(p), w) for t, p, w in items], self.f.at("pictures.jpg")))

    def _mends(self, new: dict, of: str) -> dict:
        """How often each picture was painted again for what somebody saw in it."""
        old = self.f.read("mended.json") if self.f.has("mended.json") else {}
        now = {**(old["times"] if old.get("of") == of else {}), **new}
        if new:
            self.f.write("mended.json", {"of": of, "times": now})
        return now

    def _looked(self, b: dict, lines: list[dict]) -> list[dict]:
        """Somebody else looks at the paintings before the owner does: code cannot count kings."""
        if self.f.yes("pictures", self._shown()):
            return []
        painted = [s for s in b["shots"] if s.get("same_as") is None]
        text = PICTURES.format(sheet=self.f.at("pictures.jpg"), people="\n".join(f"- {k}: {v}" for k, v in b["people"].items()) or "- nobody by name", pictures="\n".join(
            f"{i}. {s['picture'].strip().rstrip('.')}. Place: {s.get('where') or b['place']}. By name: {', '.join(s['who']) or 'nobody'}" for i, s in enumerate(painted, 1)))
        return self._ask(self.eyes, "pictures", text, lambda a: [] if isinstance(a.get("faults"), list) and all(isinstance(x, dict) and type(x.get("picture")) is int and 1 <= x["picture"] <= len(painted) and isinstance(x.get("what"), str) and x["what"].strip() for x in a["faults"])
                         else [f'"faults" is a list of {{"picture", "what"}}, picture a number from 1 to {len(painted)}'], [self.f.at("pictures.jpg")])["faults"]

    def _mend(self, b: dict, lines: list[dict], faults: list[dict]) -> bool:
        """Describe anew what somebody found wrong, so that it is painted again. False: there is nothing (more) to be done."""
        painted, of, wishes, found = [s for s in b["shots"] if s.get("same_as") is None], digest(lines), self._wishes(), {}
        for x in faults:
            found.setdefault(painted[x["picture"] - 1]["id"], []).append(x["what"].strip())
        times_ = self._mends({}, of)
        todo = [s for s in painted if s["id"] in found and not self._given(s["id"]) and times_.get(s["id"], 0) < MENDS]
        for s in todo:
            self._wish(wishes, s, "\n".join(found[s["id"]]), of, mend=True)
        if todo:
            self._mends({s["id"]: times_.get(s["id"], 0) + 1 for s in todo}, of)
            self.f.write("wishes.json", wishes)
            self.tell("Somebody looked at the pictures. I paint again: " + ", ".join(str(painted.index(s) + 1) for s in todo) + ".")
            self._grant(b, lines)
        return bool(todo)

    def show(self, b: dict, lines: list[dict], js: list[dict], gone: list[dict], faults: list[dict]) -> None:
        self._sheet(b, lines)
        if self.f.read("board.json").get("shown") != digest(b):
            self.f.write("board.json", {"lines": digest(lines), "board": b, "shown": digest(b)})
        if gone:
            raise folder.Stop("He wanted a picture changed that the shot list no longer has:\n" + "\n".join(f"- {w['shot']}: {w['said']}" for w in gone)
                              + "\nAsk him which picture it is for now, or whether it is still needed: python -m maker wish FOLDER " + gone[0]["shot"] + f" NUMBER-or-none \"his words\"\nPicture to show him: {self.f.at('pictures.jpg')}")
        if not self.f.yes("pictures", self._shown()):
            notes = [f"{i}: {self.f.state['picture:' + j['id']].get('note')}" for i, j in enumerate(js, 1) if self.f.state["picture:" + j["id"]].get("note")] + [f"{x['picture']}: {x['what'].strip()}" for x in faults]
            raise folder.Stop(f"{len(js)} pictures are ready.\nPicture to show him: {self.f.at('pictures.jpg')}\nHe answers yes, or a number and what is wrong." + ("\nLook at these yourself first: " + "; ".join(notes) if notes else ""))

    # ---- the film
    def names(self) -> list[str]:
        """Names a recogniser has never met, so it cannot be asked to spell them."""
        return list(dict.fromkeys([*self.film["says"], *([self.film["subject"]["name"]] if self.film["subject"].get("name") else [])]))

    def voices(self, b: dict, lines: list[dict]) -> dict[str, float]:
        said, says, names = {}, self.film["says"], self.names()
        for x in lines:
            if "say" in x:
                name = f"voice/{x['id']}.wav"
                made = self.f.do("voice:" + x["id"], [x, sound.CAST[sound.role(b, x["by"])], says, sound.TAKES] + [a for a in [sound.aloud(x["say"])] if a != x["say"]], [name], lambda: sound.speak(x, b, says, names, self.tools, self.f.at(name)))
                if made and (signs := checks.doubtful(x["say"])):          # from before new refused such a line
                    self.tell(f"I can only guess how to say {', '.join(signs)} in {x['id']}: {x['say']} Listen to {self.f.at(name)}, and if it is wrong start a new film with that line in words.")
                a = sound.sound.read(self.f.at(name))
                said[x["id"]] = round(len(a) / sound.SR, 3)
        return said

    def painting(self, sid: str) -> tuple:
        """A painting ready for the camera; its cut-out and distances are kept with its content, never with its name."""
        png, know = f"pictures/{sid}.png", f"pictures/{sid}.know.npz"
        h = folder.file_hash(self.f.at(png))
        self.f.do("know:" + sid, h, [know], lambda: np.savez_compressed(self.f.at(know), **shoot.prepare(cv2.imread(self.f.at(png)), self.tools.cut, self.tools.depth)))
        with np.load(self.f.at(know)) as z:
            return h, {k: z[k] for k in z.files}

    def shots(self, t: dict) -> list[str]:
        w, h = self.size
        held: dict[str, shoot.Painting] = {}

        def ready(sid):
            if sid not in held:
                if len(held) > 1:
                    held.pop(next(iter(held)))
                held[sid] = shoot.Painting(cv2.imread(self.f.at("pictures", f"{sid}.png")), self.painting(sid)[1], self.size)
            return held[sid]
        out = []
        for i, s in enumerate(t["shots"], 1):
            key, name = self.painting(s["picture"])[0], f"shots/{s['id']}.mp4"

            def work():
                p = ready(s["picture"])
                full = {**s, "texts": times.lettering(s, w, h, lambda at: shoot.face_boxes(p, s, at))}
                n = cut.encode((shoot.frame(p, full, k / s["fps"], s["frame"] + k, t["frames"]) for k in range(s["frames"])), self.size, s["fps"], self.f.at(name))
                if n != s["frames"]:
                    raise RuntimeError(f"shot {s['id']}: {n} frames, not {s['frames']}")
            if self.f.do("shot:" + s["id"], [{k: v for k, v in s.items() if k != "sounds"}, key, self.size, t["frames"], CAMERA], [name], work):
                self.tell(f"{i} of {len(t['shots'])} shots are filmed.")
            out.append(self.f.at(name))
        return out

    def make(self, b: dict, lines: list[dict]) -> str:
        said = self.voices(b, lines)
        t = times.make(b, lines, said, FPS)
        self.f.write("times.json", t)
        cues, names = times.music(t["shots"]), self.names()
        voice = lambda i: self.f.at("voice", f"{i}.wav")
        parts = [f"sound/stems/{k}.wav" for k in ("voice", "music", "ambience", "effects")]
        from_ = [t["spoken"], cues, t["seconds"], *[[s["start"], s["sounds"]] for s in t["shots"] if s.get("sounds")], [folder.file_hash(voice(x["id"])) for x in t["spoken"]]]
        if self.f.do("sound", from_, ["sound/master.wav", *parts], lambda: sound.make(t, cues, voice, self.f.at("sound", "master.wav"), self.f.at("sound", "stems")) and None):
            self.tell("The voices and the music are done.")
        files = self.shots(t)
        rough = "film (not checked).mp4"
        joined = [[folder.file_hash(x) for x in files], self.f.hashes("sound")["sound/master.wav"]]
        self.f.do("join", joined, [rough], lambda: cut.join(files, self.f.at("sound", "master.wav"), self.f.at(rough)))
        h = self.f.hashes("join")[rough]

        fine = [x["id"] for x in t["spoken"] if self.f.yes("heard " + x["id"], self._sounds(x["id"]))]

        def check():
            lost = sound.listen(t, voice, self.f.at("sound", "master.wav"), lambda x: self.tools.hear(x), names, fine, to_ipa=lambda x: self.tools.to_ipa(x))          # the ear is loaded when there is something to hear
            self.f.write("checks.json", cut.measure(self.f.at(rough), t, lost))
            cut.contact(self.f.at(rough), self.f.at("frames.jpg"))
        self.f.do("checks", [h, t["spoken"], fine, EARS], ["checks.json", "frames.jpg"], check)
        got = self.f.read("checks.json")
        if got["faults"]:
            more = "\nListen to it. If a line is clear to you: python -m maker heard FOLDER LINE \"who listened\"" if any("I hear" in x for x in got["faults"]) else ""
            raise folder.Trouble("The film is made, but it is not good enough to send:\n- " + "\n- ".join(got["faults"]) + more)
        by_id = {x["id"]: x for x in lines}
        text = SEE.format(sheet=self.f.at("frames.jpg"), lines="\n".join(f"- {board.words(x)}" for x in lines if "see" not in x),
                          shots="\n".join(f"- {s['id']}, {s['start']:.1f} to {s['start'] + s['seconds']:.1f} s: {board.painting(b, board.shot_of(b, s['id']))['picture']}" for s in t["shots"]))
        if got["notes"]:
            text += "\n\nMEASURED, and worth a look: " + "; ".join(got["notes"]) + "."
        for again in self._looks(h):
            text += f"\n\nSomebody looked before you and found: {again['found']}. That was checked, and it is not so: {again['why']}. Look for yourself."
        ids = [s["id"] for s in t["shots"]]
        seen = self._ask(self.eyes, "look", text, lambda a: [] if isinstance(a.get("about"), str) and isinstance(a.get("faults"), list) and all(isinstance(x, dict) and x.get("shot") in ids and x.get("what") for x in a["faults"])
                         else [f'"about" is a sentence and "faults" a list of {{"shot", "what"}}, shot one of {", ".join(ids)}'], [self.f.at("frames.jpg")])
        if seen["faults"]:
            self.f.write("found.json", {"film": h, "faults": seen["faults"], "before": len(self._looks(h))})      # how many were answered before this one
            raise folder.Trouble("Somebody looked at the film and found:\n- " + "\n- ".join(f"{x['shot']}: {x['what']}" for x in seen["faults"]) + "\nIf that is not so: python -m maker look FOLDER \"why\", and it is looked at again")
        if self.f.has("found.json"):
            os.unlink(self.f.at("found.json"))          # looked at, and nothing is wrong: there is no fault left to answer
        self.f.do("film", [h, seen], [folder.FILM], lambda: self.f.copy(self.f.at(rough), folder.FILM))
        return self.f.at(folder.FILM)

    def _sounds(self, line: str) -> dict:
        return {n: folder.file_hash(self.f.at(n)) for n in (f"voice/{line}.wav", "sound/master.wav")}

    def heard(self, line: str, who: str) -> None:
        """Somebody listened to a line a recogniser did not understand, and it is clear. It counts for this sound only."""
        with self.f.alone():
            spoken = [x["id"] for x in self.f.read("times.json")["spoken"]] if self.f.has("times.json") and self.f.has("sound/master.wav") else []
            if line not in spoken:
                raise ValueError(f"{line} is not a spoken line of this film" + (f": {', '.join(spoken)}" if spoken else ", nothing is spoken yet"))
            self.f.answer("heard " + line, self._sounds(line), who)

    def _looks(self, film: str) -> list[dict]:
        return [x for x in (self.f.read("looks.json") if self.f.has("looks.json") else []) if x["film"] == film]

    def look(self, why: str) -> None:
        """The last look named a fault that is none: it is looked at again, with what was found and why it is not so."""
        if not why.strip():
            raise ValueError("say why it is not so")
        with self.f.alone():
            film = self.f.state.get("join", {}).get("files", {}).get("film (not checked).mp4")
            last = self.f.read("found.json") if self.f.has("found.json") else {}
            if not film or last.get("film") != film:        # what was found in another film says nothing about this one
                raise ValueError("nobody found a fault in this film")
            found = last["faults"]
            others = [x for x in (self.f.read("looks.json") if self.f.has("looks.json") else []) if x["film"] != film]
            new = {"film": film, "found": "; ".join(f"{x['shot']}: {x['what']}" for x in found), "why": why.strip()}
            self.f.write("looks.json", [*others, *self._looks(film)[:last["before"]], new])       # given again, it takes the place of the first

    def go(self) -> str:
        """Go on from wherever it stopped. Returns the film's path, or raises Stop, Trouble or the writer's Waiting."""
        with self.f.alone():
            try:
                return self._go()
            except BaseException:                   # whatever stopped it: a film from before is not the film of what is here now
                self.f.retire()
                raise

    def _go(self) -> str:
        lines = self.words()
        b = self.board(lines)
        gone = self._grant(b, lines)
        while True:
            js = self.pictures(b)
            self._sheet(b, lines)
            faults = [] if gone else self._looked(b, lines)
            if not self._mend(b, lines, faults):
                break
        self.show(b, lines, js, gone, faults)
        path = self.make(b, lines)
        c = self.f.read("checks.json")
        self.tell(f"Your film is ready: {c['seconds']:.0f} seconds, {c['megabytes']:g} MB.")
        return path


def _code() -> str:
    """The digest of the camera's and the titles' own code: a better camera films every shot again."""
    return digest([folder.file_hash(m.__file__) for m in (shoot, words, times)] + [cut.QUALITY])


LOOK = ("picture", "size", "angle", "light", "seed", "from", "edit")           # what a change he asks for may change of a shot
WHOLE = {"from": None, "edit": None}                    # a painting of its own, and not a small change of another
MENDS = 2                                               # how often a picture is painted again for what somebody saw in it, before the owner is asked
CAMERA = _code()
EARS = digest([folder.file_hash(m.__file__) for m in (sound, sound.voice, cut)])          # better checks check every film again

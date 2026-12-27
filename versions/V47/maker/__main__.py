"""python -m maker COMMAND FOLDER ...   (run in versions/V47). FOLDER is the film's own folder, anywhere.

  new FOLDER "a sentence" --subject SUBJECT.json    a film from one sentence: the writer makes three scripts
  new FOLDER --script FILE.txt [--subject ...]      a film from the owner's own script, which is not changed
  go FOLDER                                         go on until the next stop, or to the end
  yes FOLDER "his words" [--choice N]               he said yes to what he was shown (N: the script he chose)
  change FOLDER N "what is wrong"                   picture N is painted again
  wish FOLDER SHOT N|none "his words"               a change he wanted, of a picture that is gone: it is for picture N now; none: he takes a change back
  answer FOLDER "his words"                         his answer to a question of the writer
  heard FOLDER LINE "who listened"                  a spoken line is clear, though the recogniser did not understand it
  look FOLDER "why"                                 the last look named a fault that is none: look again
  status FOLDER                                     what is done
  doctor                                            what is missing on this machine

--brain and --eyes: hand (questions appear as files in FOLDER/ask and FOLDER/ask-somebody-else), or NAME@URL of a
model on this machine that speaks the OpenAI format. The film remembers what it was last given. The eyes must be somebody who did not make the film.

Exit code: 0 done, 1 trouble, 2 wrong command, 3 waiting for the owner or for an answer.
"""
from __future__ import annotations
import argparse
import json
import os
import subprocess
import sys
from writer import llm, room
from . import board, folder, sound, tool, tools


def model(spec: str, p):
    if spec == "hand":
        return None
    name, _, url = spec.partition("@")
    if url.split("//")[-1].split("/")[0].split(":")[0] not in ("localhost", "127.0.0.1"):
        p.error("hand, or NAME@URL of a model on this machine: this tool never spends money")
    return llm.OpenAICompatible(name, url, None, transport=lambda u, h, b: llm.http_post(u, h, b, 1800))


def number(x: str) -> int | None:
    if x != "none" and not x.isdecimal():
        raise argparse.ArgumentTypeError("a picture's number, or none")
    return None if x == "none" else int(x)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m maker", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = {k: sub.add_parser(k) for k in ("new", "go", "yes", "change", "wish", "answer", "heard", "look", "status", "doctor")}
    for k in c:
        if k != "doctor":
            c[k].add_argument("folder")
            c[k].add_argument("--brain")
            c[k].add_argument("--eyes")
    c["new"].add_argument("sentence", nargs="?", default="")
    c["new"].add_argument("--script")
    c["new"].add_argument("--subject")
    c["new"].add_argument("--seconds", type=float, default=25)
    c["yes"].add_argument("words")
    c["yes"].add_argument("--choice", type=int)
    c["change"].add_argument("number", type=int)
    c["change"].add_argument("words")
    c["wish"].add_argument("shot")
    c["wish"].add_argument("number", type=number)
    c["wish"].add_argument("words")
    c["answer"].add_argument("words")
    c["heard"].add_argument("line")
    c["heard"].add_argument("words")
    c["look"].add_argument("words")
    a = p.parse_args(argv)
    if a.cmd == "doctor":
        gone = tools.missing()
        print("Nothing is missing." if not gone else f"Missing (say where they are in {tools.PLACES}):\n- " + "\n- ".join(gone))
        return 1 if gone else 0
    try:
        kept, path = {}, os.path.join(a.folder, "asks.json")
        if a.cmd != "new" and os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                kept = json.load(f)
        brain, eyes = a.brain or kept.get("brain", "hand"), a.eyes or kept.get("eyes", "hand")
        m = tool.Maker(a.folder, tools.Tools(), model(brain, p), model(eyes, p), tell=lambda t: print(t, flush=True))
        if (a.brain or a.eyes) and a.cmd != "new" and m.f.has("film.json"):
            m.f.write("asks.json", {"brain": brain, "eyes": eyes})
        if a.cmd == "new":
            subject = room.subject(a.subject) if a.subject else None
            if a.sentence and not subject:
                p.error("a film from a sentence needs --subject: what the thing is, for whom, and what must not be said (see V46/writer/subjects)")
            script = ""
            if a.script:
                with open(a.script, encoding="utf-8-sig") as f:
                    script = f.read()
            m.new(a.sentence, script, subject, a.seconds, {"brain": brain, "eyes": eyes})
            print("The film folder is ready." + ("\nI read the script like this:\n" + board.told(m.words()) + "".join(f"\n{x['id']} is spoken: {sound.aloud(x['say'])}" for x in m.words() if "say" in x and sound.aloud(x["say"]) != x["say"]) if script else ""))
        elif a.cmd == "yes":
            print(f"Written down: his yes to the {m.yes(a.words, a.choice)}.")
        elif a.cmd == "change":
            print(f"Picture {a.number} ({m.change(a.number, a.words)}) will be painted again.")
        elif a.cmd == "wish":
            was = " / ".join(m.wish(a.shot, a.number, a.words).split("\n"))
            print("Written down: " + (f"it is for picture {a.number} now ({was})." if a.number else f"taken back: {was}."))
        elif a.cmd == "answer":
            m.answer(a.words)
            print("Written down: his answer.")
        elif a.cmd == "heard":
            m.heard(a.line, a.words)
            print(f"Written down: {a.line} is clear.")
        elif a.cmd == "look":
            m.look(a.words)
            print("It will be looked at again.")
        elif a.cmd == "status":
            print(json.dumps({k: v.get("note") or "done" for k, v in m.f.state.items()}, indent=1, ensure_ascii=False) if m.f.state else "Nothing is made yet.")
        else:
            print(m.go())
        return 0
    except (folder.Stop, room.Waiting) as e:
        print(e)
        return 3
    except subprocess.SubprocessError as e:
        print(f"Stopped: a program failed. Everything made so far is safe. {str(e)[:300]}", file=sys.stderr)
        return 1
    except (folder.Trouble, llm.GaveUp, llm.ModelError, ValueError, OSError, RuntimeError) as e:
        print(f"Stopped: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

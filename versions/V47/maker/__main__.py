"""python -m maker COMMAND FOLDER ...   (run in versions/V47). FOLDER is the film's own folder, anywhere.

  new FOLDER "a sentence" --subject SUBJECT.json    a film from one sentence: the writer makes three scripts
  new FOLDER --script FILE.txt [--subject ...]      a film from the owner's own script, which is not changed
  go FOLDER                                         go on until the next stop, or to the end
  yes FOLDER "his words" [--choice N]               he said yes to what he was shown (N: the script he chose)
  change FOLDER N "what is wrong"                   picture N is painted again
  status FOLDER                                     what is done
  doctor                                            what is missing on this machine

--brain and --eyes: hand (questions appear as files in FOLDER/ask and FOLDER/ask-somebody-else), or NAME@URL of a
model on this machine that speaks the OpenAI format. The eyes must be somebody who did not make the film.

Exit code: 0 done, 1 trouble, 2 wrong command, 3 waiting for the owner or for an answer.
"""
from __future__ import annotations
import argparse
import json
import sys
from writer import llm, room
from . import board, folder, tool, tools


def model(spec: str, p):
    if spec == "hand":
        return None
    name, _, url = spec.partition("@")
    if url.split("//")[-1].split("/")[0].split(":")[0] not in ("localhost", "127.0.0.1"):
        p.error("hand, or NAME@URL of a model on this machine: this tool never spends money")
    return llm.OpenAICompatible(name, url, None, transport=lambda u, h, b: llm.http_post(u, h, b, 1800))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m maker", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = {k: sub.add_parser(k) for k in ("new", "go", "yes", "change", "status", "doctor")}
    for k in c:
        if k != "doctor":
            c[k].add_argument("folder")
            c[k].add_argument("--brain", default="hand")
            c[k].add_argument("--eyes", default="hand")
    c["new"].add_argument("sentence", nargs="?", default="")
    c["new"].add_argument("--script")
    c["new"].add_argument("--subject")
    c["new"].add_argument("--seconds", type=float, default=25)
    c["yes"].add_argument("words")
    c["yes"].add_argument("--choice", type=int)
    c["change"].add_argument("number", type=int)
    c["change"].add_argument("words")
    a = p.parse_args(argv)
    if a.cmd == "doctor":
        gone = tools.missing()
        print("Nothing is missing." if not gone else f"Missing (say where they are in {tools.PLACES}):\n- " + "\n- ".join(gone))
        return 1 if gone else 0
    m = tool.Maker(a.folder, tools.Tools(), model(a.brain, p), model(a.eyes, p), tell=lambda t: print(t, flush=True))
    try:
        if a.cmd == "new":
            subject = room.subject(a.subject) if a.subject else None
            if a.sentence and not subject:
                p.error("a film from a sentence needs --subject: what the thing is, for whom, and what must not be said (see V46/writer/subjects)")
            script = ""
            if a.script:
                with open(a.script, encoding="utf-8") as f:
                    script = f.read()
            m.new(a.sentence, script, subject, a.seconds)
            print("The film folder is ready." + ("\nI read the script like this:\n" + board.told(m.words()) if script else ""))
        elif a.cmd == "yes":
            print(f"Written down: his yes to the {m.yes(a.words, a.choice)}.")
        elif a.cmd == "change":
            print(f"Picture {a.number} ({m.change(a.number, a.words)}) will be painted again.")
        elif a.cmd == "status":
            print(json.dumps({k: v.get("note") or "done" for k, v in m.f.state.items()}, indent=1, ensure_ascii=False) if m.f.state else "Nothing is made yet.")
        else:
            print(m.go())
        return 0
    except (folder.Stop, room.Waiting) as e:
        print(e)
        return 3
    except (folder.Trouble, llm.GaveUp, llm.ModelError, ValueError, OSError, RuntimeError) as e:
        print(f"Stopped: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

"""python -m writer SUBJECT "the request" FOLDER [--seconds 20] [--look TEXT] [--brain MODEL] [--reader MODEL]

A MODEL is "hand" (questions appear as files, for any chat to answer; run the command again after each answer) or
NAME@URL of an OpenAI-compatible server. A server on this machine is free and needs no key, such as llama.cpp's:

    llama-server -m Qwen3-4B-Q4_K_M.gguf --port 8099 -c 8192 --jinja --reasoning-budget 0
    python -m writer subjects/aidal.json "a film for my AI" work --reader qwen3-4b@http://localhost:8099/v1

Any other server is paid: give --key-env, --price-in, --price-out (USD for a million tokens) and --limit-usd.
Use a different model, or at least a new chat, as the reader: who wrote the words cannot tell whether they are clear."""
import argparse
import os
import sys
from . import llm, room


def model(spec: str, role: str, a, p):
    if spec == "hand":
        return room.ByHand(os.path.join(a.folder, "ask" if role == "brain" else "ask-a-stranger"), role + " by hand")
    name, _, url = spec.partition("@")
    if not url:
        p.error(f"--{role}: hand, or NAME@URL")
    if url.split("//")[-1].split("/")[0].split(":")[0] in ("localhost", "127.0.0.1"):
        return llm.OpenAICompatible(name, url, None, transport=lambda u, h, b: llm.http_post(u, h, b, 900))
    if a.price_in is None or a.price_out is None or not a.key_env:
        p.error(f"--{role} {name} is not on this machine: it needs --key-env, --price-in and --price-out, or nothing could stop the spending")
    return llm.OpenAICompatible(name, url, a.key_env, (a.price_in, a.price_out))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m writer", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("subject"); p.add_argument("request"); p.add_argument("folder")
    p.add_argument("--seconds", type=float, default=20); p.add_argument("--look", default="")
    p.add_argument("--brain", default="hand"); p.add_argument("--reader", default="hand")
    p.add_argument("--key-env"); p.add_argument("--price-in", type=float); p.add_argument("--price-out", type=float); p.add_argument("--limit-usd", type=float, default=0.0)
    a = p.parse_args(argv)
    brain, reader = model(a.brain, "brain", a, p), model(a.reader, "reader", a, p)
    try:
        out = room.Room(a.folder, a.request, room.subject(a.subject), brain, reader, a.seconds, a.look, llm.Meter(os.path.join(a.folder, "calls.jsonl"), a.limit_usd)).run()
    except room.Waiting as w:
        print(w)
        return 3
    except (llm.GaveUp, llm.ModelError, llm.OverBudget, ValueError) as e:
        print(f"stopped: {e}", file=sys.stderr)
        return 1
    for i, o in enumerate(out, 1):
        print(f"{i}. {o['script']['title']}: " + ("a stranger got it" if not o["read"]["missed"] else f"a stranger missed: {' '.join(o['read']['missed'])}") + (", mended once" if o["mended"] else ""))
        [print(f"   {n}") for n in o["lines"] + o["notes"]]
    print(f"show the owner {os.path.join(a.folder, 'page.html')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

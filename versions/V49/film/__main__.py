"""python -m film faults|cost|stage|start|takes|finish|look|cut FILM.json [DIR] [OUT] [--on here|kaggle|modal] [--spend DOLLARS] [--cast: of start only the people and places]"""
import json, os, sys
from . import plan


def main(a):
    spend = None; on = "modal"; cast = "--cast" in a; a = [x for x in a if x != "--cast"]
    if cast and a[:1] != ["start"]: print("--cast goes with start"); return 2
    if "--on" in a:
        i = a.index("--on"); on = a[i + 1] if i + 1 < len(a) else ""; a = a[:i] + a[i + 2:]
        if on not in ("here", "kaggle", "modal"): print("--on is here (this machine's NVIDIA card), kaggle (a free notebook) or modal (rented)"); return 2
        if on != "modal" and "--spend" in a: print(f"--on {on} costs nothing: leave --spend out"); return 2
    if "--spend" in a:
        i = a.index("--spend")
        try: spend = float(a[i + 1])
        except (IndexError, ValueError): spend = 0
        if not (plan.num(spend) and spend > 0): print("--spend needs a sum of dollars above 0"); return 2
        a = a[:i] + a[i + 2:]
    need = {"faults": 2, "cost": 2, "stage": 3, "start": 3, "takes": 3, "finish": 3, "look": 3, "cut": 4}
    if not a or a[0] not in need or len(a) != need[a[0]]: print(__doc__); return 2
    try: return do(a, spend, on, cast)
    except (ValueError, OSError) as e: print(e); return 1                  # what a person can put right is said in a sentence
    except Exception as e:
        if on == "here" and isinstance(e, RuntimeError): print(f"The work on this machine broke off: {e}"); return 1
        if not type(e).__module__.startswith("modal"): raise
        print(f"Modal: {e}"); return 1


def do(a, spend, on="modal", cast=False):
    film = plan.load(a[1])
    if cast and isinstance(film, dict): film = dict(film, shots=[], cut=[])                 # the shots may still have to be written: they need the measures of the place
    if a[0] == "stage" and isinstance(film, dict): film = dict(film, shots=film.get("shots") or [])
    F = [q for q in plan.faults(film, on == "modal" and a[0] not in ("stage", "look", "cut")) if not ((cast or a[0] == "stage") and q == "no shots")]
    if a[0] == "faults" or F: print("\n".join(F) or "no faults"); return int(bool(F))
    if a[0] == "cost": print(json.dumps({k: round(v, 2) for k, v in plan.cost(film).items()} | {"budget": film["budget"]})); return 0
    if film.get("business") and a[0] in ("start", "takes", "finish", "cut"):
        from . import make
        W = [n for n in (make.AWAY, make.WAS) if os.path.exists(os.path.join(a[2], n))]
        if W: print(f'the plan says "business": true, and Kaggle worked for this folder ({", ".join(W)}). Its terms allow only personal, non-commercial use (kaggle.com/terms), so nothing that lies here is used. Take a new folder'); return 1
    if a[0] in ("start", "takes", "finish"):
        if a[0] == "takes":
            W = [s["id"] for s in film["shots"] if "checked" not in s] if plan.anime(film) else []
            if W: print(f'look at {os.path.join(a[2], "board.jpg")} first (`look` makes it), and say in "checked" of every shot what you see: what touches what, how tall they are beside a door, how it follows from the shot before. Still to do: {", ".join(W)}'); return 1
            from . import look
            W = look.odd(film, a[2], chosen=True)
            if W: print(f'a hand too many, or in the wrong place: {", ".join(W)}. `look` rings it in red. Choose another picture (`use`) or paint one (`seeds`). Only if you counted the hands and the ring is wrong: "hands": "counted" beside its "use"'); return 1
            W = [plan.picture(s, e) for s in film["shots"] for e in ("first", "last") if e in s and plan.peopled(film, s[e]) and "fingers" not in s[e] and os.path.exists(os.path.join(a[2], plan.picture(s, e)))]
            if W: print(f'count the fingers first: {os.path.join(a[2], "hands.jpg")} shows every hand large (`look` makes it). Four fingers and a thumb on each, on the arm it belongs to: then write "fingers": "counted" beside the "use". A hand that is wrong is painted anew with "mend", or the whole picture with other "seeds"; over the bodies of an anime film "fingers": "figure" lays in the hands of the figures, which have five fingers because the model has. Still to do: {", ".join(W)}'); return 1
        if a[0] == "finish":
            W = [f'{c["shot"]}.{c["take"]}' for c in film["cut"] if "fingers" not in c and os.path.exists(os.path.join(a[2], plan.take(c["shot"], c["take"]))) and any(plan.peopled(film, d) for s in film["shots"] if s["id"] == c["shot"] for d in (plan.opens(film, s), s.get("last", {})))]
            if W: print(f'look at the moving hands first: {os.path.join(a[2], "taken.jpg")} (`look` makes it). Where a hand has five fingers, and every arm and leg is whole, in all pictures of the part: write "fingers": "counted" into it. Otherwise cut before the bad picture, or make another take, or write "fingers": "figure" in an anime film whose bodies are led: then every hand is the one of the figure. Still to do: {", ".join(dict.fromkeys(W))}'); return 1
        if on == "kaggle":
            if film.get("business"): print('the plan says "business": true, and Kaggle allows only personal, non-commercial use (kaggle.com/terms). Leave out --on kaggle: Modal\'s terms allow it, and so does a card of your own (--on here). Use a folder into which nothing came from Kaggle'); return 1
            from . import kaggle
            return kaggle.run(film, a[0], a[2])
        from . import make
        if on == "here":
            from . import here
            return make.run(film, a[0], a[2], None, here.Here(os.path.join(a[2], "store")))
        return make.run(film, a[0], a[2], spend)
    if a[0] == "stage":
        from . import look
        os.makedirs(a[2], exist_ok=True); p = os.path.join(a[2], "stage.jpg"); look.figures(film, a[2], p); print("\n".join(look.story(film))); print(p); q = os.path.join(a[2], "moves.jpg"); print(q if look.moves(film, a[2], q) else "no bodies move from a first to a last picture"); print("\n".join(look.doubts(film))); return 0
    if a[0] == "look":
        from . import look
        try: W = look.odd(film, a[2])
        except ValueError as e: W = {}; print(f"the hands were not counted: {e}")
        if W: print(f'a hand too many, or in the wrong place, ringed in red: {", ".join(W)}')
        look.starts(film, a[2], os.path.join(a[2], "starts.jpg"), W); look.board(film, a[2], os.path.join(a[2], "board.jpg"), odd=W); print("\n".join(look.story(film)))
        for make, name, what in ((look.hands, "hands.jpg", "every hand of the chosen pictures"), (look.taken, "taken.jpg", "the hands of every take")):
            try: n = make(film, a[2], os.path.join(a[2], name))
            except ValueError as e: print(f"{name} was not made: {e}"); continue
            if n: print(f'{os.path.join(a[2], name)}: {what}, large. Count the fingers')
        try: W = look.crowded(film, a[2])
        except ValueError as e: W = [f"the hands of the takes were not counted: {e}"]
        print("\n".join(W + look.strayed(film, a[2]) + look.seams(film, a[2]))); print(json.dumps(look.takes(film, a[2], os.path.join(a[2], "takes.jpg")), indent=1)); return 0
    from . import cut
    print(json.dumps(cut.film(film, a[2], a[3]))); return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(errors="backslashreplace")      # a folder's name must not hide the message
    sys.exit(main(sys.argv[1:]))

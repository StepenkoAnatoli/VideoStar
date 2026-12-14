"""Run from V38 with python -m videostar.shorts."""

import argparse, json
from pathlib import Path
from .plan import plan, repair
from .review import evaluate
from .edit import finish
from .backends import job, Generator


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def rank(paths, spec, landmarks=None):
    reports = [
        evaluate(path, spec["checks"], (landmarks or {}).get(Path(path).name))
        for path in paths
    ]
    order = sorted(range(len(paths)), key=lambda i: -reports[i]["score"])
    return [(paths[i], reports[i]) for i in order]


def produce(spec, sources, out, imported=True, landmarks=None):
    ranked = rank(sources, spec, landmarks)
    winner, raw = ranked[0]
    dest = out / (spec["design"]["name"] + "-V39.mp4")
    if dest.resolve() in [Path(x).resolve() for x in sources]:
        raise ValueError("Output overlaps input")
    finish(winner, dest, spec, raw, imported)
    checked = evaluate(dest, spec["checks"])
    audit = dict(
        candidates=[r for _, r in ranked],
        selected=raw["file"],
        finished=checked,
        source_type="supplied edit" if imported else "model take",
        review_required=True,
        retry_prompts=[repair(p, raw) for p in spec["prompts"]],
    )
    write(out / "review.json", audit)
    return audit


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("readme", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument(
        "--catalog",
        type=Path,
        default=Path(__file__).resolve().parents[3] / "V39/treatments.json",
    )
    cli.add_argument("--brief", default="")
    cli.add_argument(
        "--spec",
        type=Path,
        help="Load a previously edited plan including caption timings",
    )
    cli.add_argument(
        "--landmarks",
        type=Path,
        help="JSON eye and target tracks by filename then frame",
    )
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--input", type=Path, nargs="+")
    group.add_argument("--generate", choices=["ltx", "wan", "grok"])
    cli.add_argument("--clean", action="store_true", help="Uncaptioned import")
    cli.add_argument("--allow-paid", action="store_true")
    cli.add_argument(
        "--retry",
        action="store_true",
        help="One extra model call for a generation defect",
    )
    args = cli.parse_args(argv)
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    spec = (
        json.loads(args.spec.read_text())
        if args.spec
        else plan(args.readme, json.loads(args.catalog.read_text()), args.brief)
    )
    if not spec["prompts"]:
        raise ValueError("Empty slate")
    write(out / "plan.json", spec)
    write(
        out / "jobs.json",
        [
            job(provider, p, i)
            for provider in ["grok", "wan", "ltx"]
            for i, p in enumerate(spec["prompts"])
        ],
    )
    landmarks = json.loads(args.landmarks.read_text()) if args.landmarks else None
    paths = args.input
    if args.generate:
        adapter = Generator(args.generate, args.allow_paid)
        paths = [
            adapter.render(p, out / f"take-{i}.mp4", i)
            for i, p in enumerate(spec["prompts"])
        ]
        if args.retry:
            best, report = rank(paths, spec, landmarks)[0]
            defects = [
                x
                for x in report["issues"]
                if x["code"] not in ("size", "mix", "silent", "cadence")
            ]
            if defects:
                revised = repair(
                    spec["prompts"][paths.index(best)], dict(issues=defects)
                )
                write(out / "retry.json", job(args.generate, revised, len(paths)))
                paths.append(adapter.render(revised, out / "retry.mp4", len(paths)))
    if paths:
        review = produce(
            spec, paths, out, bool(args.input and not args.clean), landmarks
        )
        print(
            review["selected"],
            "->",
            review["finished"]["file"],
            review["finished"]["issues"],
        )


if __name__ == "__main__":
    main()

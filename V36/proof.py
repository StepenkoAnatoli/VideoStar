"""Replay three offline Holdshort cases. Only use with a trusted checkout."""

from pathlib import Path
import sys, subprocess, json

REV = "b094c7a15221fd10bf256601d5266379f801f1d9"


def collect(repo):
    path = "tests/holdshort_decisions.py"
    rev = subprocess.check_output(
        ["git", "-C", repo, "rev-parse", "HEAD"], text=True
    ).strip()
    if (
        rev != REV
        or subprocess.check_output(["git", "-C", repo, "show", REV + ":" + path])
        != (repo / path).read_bytes()
    ):
        raise ValueError("Use the pinned clean fixture")
    subprocess.run([sys.executable, repo / path], check=True)
    sys.path.insert(0, str(repo / "tests"))
    import holdshort_decisions as h

    def decision(ctx, key):
        route, errors, _ = h.choose_route(ctx, [key], allow_direct=True)
        return dict(route=route, gate=errors[0].gate)

    budget = decision(
        h.RouteContext(
            task_category="typo",
            price_revision="prices-2",
            cached_price_revision="prices-1",
            strict_cap=0.10,
            work_bound=0.20,
            review_bound=0.0,
        ),
        "C",
    )
    result = h.classify_terminal(
        execution_state="stopped",
        verification_status="unverified",
        recovery_status="pending",
        accounting_status="pending",
        observed_violation=False,
        stop_requested=False,
    )
    import ast

    tree = ast.parse((repo / path).read_text())
    pair = {}
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and isinstance(node.value, ast.Constant)
            and str(node.value.value).startswith("def choose(flag)")
        ):
            label = node.targets[0].id
            src = node.value.value
            scope = {}
            exec(src, scope)
            pair[label] = dict(lines=src.splitlines(), answer=scope["choose"](False))
    assert pair["A"]["answer"] is False and pair["B"]["answer"] is True
    assert result == "unverified" and budget == dict(gate=4, route="blocked")
    return dict(
        repository="StepenkoAnatoli/Holdshort",
        revision=rev,
        path=path,
        S16=pair,
        S12b=dict(status=result),
        S15b={**budget, "bound": 20, "cap": 10},
    )


if __name__ == "__main__":
    Path("evidence.json").write_text(
        json.dumps(collect(Path(sys.argv[1]).resolve()), indent=2) + "\n"
    )

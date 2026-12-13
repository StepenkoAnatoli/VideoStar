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

    local = decision(h.RouteContext(task_category="typo", local_only=True), "S")
    budget = decision(
        h.RouteContext(
            task_category="typo",
            strict_cap=0.1,
            work_bound=0.06,
            review_bound=0.05,
            settled=0,
            reserved_uncertain=0,
        ),
        "C",
    )
    result = h.classify_terminal(
        execution_state="completed",
        verification_status="unverified",
        recovery_status="none",
        accounting_status="complete",
        observed_violation=False,
        stop_requested=False,
    )
    assert (
        local == dict(route="blocked", gate=1)
        and budget == dict(route="blocked", gate=4)
        and result == "unverified"
    )
    return dict(
        repository="StepenkoAnatoli/Holdshort",
        revision=rev,
        path=path,
        S03=local,
        S08={**budget, "work": 6, "review": 5, "cap": 10},
        S10={"status": result},
    )


if __name__ == "__main__":
    Path("evidence.json").write_text(
        json.dumps(collect(Path(sys.argv[1]).resolve()), indent=2) + "\n"
    )

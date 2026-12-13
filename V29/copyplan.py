"""Prepare narration, kinetic titles and spoken forms from shared facts."""

import json
from pathlib import Path


def write(setup):
    family = setup["set"]
    if family == "assembly":
        voice = setup["voice"]
        lines = [setup["script"][str(i)] for i in range(6)]
    elif family == "field":
        voice = "af_heart"
        lines = [
            ("No bars. And the rain just got heavier.", "No signal."),
            ("You saved the trail before you left.", "One map."),
            ("There it is. Right on the device.", "Stored offline."),
            ("Turn the dial. Find the bend.", "Follow the bend."),
            ("Beyond that ridge, camp is 2.4 km away.", "2.4 km to camp."),
            ("Field One. What would you take off the grid?", "Field One"),
        ]
    elif family == "cost":
        a, b, c = [setup[k] for k in ("edit", "check", "limit")]
        voice = "am_michael"
        lines = [
            (f"Would you approve a ${a} code change?", f"${a} for the edit."),
            (f"Your budget is ${c}. It looks safe.", f"${c} limit."),
            (f"But testing that change could cost ${b} more.", f"+ ${b} to verify."),
            (f"That's ${a + b}. Now you're over budget.", f"${a + b} total."),
            ("Holdshort rules out that option before the call.", "Over budget."),
            ("Try the example in the Holdshort repository.", "Holdshort"),
        ]
    elif family == "paper":
        voice = "af_bella"
        amount = "$" + format(setup["amount"], ",")
        lines = [
            (f"Two requests for {amount}. Pay both?", "Pay twice?"),
            ("Someone sent the invoice again.", "A second copy."),
            ("Same supplier. Same number. Same amount.", "Three matches."),
            ("The workflow flags the second request.", "Flag the copy."),
            ("It waits for your review before payment.", "You decide."),
            ("Which check would you automate first?", "The duplicate."),
        ]
    else:
        raise ValueError(family)
    custom = setup.get("script", {})
    data = []
    for i, (line, title) in enumerate(lines):
        caption, graphic = custom.get(str(i), [line, title])
        spoken = caption.replace("2.4 km", "two point four kilometers").replace(
            "$4,800", "forty eight hundred dollars"
        )
        import re

        spoken = re.sub(
            r"\$([0-9,]+)", lambda m: m[1].replace(",", "") + " dollars", spoken
        )
        spoken = spoken.replace(" dollars code change", " dollar code change")
        data.append(
            [
                i * 4 + setup.get("offsets", [0.12, 0.41, 0.18, 0.28, 0.3, 0.32])[i],
                caption,
                spoken,
                graphic,
            ]
        )
    labels, accent = {
        "field": (
            [
                "FIELD ONE   /   CONCEPT",
                "TRAIL 04",
                "FLIGHT MODE",
                "TACTILE ZOOM",
                "THE RETURN",
                "OFFLINE NAVIGATOR",
            ],
            "#ff803e",
        ),
        "paper": (
            [
                "INVOICE DEMO",
                "INBOX   /   02",
                "SUPPLIER  +  ID  +  TOTAL",
                "EXCEPTION",
                "HUMAN REVIEW",
                "WORKFLOW STUDY",
            ],
            "#65efe2",
        ),
        "cost": (
            [
                "COST EXAMPLE",
                "CANDIDATE   /   01",
                "VERIFICATION",
                "EDIT  +  TEST",
                "ROUTING POLICY",
                "EXPERIMENTAL ROUTING",
            ],
            "#d2f477",
        ),
    }[setup.get("music", family)]
    return dict(
        weather=family == "field",
        scene=family,
        revision=setup.get("revision", False),
        kickers=setup.get("kickers", labels),
        color=setup.get("color", accent),
        voice=setup.get("voice", voice),
        length=24,
        speed=0.985,
        theme=setup.get("music", family),
        lines=[q[:3] for q in data],
        titles=[q[3] for q in data],
    )


if __name__ == "__main__":
    Path("scripts.json").write_text(
        json.dumps(
            {
                n: write(json.loads(Path(n + ".json").read_text()))
                for n in ("field", "paper", "cost", "revision")
            },
            indent=2,
        )
    )

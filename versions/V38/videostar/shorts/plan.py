"""Map README language to editable, evidence-linked shot and caption specifications."""

import hashlib, json, re
from pathlib import Path


def tokens(s):
    return set(re.findall(r"[a-z]+", s.lower()))


def plan(readme, catalog, brief=""):
    raw = Path(readme).read_bytes()
    lines = raw.decode("utf8").splitlines()
    # Ignore badges, fenced code and link destinations when matching.
    prose = []
    fenced = False
    for n, line in enumerate(lines, 1):
        if line.strip().startswith(("```", "~~~")):
            fenced = not fenced
        if fenced or line.startswith(("![", "[!")):
            continue
        line = re.sub(r"\]\([^)]*\)", "]", line)
        if line.strip():
            prose.append((n, line))
    words = tokens(" ".join(s for _, s in prose))
    choices = []
    for entry in catalog:
        matches = words.intersection(entry["terms"])
        if len(matches) >= entry["minimum"]:
            choices.append((len(matches) / len(entry["terms"]), entry, matches))
    if not choices:
        raise ValueError(
            "No supported README evidence. Add a treatment to the catalog."
        )
    choices.sort(key=lambda x: -x[0])
    if len(choices) > 1 and choices[0][0] == choices[1][0]:
        raise ValueError("Ambiguous README evidence")
    _, spec, matches = choices[0]
    evidence = []
    for n, line in prose:
        if tokens(line) & matches:
            evidence.append({"line": n, "text": line.strip()})
            matches = matches - tokens(line)
    title = next(
        (l[2:].strip() for _, l in prose if l.startswith("# ")),
        Path(readme).parent.name,
    )
    lead = spec["action"]
    prompts = []
    for option in spec["takes"]:
        prompts.append(
            " ".join(
                filter(
                    None,
                    [
                        brief,
                        lead,
                        option,
                        spec["light"],
                        spec["materials"],
                        "Vertical 9:16. Keep the action in the middle 55%. Leave quiet space above and below for captions. One continuous five-second shot. No written text, logos, cuts or watermarks.",
                    ],
                )
            )
        )
    return dict(
        title=title,
        source_sha256=hashlib.sha256(raw).hexdigest(),
        evidence=evidence,
        concept=spec["concept"],
        prompts=prompts,
        captions=spec["captions"],
        checks=spec["checks"],
        design=spec["design"],
    )


def repair(prompt, report):
    notes = []
    for finding in report["issues"]:
        if finding["fix"] not in notes:
            notes.append(finding["fix"])
    return " ".join([prompt, *notes])

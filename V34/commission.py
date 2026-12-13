"""Start a project from a prompt and a local Git checkout. No remote calls."""

import argparse, hashlib, subprocess, json, re
from pathlib import Path


def commission(prompt, repo, source, out):
    def git(*cmd):
        return subprocess.check_output(["git", "-C", str(repo), *cmd]).decode()

    url = git("remote", "get-url", "origin").strip()
    match = re.fullmatch(
        r"(?:https://github.com/|git@github.com:)(StepenkoAnatoli/[A-Za-z0-9_.-]+)",
        url,
        re.I,
    )
    if not match:
        raise ValueError("Expected a StepenkoAnatoli GitHub checkout")
    if (
        not prompt.strip()
        or not re.fullmatch(r"[A-Za-z0-9_./-]+", source)
        or ".." in source.split("/")
        or source.startswith("/")
    ):
        raise ValueError("Expected prompt and relative source file")
    revision = git("rev-parse", "HEAD").strip()
    content = git("show", revision + ":" + source)
    if not content.strip() or "\x00" in content:
        raise ValueError("Choose non-empty text evidence")
    brief = prompt.strip() + "\n"
    record = {
        "brief_sha256": hashlib.sha256(brief.encode()).hexdigest(),
        "source": {
            "repository": match[1].removesuffix(".git"),
            "commit": revision,
            "path": source,
            "sha256": hashlib.sha256(content.encode()).hexdigest(),
            "claim": "",
            "limit": "",
        },
        "films": {n: ["", "", "", ""] for n in ("A", "B", "C")},
        "revision": {"parent": "", "cut": "", "test": ""},
    }
    out.mkdir(parents=True, exist_ok=False)
    (out / "brief.txt").write_text(brief)
    (out / "slate.json").write_text(json.dumps(record, indent=2) + "\n")
    return record


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("prompt")
    cli.add_argument("repo", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--source", default="README.md")
    a = cli.parse_args()
    print(commission(a.prompt, a.repo, a.source, a.out)["source"])

# VideoStar

Software for video production. VideoStar plans a short film from a brief or a repository README, produces or imports takes, checks and scores them, and finishes the master. Each version is a self-contained experiment kept beside the earlier ones.

## Start here

- **Latest version: [V41 · Director](versions/V41/README.md).** A film starts from a story brief the owner approves. It can mix generated footage, bought under a spending limit, with code scenes, has a narrator and a composed score, and is judged by viewers who have not seen the brief. It renders code scenes with [V40's code-first studio](versions/V40/README.md) and masters sound with V38's `videostar` package.
- **Every version, oldest first:** [versions/README.md](versions/README.md)

## Layout

| Path | Contents |
|---|---|
| `versions/V10` … `versions/V41` | One folder per version: its code, its START or README guide, guide PDFs, archives and checksums |
| `versions/README.md` | Index of every version and how the folders depend on each other |
| `.github/workflows/` | Download builds for the V10 and V11 portable packages |

If a file belongs to version N, it lives in `versions/VN/`. Nothing else goes at the top level.

## Quick start with the current code

Requires Python 3.11+, FFmpeg with libx264 and AAC, Node.js 20 or newer, and a Playwright install with Chromium that `node` can `require`.

```bash
cd versions/V41
python -m pip install -r requirements.txt
npm ci
python -m unittest -v
```

[V41's README](versions/V41/README.md) covers making a film, and [V40's](versions/V40/README.md) covers writing code scenes. [V39's README](versions/V39/README.md) covers the earlier generative pipeline and its optional generators.

## Publishing a new version

Create the next folder, `versions/V42/` and so on, and put everything for that version inside it. Add a row to [versions/README.md](versions/README.md) and point "Latest version" above at the new folder. For each version, open a new pull request in StepenkoAnatoli/VideoStar with the complete portable package, standalone cumulative PDF, current handoff, examples and checksums. Verify the downloads before sharing the PR. Keep prior versions in Git history. Keep rendered video and audio out of Git. Leave merging to the owner.

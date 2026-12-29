# VideoStar

Software for video production. VideoStar plans a short film from a brief or a repository README, produces or imports takes, checks and scores them, and finishes the master. Each version is a self-contained experiment kept beside the earlier ones.

## Start here

- **Latest version: [V45 · Director](versions/V45/README.md).** A film starts from a story brief the owner approves. It can mix generated footage, bought under a spending limit, with code scenes, has a narrator and a composed score, and is judged by viewers who have not seen the brief. It renders code scenes with [V40's code-first studio](versions/V40/README.md) and masters sound with V38's `videostar` package.
- **Every version, oldest first:** [versions/README.md](versions/README.md)
- **To make a film from one sentence or a script:** [V47 · the maker](versions/V47/README.md). It paints, speaks, films and checks on this machine, and stops twice for the owner's yes.
- **To make a film with people who look real, or an anime film:** [V49 · realistic films and anime](versions/V49/README.md). An open video model moves the pictures: free and slow in a Kaggle notebook, on your own NVIDIA card, or on a rented one under a spending limit.

## Layout

| Path | Contents |
|---|---|
| `versions/V10` … `versions/V49` | One folder per version: its code, its START or README guide, guide PDFs, archives and checksums |
| `versions/README.md` | Index of every version and how the folders depend on each other |
| `.github/workflows/` | Download builds for the V10 and V11 portable packages |

If a file belongs to version N, it lives in `versions/VN/`. Nothing else goes at the top level.

## Quick start with the current code

Requires Python 3.11+, FFmpeg with libx264 and AAC, Node.js 20 or newer, and a Playwright install with Chromium that `node` can `require`.

```bash
cd versions/V45
python -m pip install -r requirements.txt
npm ci
python -m unittest -v
```

[V45's README](versions/V45/README.md) covers making a film, and [V40's](versions/V40/README.md) covers writing code scenes. [V39's README](versions/V39/README.md) covers the earlier generative pipeline and its optional generators.

## Publishing a new version

Create the next folder, `versions/V46/` and so on, and put everything for that version inside it. Add a row to [versions/README.md](versions/README.md) and point "Latest version" above at the new folder. For each version, open a new pull request in StepenkoAnatoli/VideoStar with the complete portable package, standalone cumulative PDF, current handoff, examples and checksums. Verify the downloads before sharing the PR. Keep prior versions in Git history. Keep rendered video and audio out of Git. Leave merging to the owner.

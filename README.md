# VideoStar

Software for video production. VideoStar plans a short film from a brief or a repository README, produces or imports takes, checks and scores them, and finishes the master. Each version is a self-contained experiment kept beside the earlier ones.

## Start here

- **Latest version: [V40 · Code-first studio](versions/V40/README.md).** Films are written as Three.js code and rendered frame by frame in headless Chromium, with no video model. The studio checks motion and physics from per-frame telemetry, watches the picture for stutter and pops, designs the sound from the same telemetry, has judges compare versions blind, and re-renders only the shots that change. It reuses V38's `videostar` package.
- **Every version, oldest first:** [versions/README.md](versions/README.md)

## Layout

| Path | Contents |
|---|---|
| `versions/V10` … `versions/V40` | One folder per version: its code, its START or README guide, guide PDFs, archives and checksums |
| `versions/README.md` | Index of every version and how the folders depend on each other |
| `.github/workflows/` | Download builds for the V10 and V11 portable packages |

If a file belongs to version N, it lives in `versions/VN/`. Nothing else goes at the top level.

## Quick start with the current code

Requires Python 3.11+, FFmpeg with libx264 and AAC, Node.js 20 or newer, and a Playwright install with Chromium that `node` can `require`.

```bash
cd versions/V40
python -m pip install -r requirements.txt
npm ci
python -m unittest -v
```

[V40's README](versions/V40/README.md) covers making a film. [V39's README](versions/V39/README.md) covers the earlier generative pipeline and its optional generators.

## Publishing a new version

Create the next folder, `versions/V41/` and so on, and put everything for that version inside it. Add a row to [versions/README.md](versions/README.md) and point "Latest version" above at the new folder. For each version, open a new pull request in StepenkoAnatoli/VideoStar with the complete portable package, standalone cumulative PDF, current handoff, examples and checksums. Verify the downloads before sharing the PR. Keep prior versions in Git history. Keep rendered video and audio out of Git. Leave merging to the owner.

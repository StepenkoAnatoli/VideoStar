# VideoStar

Software for video production

## V10 downloads

- [Complete illustrated PDF, 74 pages](./Complete-V10.pdf) · [Download directly](https://github.com/StepenkoAnatoli/VideoStar/raw/refs/heads/release/v10/Complete-V10.pdf)
- [Original eight-page production update](./Studio-V10.pdf)
- [Full package build](https://github.com/StepenkoAnatoli/VideoStar/actions/workflows/v10.yml) · open the successful run and download the VideoStar-V10 artifact while available.

The complete PDF opens with V10. Bookmarks lead to the research, duplicate invoice studies and earlier production examples. The current handoff takes precedence over historical instructions.

## Rebuild the portable ZIP offline

Download this branch as a ZIP from GitHub and extract it, or clone the branch. In the project folder run `python3 assemble.py` or `py assemble.py` on Windows. The script uses only the standard library and verifies the original archive before writing. The files in parts/ are consecutive segments of a single ZIP.

Extract Video-Art-Direction-Portable-Kit-V10.zip and open START-HERE.md. Give a receiving agent HANDOFF.md and the video-art-direction folder. The package includes the Holdshort film, three motion proofs, captions, scripts, audio, source materials and QA reports. The complete research PDF is supplied separately alongside the kit.

## Publishing a new version

For each version, open a new pull request in StepenkoAnatoli/VideoStar with the complete portable package, standalone cumulative PDF, current handoff, examples and checksums. Verify the downloads before sharing the PR. Keep prior versions in Git history. Leave merging to the owner.

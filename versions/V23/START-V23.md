# VideoStar V23 · The button duet

> Since the December 2026 reorganisation this guide lives in `versions/V23/`. Commands below that begin with a version folder (such as `V23/`) or mention the repository root run from the `versions/` folder.

Iris is about to perform her last show to an empty theatre. A mouse offers his best button for a ticket. When Iris asks if he can whistle, the customer becomes her duet partner.

[Research and limitations](research.md) · [Production briefs](briefs) · [Selection](selection.json) · [Saved scene checks](EncorePlus-checks.json) · [Audio](audition.json) · [Light integration](fusion.json) · [Export comparison](comparison.json)

## Direction

| Draft | Editorial score | Decision |
|---|---:|---|
| V22 Lumen | 86 | A strong physical performance. The family appears by chance. |
| V23 A breath apart | 82 | Keep the calf in view. Lower the last angles and expand underwater midtones. |
| V23 The golden fault | 83 | Keep the visible seams and the flower payoff. Leave the film wordless. |
| V23 One ticket | 89 | The ticket has emotional value. Give the customer an active role in the ending. |

The reference is V22's recorded draft assessment. One director used the same weights on the V23 drafts. Acting gets 20 percent, which disadvantages abstract object films. Neither finished master has an editorial score. No viewer results were collected. The technical baseline is a copy of V22's measured final export. This branch is self-contained on main with the V18 fonts.

The revision changes seven shots to nine. A clean reverse shows the empty auditorium. The new close-up gives Pip a whistle solo, followed by a shared musical ending. All 142 on-camera dialogue samples contain the relevant mouth center. The remaining 38 are Iris speaking over the reverse. The check uses camera projection and cannot detect every possible occlusion.

## Playback

The external kit contains three 540 × 960 drafts, the revised 1080 × 1920 master and clean version, editable Blender scenes, storyboards, previews, SRTs for spoken cuts, sound stems and the voice comparison. Each film runs 15 seconds at 24 fps. Clean retains sound. In Voices-V23.m4a the first 15 seconds contain initial readings and the last 15 selected readings. The full kit also includes a reverse-order WAV and Passes-V23.mp4, a silent side-by-side rendering comparison. All speech and music are synthetic. These are original stylized films.
The final standalone captions, voice comparison and pass reel use the Together prefix. The corresponding files in this kit are Final-V23.srt, Voices-V23.m4a and Passes-V23.mp4.

The full master uses hardware-independent OpenGL geometry at output size and a separate low-resolution Cycles lighting sequence for every frame. The raw lighting inputs are noisy intermediate data. The full kit includes the editable scenes and source to regenerate those passes. GitHub contains text only. No media, archives, images, scene binaries or model weights are in the PR.

## Reproduction

Use a fresh Linux checkout with Blender 4.3.2, Python 3.12, EGL and OpenGL 3.3, FFmpeg and ffprobe with libx264 and AAC, curl and V18/fonts. Install the dependencies in V23/requirements.txt. From the root run `bash V23/build.sh`. Optional Complete-V22.pdf in the repository's versions/V22/ folder allows the cumulative PDF to rebuild. The model downloader verifies hashes, with VOICE_DIR available for a local cache. There are no paid calls or keys. Use the source-only kit for rebuilding. The production kit already contains work folders.

For one film, from V23 run the following commands in order.

```sh
python studio.py plan EncorePlus
python studio.py preview EncorePlus
# Inspect work/EncorePlus/board.jpg and work/EncorePlus/preview.mp4
python studio.py finish EncorePlus
```

The other brief names are Deep, Glaze and Encore. Shape-keyed meshes must keep vertex and loop order fixed. Timings are in seconds, cuts are zero-based frame boundaries and Blender starts at frame one. A new subject needs its own stage module. The V22 editorial baseline, earlier draft results and one-off repair logs document the original run. The reproducible build uses the corrected grade. Machine-specific rendering differences are possible.

# VideoStar V36 · Before you try again

> Give a Holdshort decision a human consequence. Tempt someone to take a shortcut, then show the one detail that changes their mind.

[Research and case sources](RESEARCH.md) · [Screening, revision and measurements](REVIEW.md)

Three interpretations of a single brief use different kinds of performance. A reviewer looks twice at an indent. A director nearly orders a duplicate render. A locomotive tries to outrun a revised quote. Premiere is the revised edit of Encore. Every case comes from a pinned offline Holdshort test. The people and events are fictional.

## Reproduce
Use Linux, Python 3.12, FFmpeg with libx264, AAC, mov_text and drawtext, Git, EGL, curl and sha256sum. Run from V36 in a virtual environment with a sibling V28 folder. Set FONT_DIR to a root containing the four named Google Fonts at the relative paths in film.py. The tested default is /usr/share/fonts/truetype/artifacts. Use a trusted clean local Holdshort checkout at b094c7a15221fd10bf256601d5266379f801f1d9. The check command executes its offline fixture module.

```bash
python -m pip install -r requirements.txt
bash fetch.sh
cp ../V28/models.sha256 .
bash ../V28/fetch.sh
export OPENBLAS_NUM_THREADS=1 LP_NUM_THREADS=6
python studio.py "$(cat brief.txt)" /path/to/Holdshort
python -m unittest -v
python studio.py "$(cat brief.txt)" /path/to/Holdshort --mode proof
python studio.py "$(cat brief.txt)" /path/to/Holdshort --mode render
```

Keep assertions enabled. The default check compares the replay with evidence.json. The fixture module and its two Python examples execute locally. Proof mode writes work/NAME/proof.jpg. Render mode creates four 16-second portrait films with dialogue, music, Foley, captions and linked OTIO edits. Leave the edits beside the matching films. For the optional 40-second comparison, put Receipts-V35.mp4, OneCent-V35.mp4 and Outbound-V35.mp4 in ../V35 and run python compare.py. Keep all media and model files local.

## Scope

The command reproduces one directed commission. It validates the supplied brief and rejects unfamiliar prompts. An agent still authors scripts, blocking, cameras and revisions. To extend this toward autonomous direction, try a held-out case from another Anatoli repository. Require a scene plan with a temptation, a visible piece of evidence, an action and a consequence. Check the evidence against the repository before animation. Score whether viewers understood the decision independently of whether they liked the style.

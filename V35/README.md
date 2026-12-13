# V35 · Holdshort on screen

> Show how Holdshort catches a coding agent making a costly mistake. Start with the mistake, show the evidence and let the decision change the ending.

[Research and design](RESEARCH.md) · [Screening and limitations](REVIEW.md) · [Holdshort decision cases](https://github.com/StepenkoAnatoli/Holdshort/blob/b094c7a15221fd10bf256601d5266379f801f1d9/tests/holdshort_decisions.py#L240-L286)

The three stories dramatize decisions from the pinned offline tests. Midnight and its revised cut Receipts follow an unsupported test claim. Outbound stages an ineligible cloud route. OneCent counts the required verification cost. The workstation interface, people, dialogue, data corridor and counter are original visualizations. No live traffic or billing occurred.

## Reproduce

Use Linux, Python 3.12, FFmpeg with libx264, AAC, mov_text and drawtext, Git, EGL, curl and sha256sum. Run from V35 in a virtual environment with sibling V28 and V34 folders. Set FONT_DIR to a root containing the four named Google Fonts at the relative paths in film.py. The tested default is /usr/share/fonts/truetype/artifacts. Use a trusted clean local Holdshort checkout at b094c7a15221fd10bf256601d5266379f801f1d9. The check command executes its offline fixture module.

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

Keep assertions enabled. The first check compares the replay with evidence.json. Proof outputs work/NAME/proof.jpg. Render writes four 14-second portrait masters, captions, review sheets, audio readings and linked OTIO edits. Keep the edits beside the matching movies. For the optional 38-second comparison, place RoomService-V34.mp4, Monster-V34.mp4 and Shortcut-V34.mp4 in ../V34 and run python compare.py. All production media, models, downloaded assets and archives stay outside GitHub.

## Directing future tests

Start from another specific behavior in one of Anatoli's repositories. Pin a test or documented example, reproduce it offline where possible, and make the exact input and output part of the scene. Preserve any difference between a recommendation and the host's subsequent action. Screen once muted. Ask someone which repository it is, what went wrong and what the outcome means.

V35 moves the source check into production. The agent still writes the scripts, 3D scenes, cameras and proposed revision. The command verifies and replays the existing commission. It rejects a new prompt until the project is directed again. For an autonomous studio the next experiment should use a withheld repository case, compose a scene from reusable actions, and evaluate it without modifying Python. Do not mistake a changed palette or a new seed for a new story.

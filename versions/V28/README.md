# VideoStar V28 · Product storytelling

Read [the design research](research.md) and [the comparison](evaluation.md). Each production delivers a 24-second 1080×1920 H.264 film with stereo AAC and a separate SRT. Everything generated stays local.

| Name | Story | Technique |
| --- | --- | --- |
| Holdshort | Can a $5 change exceed a $6 budget? | Vector-style motion graphics and a policy walkthrough |
| Invisible | Two files with one invoice number | Animated document comparison and review queue |
| Pocket | Which way back without a signal? | Original Blender Cycles device, macro shots and a traced map |
| FieldOne | Revised Pocket | New dial renders, animated scale, save state, revised voice and synchronized clicks |

## Rebuild

Run from V28 on Linux. Tested with Python 3.12, Blender 4.3.2 CPU, FFmpeg with libx264 and AAC, ffprobe, curl, sha256sum, g++ and OpenMP. Use a virtual environment. Install the following static fonts under FONT_DIR. The [Expo Google Fonts collection](https://github.com/expo/google-fonts) supplies these families. Keep license files with any local copies.

- inter/Inter_400Regular.ttf and inter/Inter_700Bold.ttf
- space-grotesk/SpaceGrotesk_700Bold.ttf
- dm-mono/DMMono_400Regular.ttf
- bodoni-moda/BodoniModa_400Regular_Italic.ttf

```bash
export FONT_DIR="$HOME/fonts"
python -m pip install -r requirements.txt
python -m unittest
bash fetch.sh
bash render.sh
bash dial.sh
names="Holdshort Pocket Invisible FieldOne"
python speak.py $names
python proof.py $names
python movie.py $names
python qa.py $names
python listen.py $names
```

The download script checks public model downloads against models.sha256. Check upstream terms and model cards before distribution. The ONNX model synthesizes local voices. Whisper is for comparison with scripts.json. A transcript cannot certify audio quality. The two Blender commands can be skipped for budget and invoice productions. The second is only needed for FieldOne. The compositor uses 900×720 or larger sources inside the portrait canvas. It combines a 36-frame camera move, five editorial detail views, and in the revision 15 discrete dial positions. A guided filter uses normal and albedo passes. The final frame rate is 24 fps. Several product shots use animated framing of still renders.

## Produce from a brief

```bash
python brief.py Trek "Offline trail map for hiking" --close "Where would you take it?"
# Repeat with --write after reviewing the plan
python brief.py Trek "Offline trail map for hiking" --close "Where would you take it?" --write
python speak.py Trek
python movie.py Trek
python qa.py Trek
python listen.py Trek
```

The brief selects one of three authored stories by keyword overlap and changes the spoken close, subtitle and closing graphic. Unclear prompts fail. New subjects, characters and visual arguments still require art direction and code. Keep six four-second beats. Rerun speech after script edits and check that the visible facts still agree. The local ignore list excludes outputs and models. Publish only source, plans, checksums and review notes.

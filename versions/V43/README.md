# V43 · Offline captions and screen recordings

V43 adds three tools VideoStar was missing, built from the open-source finds that fit and are free to use in a product that is sold. It does not change any earlier version.

1. **`caption.py transcribe`:** captions from speech, offline. With the narration's cue sheet it aligns the script to the audio, so the captions keep the script's own words and punctuation and land on the spoken words.
2. **`caption.py burn` and `check`:** burns captions into the picture in V18's Space Grotesk Bold, and flags cues that are too fast to read, too long, overlapping or too wide.
3. **`caption.py verify`:** the check V42 could not run. It listens to the voiced track and reports, line by line, whether each cue-sheet line was actually spoken and how early or late it started.
4. **`screen.py fit`:** turns a landscape screen recording (from Cap or any recorder) into a 1080×1920 clip at a constant frame rate, with a blurred fill instead of black bars and an optional focus rectangle.

## What went in, and why

Licences were read on 2026-12-18 from each package's own files on PyPI and from each project's own licence page or README.

| Find | What it is | Licence, and commercial use | In V43 |
|---|---|---|---|
| **PocketSphinx** 5.1.1 | Speech recognition and forced alignment (CMU) | BSD-style for code and the English model inside the wheel. Commercial use allowed. | **Default engine.** It is the only engine whose model ships in its pip package, so it runs with no download. Weak at open speech, strong at aligning a script you already have. |
| **Moonshine** (moonshine-voice 0.1.6) | Small, fast on-device speech recognition | Code MIT. English models and all streaming models MIT. Some older non-English base models (Arabic, Japanese, Korean, Mandarin, Spanish, Ukrainian, Vietnamese) are under a non-commercial licence. | **Engine adapter, English only,** so the non-commercial models are never picked. Not run here (see below). |
| **Vosk** 0.3.45 (the engine inside Flambo) | Offline Kaldi recognition | Apache-2.0. The small and large English models are Apache-2.0. No Hebrew model. | **Engine adapter.** Not run here. Flambo itself is GPL, so only Vosk is used. |
| **Whisper** via faster-whisper 1.2.1 | The engine OpenWhispr and VoiceStudio both build on | faster-whisper MIT, CTranslate2 MIT, Whisper code and weights MIT. | **Engine adapter,** with `--language` (Whisper's language list includes Hebrew). Not run here. |
| **OpenWhispr** | Desktop dictation app (Electron) | MIT. | **Idea only.** It is an app, not a library. Its engines (Whisper, Parakeet) are what V43 uses directly. |
| **"Otter clone"** meeting notes | Meeting transcription app | Not checked: the screenshot does not say which project it is, and several go by that description. | **Left out.** The engines above do the same job. |
| **Cap** | Screen recorder | Mostly AGPL-3.0; only its `cap-camera*` and `scap-*` crates are MIT. | **Files only.** `screen.py` reads the MP4 or WebM Cap exports; no Cap code is in VideoStar. Use Cap as a separate app. |
| **VoiceStudio** | Voice cloning, dubbing and dictation studio | App AGPL-3.0. Its default voice engine (OmniVoice) is non-commercial. | **Left out of VideoStar.** It can only be used as a separate app. V42's Kokoro already covers narration. |

HyperFrames, Lottie and Kokoro narration are in V42 (PR #35) and are not repeated here.

## Commands

```bash
python -m pip install -r requirements-captions.txt   # pocketsphinx; FFmpeg must be on PATH

# Captions timed to the narration script (V42's cue sheet format)
python caption.py transcribe voiced.mp4 --script ../V42/cues-holdshort.json -o work/caps.srt
# Captions from speech with no script
python caption.py transcribe interview.wav -o work/interview.srt
python caption.py transcribe interview.wav --engine whisper --language he -o work/he.srt

python caption.py check work/caps.srt
python caption.py burn cut.mp4 work/caps.srt work/captioned.mp4
python caption.py verify ../V42/cues-holdshort.json work/voice.wav --report work/verify.json

python screen.py fit recording.mp4 work/screen.mp4 --focus 0,0,1280,720 --start 2 --end 9
```

`transcribe` writes `.srt`, `.vtt` and `.words.json` (the timed words) side by side. Engines other than PocketSphinx read their model from `VOSK_MODEL`, `MOONSHINE_MODEL` or `WHISPER_MODEL`; Moonshine and Whisper download theirs on first use when these are not set.

### Caption rules

At most two lines of 32 characters, which suits a 1080×1920 frame at the burn-in size. A cue ends at a full stop, before a pause of 0.6 s, or when the next word would not fit; when a cue is cut by length, the words after its last comma move to the next cue so a clause is not split. Each cue stays up at least 0.8 s and never overlaps the next. `check` flags more than 20 characters a second. All of these are settings in `CueRules`.

### What `verify` decides

For each line it takes the words heard between the line's start and the next line's start, and compares the best-matching run of them with the script. A line passes when at most a quarter of its words are wrong (`--max-wer`) and it starts within 0.35 s of the sheet (`--max-late`). Words heard after a line are shown but do not count against it.

## Measured on 2026-12-18

Linux container, Python 3.13, FFmpeg 6.1.1, pocketsphinx 5.1.1. The speech clip is the first 9.5 s of `two_cities.wav`, a reading of the opening of *A Tale of Two Cities* that ships in the moonshine-voice package (MIT); it is not in Git.

- **Script alignment:** all 24 script words timed, in order, in 0.66 s. Where open recognition heard the same word, the two timings agree within 0.15 s.
- **Captions from the script:** four cues, one per phrase, each starting on its first spoken word ("It was the best of times," at 1.17 s). `check` found no problems.
- **Open recognition:** 27 words in 3.6 s, with one word wrong in the first 24 ("that" for "it"). PocketSphinx gives no punctuation, so its captions break on pauses and length only.
- **Verify:** a true cue sheet passed all four lines (word error 0, 0, 0 and 0.17; starts 0.01 to 0.07 s late). Moving one line 0.8 s early failed it, and so did swapping one line for "it was the spring of hope".
- **Screen fit:** a 9.5 s 1920×1080 recording became 1080×1920 at 30 fps in 8.8 s; burning the captions onto it took 5.3 s.
- **Silence:** PocketSphinx "heard" the word "dog" in 1.5 s of digital silence. V43 now drops any recognised word whose audio is below −45 dBFS, and a test covers it.
- **Names:** PocketSphinx refused to align a script containing "Holdshort". Names the dictionary does not know are now split into words it does (Holdshort → hold short, VideoStar → video star), and anything else unknown is left out of the alignment.

## Tests

```bash
python -m unittest -v
```

41 tests. On 2026-12-18 with pocketsphinx, moonshine-voice (for the speech clip) and faster-whisper installed: 38 passed and 3 skipped (the Vosk, Moonshine and Whisper listening tests, which need their models). With only the standard library and FFmpeg: 30 passed and 11 skipped.

Set `VS_SPEECH_WAV` and `VS_SPEECH_TEXT` to test with your own clip, and `VOSK_MODEL`, `MOONSHINE_MODEL` or `WHISPER_MODEL` to run the other engines' tests.

## What this version did not check

- Vosk, Moonshine and Whisper were installed but never heard speech: their model downloads (Hugging Face, alphacephei.com and download.moonshine.ai) were blocked here. Their adapters are written to each package's documented API and give a one-line error when the model cannot be loaded. Run their tests where downloads work before relying on them.
- No Hebrew speech was tested. Of the engines here, only Whisper covers Hebrew.
- The captions were not tried on Kokoro's voice from V42, because the Kokoro model could not be downloaded here either.
- Captions were checked by pixel difference and one screenshot, not by a person watching the cut.
- None of this is legal advice. The licence notes say what each project's own files say.

Rendered video, audio, captions and `work/` stay out of Git (see `.gitignore`).

# VideoStar V11 • One cent over

Start with V11/case/Holdshort-V11.mp4 and captions.srt. Complete-V11.pdf includes the current study and the 74-page archive. For an anonymous first-view pilot use V11/viewers.md before disclosing the ending. For another agent supply video-art-direction/ and V11/field-guide.md. The separate V10 archive preserves its original evidence. No live charge or new Holdshort test run is claimed.

### Rebuild the film

Use a fresh writable copy of the assembled kit, Python 3.12, FFmpeg and ffprobe with libx264, and EGL with OpenGL 3.3. Allow at least 5 GB of working space. From V11 install requirements.txt in a virtual environment. Run these commands in V11.

    python src/sound.py
    python src/art_gate.py case/decisions.json
    python src/plates.py full
    python src/edit.py full
    python src/quality.py case/Holdshort-V11.mp4 --source source.json --profile production

The first command generates the score, effects and mix from the V10 voice. Full export overwrites the movie in the working copy. Plates are uncompressed RGB. Start with an empty plates folder after changing geometry, lights or camera. To retest cuts, render with python src/plates.py proof and python src/edit.py proof before full rendering. This replaces all three examples. Reassess and update the scores, approval flags and SHA-256 values in case/decisions.json before proceeding. The production plate pass assumes cut 334. Change that constant in plates.py if selecting a different edit. Never reuse scores after a change. For fresh metrics, run python V11/measure.py 334 from the kit root. To measure the control, copy film/case/Holdshort-V10.mp4 from archive/V10.zip to that root and pass 322. The script writes sampled JPGs into the working directory.

### Provenance and review

The camera, scene, voice and sound synthesis derive from the supplied Foundry project. The V10 handoff identifies the voice as Piper en_US-ljspeech-medium. Music and effects are procedural. Font notices are in V11/src/font. No third-party film frames, music or models were imported. The S08 example and 94 assertions across 57 fixture IDs refer to the V10 evidence at b094c7a. See case/source.txt inside V11 and the archived project. No new vendor calls were made. The review was an editorial self-review of sampled frames and automated measurements. Human listening, phone playback, rights clearance and viewer testing remain open. Do not treat this cut as cleared for publication.

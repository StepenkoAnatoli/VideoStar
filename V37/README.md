# V37 · First Light

One continuous 8-second performance study. An adult woman notices a butterfly, offers her index finger, lifts it from a flower, smiles and follows its departure. The 4:5 frame leaves space for both the hand and the face. No cutaways, captions or narration. This study isolates the anatomy problem in V36 before returning to repository stories.

## Run

From V37 on Linux with Python 3.12, EGL with OpenGL 3.3, FFmpeg with libx264 and AAC, curl and sha256sum, use a virtual environment and run

```bash
python -m pip install -r requirements.txt
bash fetch.sh
OPENBLAS_NUM_THREADS=1 python -m unittest -v
bash frames.sh
bash finish.sh
```

The renderer uses four processes with two Mesa threads each. Reduce jobs in frames.sh on smaller machines. Frames and audio are written to work. FirstLight-V37.mp4 is the 1080 × 1350, 30 fps result. The allowlist in .gitignore keeps downloaded assets and production media local. This version includes the mesh utilities it uses from V36, so no previous release checkout is required.

To inspect the neck and hand independently, run the following in a scratch environment. Each argument after width is a time in seconds and an optional camera azimuth in radians. Preview files overwrite /tmp/c0.jpg through /tmp/c3.jpg.

```bash
python stage.py 512 0,-.66 2.26,-.74 4.20,-.49 6.65,.62
```

## Motion and checks

- anatomy.py loads the full body, applies adult shape targets before computing joint pivots and constructs sparse skin weights and Catmull-Clark stencils. The 13,380 body vertices become 53,514 surface vertices. The head shares the neck topology.
- motion.py distributes the turn over three neck joints and the head. A two-link solve aims the right arm at a moving wrist target. Axial rotation is shared by the forearm segments. Each finger has its own curl. Cheeks and mouth corners deform before dual quaternion skinning.
- stage.py moves the eyes before the head turns. A fixed point on the subdivided index finger carries the butterfly from 3.75 to 6.77 seconds. This is animated contact with a scripted release. The butterfly does not simulate forces or grip.
- The tests sample all 240 frames for joint continuity, wrist rotation, finite coordinates, neck deformation, fingertip attachment and movement between frames. These are regression checks for this shot. They do not certify anatomy in other poses, prevent all intersections or measure acting quality.

## Review

The early pass exposed a roaming fingertip target, excessive wrist roll, eyes turning too far upward and a cropped face. The final pass fixes the contact vertex, shares roll along the forearm, limits eye travel and reframes the lift. The final encoded take measured 8.000 seconds for both streams, 240 video frames, 48 kHz stereo, -14.1 LUFS integrated and -3.0 dB true peak.

The strongest improvement over V36 is continuous anatomical motion through the turn. The skin still looks stylized. The tightly swept hair and costume move with the body. The hand remains posed and the smile uses a small set of controls. There is no motion capture, cloth simulation or physically simulated grasp. This is one authored study, not an automatic film generator.

[Research and design decisions](RESEARCH.md)

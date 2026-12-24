# Aidal: helps you manage your business

The sources of a 25 second film (1080 x 1920, 24 fps), kept as an experiment, not a package. The words were
approved first, then six still pictures, then the film was made. Paths point at the machine it was made on.

- `j1.py`, `j2.py`, `j3.py`: the paintings (FLUX.2 klein on the processor), every one made from the first picture of the owner; `j3` holds two repairs and the closed eyes for blinking.
- `papers.py`: orders, bills, staff plans and messages, drawn in code so that every word is real.
- `sheets.c`, `storm.py`: bent sheets of paper in space, with distance, movement blur and focus blur. Build: `gcc -O3 -march=native -ffast-math -shared -fPIC -o libsheets.so sheets.c -lm`
- `cut.py`, `look.py`: the cut-out of the man, colours and light, and the place of each sheet when all is in order.
- `film.py`: camera through the painting by distance, breathing, blinks, the storm, the freeze, the light, the order. `words.py`: titles.
- `voice.py`, `audio.py`: narration (Kokoro), music, wind, and paper sounds taken from where the sheets really pass.
- `render.py`: `python3 render.py FIRST LAST NAME` writes one part.

Learned: a paper may not cross the words or his face at the freeze; big depth steps bend straight lines next to a person, so keep the distances small where a door or counter meets him.
No tests were written for this folder. The film itself is not in Git.

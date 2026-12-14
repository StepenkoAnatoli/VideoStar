# V33 research and production choices

V32 put two speaking characters opposite each other and used the same four shot boundaries. To test story invention, hold the brief, aspect ratio and twelve-second runtime constant. Change the obstacle, price of helping, direction of movement and evidence that the stranger got home. This deliberately trades V32's dialogue exercise for narrated visual action. V32 remains the dialogue workflow.

## Story and performance

- [Pixar in a Box on stakes](https://www.khanacademy.org/partner-content/hass-storytelling/storytelling-pixar-in-a-box/ah-piab-character/v/stakes) prompted a practical question. What could the helper lose? Write the answer before modeling. Pip must return to the depth he fears, the mechanic loses power and the frog lets lunch escape. Make the consequence visible with sound muted.
- [Animation Mentor on staging](https://www.animationmentor.com/blog/tutorial-use-character-staging-to-guide-viewer-focus/) informs the use of isolated silhouettes and a single moving center of attention. Follow the cell through the transfer. Give the beetle a close shot between the two views that establish the geography. The swimming scene risks overlapping faces, so inspect the arrival frame separately.
- [Animator tips](https://content.animationmentor.com/pdfs/AnimationMentor_TipsTricks_EveryAnimator.pdf#page=55) informed preparation and recovery beats. The frog turns before the reach. Extend past the resting length and settle back. A stalled engine tries twice. The fish turns before descending. These are directed curves, with no rigid-body simulation.
- [Walter Murch on cutting](https://www.youtube.com/watch?v=s49Al2CMfTI) motivated an editorial test. A close shot should answer the emotional question raised by the preceding image. If it interrupts the audience's ability to follow the action, keep the action continuous or return to a wider shot sooner.

## Camera, palette and set

- [Blender cameras](https://docs.blender.org/manual/en/2.80/render/cameras.html) informed the vertical sensor fit. Store vertical field of view with subject-relative offsets. Derive focal length from sensor height for the export. The camera cuts are sampled at 24 fps. Avoid temporal blur across cuts.
- The [shot-scale dataset card](https://huggingface.co/datasets/szymonrucinski/types-of-film-shots/blob/main/README.md) suggested auditing shot sizes independently of scene type. Review the progression from pilot to chest insert to skyline, or frog to beetle to bridge. No classifier or dataset was downloaded.
- Starting points from the project's Wada palette exploration are 300 (coral and turquoise), 312 (amber and cool blue) and 320 (cream, leaf green and pink). Adapt the hues under environment lighting. Color carries a plot function in Spare, where cyan moves from one socket to the other. The [Poly Haven environment](https://polyhaven.com/a/studio_small_08) supplies specular reflections. The shared material path also loads [wood](https://polyhaven.com/a/wood_table_001).

## Reusable pipeline

- [OpenUSD](https://github.com/PixarAnimationStudios/OpenUSD) provided a reference for separating reusable geometry from time-varying transforms. Here a small JSON cast, local transform functions and per-frame sampling drive both EGL and Blender. No USD dependency.
- [FilmCrew Studio](https://github.com/mali90/filmcrew-studio) informed separating planning, rendering and assembly. The director authors the treatments. Local code checks diversity, synthesizes voices, renders geometry, assembles timed sound and writes an edit. No remote generation service.
- [VBench](https://github.com/Vchitect/VBench) separates dimensions of video quality. Keep stream checks, temporal checks, legibility and emotional judgment separate. RGB deviation can catch a blank frame but cannot judge performance. We run our own inexpensive checks and do not report a VBench score.

## Experimental limits

Timing differences and different cast signatures can reject obvious duplicates. A human or directing agent still needs to confirm that the plots differ and each answers the same brief. Testing three genres together confounds genre preference with execution. A subsequent revision of the same film is a closer comparison, though it still changes several variables. Audience response would require independent viewers.

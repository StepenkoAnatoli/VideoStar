# V26 research and production decisions

The V25 baseline uses a common oval skull, front-facing eyes, scarf, two raised paws and a returning visitor. The sprite has a distinct crest but shares that structure. Its prompt matrix checks selection, not narrative variety. Keep the fast shaded 3D primitives. Replace the rig, blocking and single continuous portrait camera. Target short, wordless, widescreen fables. The test is whether each choice and consequence can be understood without hearing a line.

## Character and performance

- [Disney visual development](https://www.disneyanimation.com/people/danny/) connects design, shape, composition and storytelling. Choose a load-bearing silhouette first. A single low wheel, two tall reverse-jointed legs and a long tapered swimmer should be separable in silhouette. Preserve recognizable features at each cut.
- [Pixar on articulation](https://graphics.pixar.com/library/HarmonicCoordinatesB/paper.pdf) describes a technique for controlling complex deformations. Our simpler alternative uses rigid mechanical parts, linked joints and phase-lagged body sections, without a deforming mesh. This makes the motion language depend on how the body is built.
- [CMU animation lecture](https://www.cs.cmu.edu/afs/cs/academic/class/15462-s10/www/lec-slides/lec23.pdf) and [the Animation Mentor weight study](https://www.animationmentor.com/blog/how-to-animate-weight-and-force-lifting-heavy-object/) inform timing. Lead a heavy stop with a lean and damp the rebound. Accelerate the runner into the mistake. Make the swimmer take time to turn. Test the action with sound off.
- [Animation Mentor contrast notes](https://content.animationmentor.com/pdfs/TipsAndTricks_Volume1.pdf#page=50) motivate contrasts between pursuit and stillness, light and extinction, a solitary figure and a group.

## From language to action

[DreamScene](https://arxiv.org/abs/2507.13985) separates scene planning and spatial construction. [MotionGPT](https://arxiv.org/abs/2306.14795) studies language and human motion tokens. Neither establishes a working nonhuman motion system for our hardware. We do not run either model. Use a local, inspectable plan with independent anatomy, surface, setting and ordered action choices. Bind the actor and target to shared space before framing. Validate causality and reject unsupported directions. Keep these decisions editable without editing rendering code.

## Direction

[Disney layout](https://www.disneyanimation.com/process/layout/) places cinematography and rough performance together. [Continuity editing](https://learnaboutfilm.com/film-language/sequence/) informs the shared screen axis and change in shot size. Cut from a problem to an eyeline or reaction, then widen for the result. Preserve direction of travel. Keep a common sound bed across edits and reserve a distinct accent for irreversible changes. Inspect the last and first frame at every cut.

Wada source combinations from the local color data guide proportions. 325 (da525d, fbe6a0, e2b540, 112f2c) gives the machine a dark setting and precious yellow light. 315 (f48067, f5ecc2, f3a257, bf5892) gives the runner a coral body, pale egg and apricot sky with deepened plum shadows. 345 (793327, bce4e5, 62c6bf, 6450a1) gives the swimmer an icy face, turquoise fins and violet depth, with warm markings. Lighting modifies all swatches. Check the three acts for separation in luminance as well as hue.

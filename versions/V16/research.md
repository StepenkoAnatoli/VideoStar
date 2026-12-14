# V16 research notebook

## A fixed story and three decisions

A six-cent job plus up to five cents of mandatory review can exceed a ten-cent ceiling. The amounts in this 24-second Holdshort example are simulated upper bounds. No new job or payment was attempted. The historical 94/94 local checks across 57 fixtures refer to [Holdshort b094c7a](https://github.com/StepenkoAnatoli/Holdshort/blob/b094c7a15221fd10bf256601d5266379f801f1d9/tests/holdshort_decisions.py). That line is historical context, separate from the film tests.

Three formats make the same explanation visible. Gauge turns the cost into an angular displacement on a brass dial. Offset the six so that the needle misses the engraving, mark the overrun in red and keep the brake clear of ten. Measure gives each cent equal height, with a horizontal boundary and an X on the last key. Retract the face and all child lettering as one piece so hidden prices disappear. Pip turns a required review into a second parcel. The postmaster can see the extra cost and signal a stop. That last treatment needs a close-up large enough to read both labels in the same frame.

## Scale and optics

[American Cinematographer on miniature photography](https://theasc.com/article/thunderbirds/) describes the difficulty of retaining depth of field on small sets. [Blender’s camera reference](https://docs.blender.org/manual/en/4.3/render/cameras.html) explains focus distance and aperture. [ARRI’s lighting handbook](https://www.arri.com/resource/blob/83996/409091c612f371b0c68b41d9dcb636db/arri-lighting-handbook-english-data.pdf) connects light level with usable aperture. The resulting miniature scale uses a five-centimeter modeling unit, 24 mm horizontal sensor, f/7.1 for Cycles and two warm sources with cool fill. Keep the pointer and scale, or both prices, legible together. Use the rear wall for depth separation. The real-time shader approximates blur from distance to the focal plane, implemented here as radial camera distance.

## Materials and light

[Burley on physically based shading](https://www.disneyanimation.com/publications/physically-based-shading-at-disney/) treats measured material behavior as a starting point. [Blender Principled BSDF](https://docs.blender.org/manual/en/4.3/render/shader_nodes/shader/principled.html) gives separate controls for metalness and roughness. [The Cook–Torrance lighting reference](https://learnopengl.com/PBR/Lighting) provides the microfacet terms. Bevels carry moving reflections along the edges. Brass has high metalness. Painted parts and labels retain diffuse lighting. The black pupils have separate catchlights.

The Blender scenes have three area sources, a world and reflective set pieces. The motion shader uses GGX, Schlick Fresnel, geometry attenuation, a studio reflection map, filtered key-light depth comparison and three directional approximations. Only the path-traced render calculates full scene interreflection. The renderers differ in contrast and indirect illumination. The change is confined to the credit transition.

## Acting and contact

[Pixar’s acting-with-contact memo](https://graphics.pixar.com/library/CartoonCollision/paper.pdf) discusses the problem of floating performances. [Blender bone parenting](https://docs.blender.org/manual/en/3.1/scene_layout/object/editing/parent.html) describes attaching geometry to individual bones. Pip is a rigid toy. The body controls the head and wings. Eye and bill controls inherit head motion. The signal has its own bone. The revision adds anticipation before the drop, a nod on contact, a wing lift 0.35 seconds before the sign begins moving and a recovery after the decision. The second parcel has a keyframed damped response. Check the ribbon clearance from the actual exported vertices in insert.py. The test covers the two ribbons only. No rigid-body solver is involved.

## Render budget and finishing

[Cycles sampling](https://docs.blender.org/manual/en/4.3/render/cycles/render_settings/sampling.html), [performance](https://docs.blender.org/manual/en/4.3/render/cycles/render_settings/performance.html), [light paths](https://docs.blender.org/manual/en/4.5/render/cycles/render_settings/light_paths.html) and [denoising](https://docs.blender.org/manual/en/4.3/compositing/types/filter/denoise.html) informed the CPU test. Blender 4.3.2 ran without OpenImageDenoise on the original worker. A twelve-sample Gauge portrait took about 13 seconds including saving. Repeating that cost across 576 frames would take about 125 minutes per cut. The rebuilt Pip portrait took 45 seconds with other rendering jobs active.

Render the 492 moving frames of each cut from evaluated Blender meshes at 1080 × 1920. The closing 84 frames intentionally hold a full-size Cycles portrait. Use up to 12 samples, four bounces, [AgX](https://docs.blender.org/manual/en/4.3/render/color_management.html), mild median filtering and a dark overlay. Composite text last. The editable scenes retain the full animation and a 32-sample starting point for offline work. Check temporal stability before using a full Cycles render.

## Evidence and limits

[Netflix’s perceptual quality work](https://netflixtechblog.com/toward-a-practical-perceptual-video-quality-metric-653f208b9652) distinguishes measurable degradation from the human experience. Here the checks detect missing volume, inadequate camera and object movement, absent lights, a missing rig, scene mismatches, repeated frames and inconsistent decoded crops. The V15 cuts serve as negative controls. Tests are tailored to these sets. Editorial review still covers framing, highlights, apparent scale and the transition to the portrait. No retention or comprehension data was collected. Randomize which cut viewers see first, play it muted and ask them what stopped the job and how much the two parts cost. Record unaided recall before any replay.

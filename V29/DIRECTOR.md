# From one request to a directed film

An agent reading this file is the director. The user can give the overall intent in plain language. Turn that into an editable production plan. Ask only for missing facts that affect truth, rights or the intended action. Do not ask the user to write JSON.

## Example assignment

> Make a premium 24-second vertical ad for an offline trail navigator. Make bad weather feel real. Show why its control matters. End quietly.

Write a one-sentence viewer question. Pick the object that will answer it. For this example, a viewer sees an unfamiliar dial under rain, then a device, a saved bend, a turn, the landscape and a quiet product reveal. Decide what must be legible without sound. Identify what is a fictional product or staged example before writing a claim.

Plan three different openings. Try a decision, an exception and a physical mystery. Sketch the first frame and the shot that answers each one. Choose the one with the best visual evidence. Build the set once, then move its parts. Keep position, travel direction and light continuity across views. A texture swatch does not make a new story.

## Choose the production path

1. For a close match with one of the established sets, use the starter in README.md. Inspect every line, revise copy, edit the camera path and set the illustrated values. Preserve arithmetic and example labels. The starter recognizes a small vocabulary.
2. For a new subject, generate example.py's plan locally, then write a new assembly JSON using its structure. Replace the object hierarchy, materials, animation, shots, voice and copy. The example demonstrates four different rings using a common parent. A new assembly does not require a new Blender script. The agent is responsible for translating intent to the scene. The renderer does not call a language model.
3. Import a trusted, self-contained product GLB when available. Use a record like `{"id":"product","kind":"glb","asset":"device.glb","at":[0,0,1],"size":[1,1,1]}`. Put the file beside the plan and check its rights and scale. Use separate files or named joints for controls that need independent motion. Check surfaces in a macro view. The importer suppresses source cameras and lights. It does not supply automatic rigging.
4. If the request requires a new capability such as complex human performance or a real fluid solver, budget that work explicitly. Never silently substitute the nearest preset.

## Direct the clock

All six shots occupy four seconds each. Inside each beat vary entrances, action and holds. For every shot define [camera start, camera end, aim start, aim end, focal length in mm]. Positions use XYZ with Z up and the default front at negative Y. Every camera moves on an eased segment. The aim point is also the focus plane. Use a wider view to establish geography, a detail for the causal action and a stable read for the end.

An assembly uses named materials with a six-digit hex color without a leading hash, optional rough, metal, bump, coat and lit. Use wear set to true for stylized fine scratches and a procedural fingerprint pattern in roughness. Parents precede children. Angles use degrees. Box dimensions are half extents. A cylinder takes radius and half height, a ring takes radius and tube radius, a sphere takes three radii. A line takes points and a scalar radius. Light records use color, energy, scalar size and optionally aim. A label takes text, size and a rotation. Motion maps at, rotate or scale to pairs of seconds and three-component vectors. Check that fast parts have clearance.

Write six entries in script keyed 0 through 5, each containing [spoken caption, on-screen title]. Provide six short kickers. Use offsets for pauses. Keep each line short enough to speak in its beat. Check the pronunciation of amounts and product names. Use music set to field, paper or cost for the score. For a new sonic identity, change the motif and moments in score.py. The reference cases use synthetic English voices. Always request a human listening check before client approval.

## Proof and revision

Run check and proof before produce. Inspect the opening action and detail frames. Verify the amount, silhouette, clipping, action contact, exposure and subtitle space. Mark risky motion with inserts, each [zero-based shot, first frame, last frame] inclusive at 24 fps within that shot. For example [3,0,95] directly renders the whole fourth shot. Recheck several frames before and after a moving label or contact. Compare the decoded film with its prior version. A hash binds a decision to a particular export.

Choose a winner on audience fit, opening, proof, camera, movement, sound and finish. Change one causal beat and its consequence. Save the old cut for comparison. Distinguish a working edit from an approved master. Keep all exports and source assets outside GitHub.

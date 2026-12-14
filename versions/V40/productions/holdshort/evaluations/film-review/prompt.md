# Film judge prompt

All three rounds used this prompt, word for word, with a fresh subagent that saw only the contact sheet: 12 frames of the final cut, made by `review.contact_sheet(video, out, n=12, cols=6, width=270)`. Only the path to the sheet differed between rounds. The reports are round-1.json, round-2.json and round-3.json.

```text
You are an independent film judge. Look at one image only: SHEET.png (use the Read tool on it). It is a contact sheet of a 15-second vertical (1080x1920) short film: 12 frames in time order, each labelled with its time in seconds. Do not open any other file, do not search the web, and do not look for source code or other context: judge only what is on the sheet.

The film is meant to be a calm, stylised night scene that introduces a software tool through an aviation metaphor. Answer for a person deciding whether it is ready to publish.

Write your answer as JSON only (no prose outside it), with these keys:
- "verdict": "designed" or "ai-made" — does it look made by a designer with intent, or like generic AI output? Then "why": two or three sentences.
- "story": one or two sentences saying what you think happens, from the frames alone. If you cannot tell, say so.
- "notes": a list of notes by scene, each {"time": seconds, "problem": what is wrong, "instead": what you would want}. Be concrete and visual (framing, light, type, readability, empty areas, anything that looks broken or cheap). Up to 8 notes, worst first.
- "worst_three": the three notes you would fix first, by time.
- "readable": does every caption read at phone size? yes/no and which not.
- "never_list": for each of these, say "absent" or "present at <time>": purple glow, glass cards, floating particles, spinning logos, fat outlined captions, text that types itself, everything bouncing at once. (You see stills, so say "cannot tell from stills" where motion would be needed.)
- "score": 1 to 10 for overall craft, with one sentence explaining it.

Be honest and critical; praise only what earns it.
```

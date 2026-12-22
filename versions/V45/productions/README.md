# Films made with V45

All three come from one chat on 2026-12-22, in this order. The owner's words after each one led to the next, and to V45.

| Film | Made of | The owner's words | What is here |
|---|---|---|---|
| [buy_and_train](buy_and_train) | Code, 18.9 s, portrait | "Make it more cinematic. It should be cinema and you made it boring" | V40 film spec, scene, sound |
| [make_grok_better](make_grok_better) | Code, wide | "Yes go aheah", to a version with real footage | V40 film spec, 10 scenes on V45's `cinema.js` and `person.js`, sound, narration |
| [imagine_grok](imagine_grok) | 14 generated clips and black, 50.5 s, wide | Before it was made: "it's not about telling Elon on what to do but to try to show vision" | Brief, shots, exact prompts, sound, film spec, record of the footage |

`imagine_grok` is the delivered trailer rebuilt in V45's form, with the same clips and cuts. The titles, narration timing and music are V45's own, so it is not the same file (see "What V45 found" in the [README](../README.md)). Its `prompts_as_sent.json` has the words that made the clips; `shots.json` says the same with one description for each thing that recurs, and has not been sent to a model. The storyboard has no recorded approval, so `cut` refuses this film until the owner gives one.

**Do not publish the first two as they are.** V45's flash check marks `buy_and_train` in its first second, and in `make_grok_better` as it was delivered the lightning at 0.25 and 2 s and one more place at 16.5 s. The lightning is fixed here; the `row` shot, where bright chips rush past, is still over the limit.

The footage is outside Git. `media/media.json` holds each clip's SHA-256, so a copy can be checked. `light.py` made the `dawn` clip from the one the model returned.

The two code-made films are V40 films and are cut by V40, from `versions/V45`:

```bash
python productions/make_grok_better/narrate.py MODELS        # the folder with the Kokoro files
python -c "from director import ROOT; from studio import cut; print(cut.make('productions/make_grok_better/film.json', 'preview', 'work', root=ROOT)['master'])"
```

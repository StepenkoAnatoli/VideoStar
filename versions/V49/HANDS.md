# Hands that are right, and how that is measured

The owner asked on 2 January 2027 for a film in which nobody has six fingers, in pictures and in movement. This file says what "solved" means, and what every attempt gave, the failed ones too.

## Solved means

1. **Caught:** of 100 painted hands that are wrong, at most 5 pass the check, and at most 20 of 100 right ones are named for nothing (a hand painted again costs about a cent). Counted on at least 100 wrong and 100 right hands painted by the film's own painter.
2. **Pictures:** at most 5 of 100 hands in the pictures that go into the takes are wrong.
3. **Takes:** at most 5 of 100 hands are wrong, looked at in eight moments of every take, wherever half of the hand is seen.
4. **Faces:** in the same moments at least 95 of 100 faces are still the person of the portrait.

A hand is wrong if it has more or fewer fingers than can be seen from there, two grown into one, one bent where there is no joint or the wrong way, or one far too long.

Hands drawn from the body model itself have a known truth, so that they can be counted by the thousand, for nothing. A number from them is a hint. Only painted hands decide.

## Attempts

| | What was tried | On what | Result |
|---|---|---|---|
| 1 | A free hand reader (MediaPipe landmarks): is it sure, are the bones of human length? | 2422 hands of generated pictures (AbHuman) | 0.59, where 0.5 is chance: names 57 of 100 wrong ones and 44 of 100 right ones. Dropped |
| 2 | The assistant that runs the film reads the sheet: every hand beside the hand of its figure | 48 hands drawn from the body model, 25 of them wrong, many only a little | 19 of 25 wrong ones named, 1 of 23 right ones. Far better than any program so far, and still not 95 of 100 |
| 3 | Anime, bodies led: the figure's own hand instead of the painter's (`film/close.py`) | two clips of figures whose hands were melted on purpose, `duck` and `charge`, 9 moments and 4 hands each | every hand that is seen has the fingers of the model. What is left are small remains of the old outline beside some hands |
| 4 | The same on whole led shots over coloured walls, every hand painted up to 4 cm beside its place | 276 hands in 6 shots | 4 stayed as they were painted and were named. The rest got the model's hand in the colour of the skin; some keep a smudge at the cuff |
| 5 | A small network that compares two pictures, the figure's hand and the painted one | 24,000 pairs to learn from, 2000 to be asked about | learned nothing in two rounds: in windows of 128 pixels a finger was 5 wide. Given larger hands instead, see 6 |
| 6 | The same network with hands twice as large, which also learns where each finger is and where the fault lies | 14 rounds on 24,000 pairs, asked about 2000 others | 0.85, where 0.5 is chance: names 63 of 100 wrong ones with 10 of 100 false alarms, 75 with 20. One finger too many is its weak side (33 of 100), one far too long its strong one (92). The last two rounds brought nothing more |
| 7 | Both eyes, 2 and 6 together: a hand is named if either names it | the 48 hands of 2 | 22 of 25 wrong ones, 4 of 23 right ones. The false alarms are within the mark, 3 in 25 still pass where 1 in 20 may |

## Where this stands, 2 January 2027

- Anime, over led bodies: the hands come from the model, so that nobody needs to count. Shown on stand-ins, not yet on a take of the real painter.
- Realistic films: no check reaches 95 of 100 yet, and a hand in a moving take is not repaired. Next, and only on a card: each hand and face made again in a large window of its own, led by the figure's hand, and more rounds for the network, with painted hands among its examples.

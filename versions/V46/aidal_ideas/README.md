# Three ideas for Aidal

Trial films, each from a script written and checked with [the script writer](../writer/README.md). Experiments, not a
package: paths point at the machine they were made on, and no tests were written for this folder.

| Film | The idea | How |
|---|---|---|
| `second_job/` | He opened a shop to make bowls; nobody told him it came with a second job | New words, titles, sound and a new last shot on the pictures of [aidal_manage](../aidal_manage/README.md) |
| `night/` | 3:07. The questions of the business write themselves on the dark, and are answered | Two aligned paintings of one face (worry, peace), handwriting and print drawn in code |
| `one_moment/` | "One moment, I'll ask", and there is only himself to ask | Three paintings of one man in one room, cut out and put together |

`painted/klein.py` paints them. On a processor without AMX it now uses 8-bit whole numbers with one scale for each row
and a second pass for the narrowing layers: about 15 times faster than emulated bfloat16. Without the row scale and the
second pass the result was noise (97% off; with them 2.6%, measured on one small input).

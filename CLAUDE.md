# Working in VideoStar

## Layout and checks
- Work in the version folder the task names. Leave earlier `versions/VN/` folders as they are; nothing else goes at the top level (README "Layout").
- Run the tests of the version you changed, as its README says. For the `videostar` package in `versions/V38`: `cd versions/V38 && python -m unittest -v`.
- Keep rendered video and audio out of Git. Check the checksums and downloads before calling a package ready.

## How to work
- Start from the goal and what would prove it done, then take the smallest complete path. For work across several files, write the steps, each with its check, before the code.
- If the request is unclear in a way that changes the result, ask once. Otherwise take the reasonable default and say which.
- Change only what the task needs: no drive-by refactors, reformatting or extra features. Remove only what your own change made unused.
- Fix a bug by first writing a test that fails on it.
- Write "passes", "fixed" or "done" only after the tests of the version you changed pass on your final changes in this session. Otherwise report the failed or unrun tests and how to run them.
- Never invent facts, files, APIs, scores or results. Mark what you inferred.
- Other sessions may be working here: use your own branch, check the working tree before editing, never force-push, and never overwrite or discard changes you didn't make. Delete or rename tracked files only when the task needs it.
- After 3 failed attempts at one fix, stop and report what you tried and the cause you suspect. When blocked, name the blocker and the next best option.
- Open pull requests as drafts; the owner has each one reviewed and merges it. Finish with the result, decisions made without asking, the commands run with their last line, and what is still unverified.

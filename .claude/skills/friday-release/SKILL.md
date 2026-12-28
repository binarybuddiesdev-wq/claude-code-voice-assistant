---
name: friday-release
description: Use when the user asks to commit, push, publish or release the voice assistant, or asks whether everything is up to date before a push. Covers tests, guides, change list, pictures, the check for private data, and the question which branch.
---

# Pushing a change

Only for a change that the user asked to commit or push. "Build it" is not "push it".

1. **See what goes along.** `git fetch`, `git status`, `git diff --stat`, and whether `origin/main` has moved. Something in it that you did not make: ask first.
2. **Which branch?** When the user has not said it, recommend one with the reason and wait: `main` for a finished change, a new branch for a risky or half-finished one.
3. **Checks:** `venv\Scripts\python tools\check.py`: the code checker and every test. All has to be good. Never skip a hook (`--no-verify`) or a test to get through.
   `friday-review` first: its list always, the whole of it for everything that is not small. What it finds is fixed, or the user has decided to leave it.
   Then `friday-security` over everything that goes along, for every change of code, a library, the page or the workflow. A proved finding of high weight stops the push.
4. **Guides, mandatory for every push of code.** Read every file of `git ls-files "*.md"`, do not only search: `README.md`, `CLAUDE.md`, `docs/*.md`, and each skill in `.claude/skills`. The tests notice a missing command or file, but not a sentence that is no longer true.
   - `CHANGELOG.md`: a new part at the top, in plain words. Give the part below it the short number of its commit.
   - `docs/HISTORY.md`: only for a larger change, with the reason, and with what was tried and dropped.
5. **The app, mandatory, too.** Does the change need a switch, a text, a line in the History (`EVENTS` in `rules/events.py`) or the Help page? **Pictures: only when this change made the app itself look different**
   (`git diff --stat` shows something in `friday/ui`, or a text of a page changed). Then only the pages that changed: run `venv\Scripts\python tools\pictures.py help today` (it opens no window), and look at each new picture. Otherwise leave them.
6. **Private data.** The checks find your user name, addresses and keys, but not other people's names or what somebody said. Look through the whole diff, new files included, for the user's name, mail address, folder names, keys, recordings, and anything from
   `%USERPROFILE%\.friday-voice`. Sample data only.
   **A new version?** The user decides on the number. `VERSION` in `outside/state.py`, the title of its part in `CHANGELOG.md`, the line in `README.md`, and after the commit a tag: `git tag -a v0.9-beta -m "..."`, pushed by its name.
7. **Commit.**
   - Add the files by name, not with `git add -A`, and read `git diff --staged` once more: that is what goes out, not what you remember.
   - One matter for each commit. Two that have nothing to do with each other are two commits.
   - The subject says in one short line what the user notices, without a kind in front (`fix:`, `feat:`). Below, after an empty line: why, and what was measured. Not how; that is in the diff.
   - More than one line goes in through a file (`git commit -F`), because quotes, `$` and `!` get damaged behind `-m`.
   - A hook says no: put the cause right and commit again.
8. **Wait for the other reviewer.** For code, never push in the same command as the commit: the plugin `security-guidance` looks at the commit first, see section 6 of `friday-security`. What it finds is fixed before the push. Then `venv\Scripts\python tools\reviewed.py`; `.githooks/pre-push` refuses a push of code without it.
   Tell the user that you are waiting for it, about two minutes.
9. **Push.** Then compare `git rev-parse HEAD origin/<branch>`: they must be equal.
10. **Afterwards.** The push starts the check "tests" on GitHub. Look at its result, about two minutes later: with `gh`. Without it tell the user to look at the Actions tab; open a browser for it only when the user has said yes to that, because it uses up their plan.
   A red cross there is a fault to fix, also when all is good here: it stayed unseen for eleven runs once, and for nine another time. **The work is not finished before that run is seen green**, by you or by the user: ask for it, and begin nothing else before. Write no "should be green".
   - Green on every Python version: `venv\Scripts\python tools\reviewed.py --green <address of the run>`. Without that note `.githooks/pre-push` refuses the next push.
   - Red: read the log, make it fail here with the same message, repair only that, note `--red "what failed, and how it is repaired"`, push, and look again.

## A finished version for everybody

A push to `main` reaches nobody who uses "Check for updates". They get only what is published on GitHub as a release, signed. Only when the user wants one:

1. The number: `VERSION` and all of "A new version?" in step 6. A higher one each time, or nobody is offered it. The bold beginnings of the points in its part of `CHANGELOG.md` are what users read in the app.
2. `venv\Scripts\python tools\try_update.py` has to be good, then commit, review and push as above.
3. **Only the user**, in their own terminal, because a password is typed: `tools\release.py key` once and for all (then commit `update.pub`, the public half), and `tools\release.py make` for each version. Never ask for that password, never open or copy the secret key.
   It lies in `%USERPROFILE%\.friday-voice-release`. When it is lost, no installed copy can be updated any more; when somebody else has it, they can send a program to every user: then say so in public at once.
   For people without Python also `venv\Scripts\python tools\installer.py <Python's small package>` from the same commit; try it as `friday-test` says, and publish its fingerprint with it. GitHub can build it, too (Actions, "build installer", or a pushed `v` tag): it publishes and signs nothing.
4. The user publishes the four files as the tool says, and the setup file beside them: not as a pre-release, and as the latest one. The repository has to be public. Then "Check for updates" in a copy that did not come from Git.

Report what was updated in the guides, the skills and the app (or that nothing had to be), what was pushed and where, the number of tests, and what nobody has tried with a real microphone yet. If the assistant was off before, it is still off.

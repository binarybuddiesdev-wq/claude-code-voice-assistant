---
name: friday-test
description: Use when testing a change in the voice assistant, writing or changing one of its tests, deciding what has to be tried before a change is called finished, or when a test fails or says "all good" while the assistant does not work. Says which check a change needs, and what a test cannot show.
---

# Testing the assistant

## What changed, and what it needs

`venv\Scripts\python tools\check.py` always, in the end on the finished change. For guides and skills alone `--quick` is enough. And also:

| Changed | You | Only the user |
|---|---|---|
| Limits in `wake.py`, `speaker.py`, `turn.py`, `group.py` | Measure with real sound, both sides, see `friday-change` | Call and talk as usual |
| A spoken command, `stt.py` | The real speech model on real sound: it writes "ternof" for "turn off" | Say it, also short and fast |
| `sending.py`, `window.py`, `recording.py` | All tests about keys and questions | Words already in the box; another window in front; a permission question open |
| `listener.py` | `friday off`, `friday on`, the log | Call, pause, plug in a headset, after sleep |
| `hook.py` and what it loads | Start it as Claude Code does, through `friday/run.py` with JSON, in a copy. Measure the time. It is live at once | One typed and one spoken message |
| `permission.py` | One case that must be refused for each that is allowed: links, other computers, disguised names, a path that cannot be read, a command that prints more than one file | A yes and a no by voice |
| `app.py`, `ui/` | Every page in a browser without a window, in each look and text size | The window opens, its buttons work |
| A saved file or a setting | "What people have saved" in `friday-change`; `test_saved_data.py` | |
| `shim.py`, `startup.py`, `install.cmd` | In a copy | A double click; signing in to Windows again |
| A library | `friday-upgrade` | The table there |

## What a green test does not prove

The microphone, windows, key presses, Claude Code's box and the online voices are stand-ins in the tests. A green test shows that the assistant does the right thing **if** they behave
as we think. It does not show that a key arrives, that a sound is heard, or what a model really writes. Group mode was never tried with several real people.

## Writing one

1. `FRIDAY_HOME` is set before the assistant is loaded: import from `test_friday`, as the other files do. Never the user's own folder.
2. **See it fail first, and for the right reason:** read the message. An error in the test itself looks like a success.
3. Say in the name what the user gets: `test_a_friend_cannot_switch_it_off`.
4. Test what comes out (a key, a word, what Claude is told), not how it is done inside.
5. For everything about safety also the bad ways: a missing file, a damaged one, one in use, an error in the middle, a result that comes late.
6. No waiting with `sleep` for something that can be asked for; no internet; no real key.
7. Put back what you changed: `addCleanup`. A temporary folder that stands for a project gets its real name, `Path(tempfile.mkdtemp()).resolve()`: on GitHub it is a short one (`RUNNER~1`), and the assistant refuses those.
8. Proof that a test guards something: break the program in a copy, and see the test fail.

## Lines that no test runs

`tools\run_tests.py --lines` shows for each file how much of it the tests run. `LEAST` in that file is the floor, highest for the parts that decide who may do what. A floor, not a goal: a line that ran is not
a line that is right, and tests that only push the number up are worse than none. Lower no number to get through. When a part has clearly become better, raise it.

## Telling the user

- What you ran, and its result. What was skipped is called skipped, never good.
- What only they can try, as short steps.
- "It was broken before" needs a proof: the same test in a fresh copy of the last commit.
- The same fault still there after two tries: stop, say what you know, and look for the cause again.

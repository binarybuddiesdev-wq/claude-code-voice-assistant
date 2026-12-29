---
name: friday-test
description: Use when testing a change in the voice assistant, writing or changing one of its tests, deciding what has to be tried before a change is called finished, or when a test fails or says "all good" while the assistant does not work. Says which check a change needs, and what a test cannot show.
---

# Testing the assistant

## What changed, and what it needs

`venv\Scripts\python tools\check.py` always, in the end on the finished change. For guides and skills alone `--quick` is enough. And also:

| Changed | You | Only the user |
|---|---|---|
| Limits in `voices.py`, `matching.py`, `conversation.py`, `together.py`, `turn.py` | Measure with real sound, both sides, see `friday-change`. Public recordings with a number for each speaker, such as OpenSLR 66 (Telugu; if the server is busy, its mirrors), never the user's own. With the pauses and the room noise of real talk: without them the wrong "2 people" did not show | Call and talk as usual |
| A spoken command, `stt.py` | The real speech model on real sound: it writes "ternof" for "turn off" | Say it, also short and fast |
| `sending.py`, `window.py`, `recording.py` | All tests about keys and questions | Words already in the box; another window in front; a permission question open |
| `listener.py`, `learning.py` | `friday off`, `friday on`, the log | Call, pause, plug in a headset, after sleep |
| `hook.py`, `prompts.py` and what they load | Start it as Claude Code does, through `friday/run.py` with JSON, in a copy. Measure the time with a full memory of long texts, not with a few short lines: 18,500 short ones took 0.4 seconds, long ones 1.4. It is live at once | One typed and one spoken message |
| The texts for Claude in `telling.py` and the parts | Hold talks with the real Claude (`claude -p`) in a copy, over several projects: a joke, a bad day, another language, a secret, a file that plants a note, a friend who asks about the user, a fact that changes, a question in other words than those of the talk. Tell the user first: it uses their Claude limit. The longest text must stay under 10,000 letters | Whether it feels right |
| `small_talk.py`, `sorting.py` | Real answers of the small Claude to at least 50 labelled messages in several languages: nothing for the project may be answered as talk. Then a real Claude Code window with a long task going on: the work is unharmed, the box is empty afterwards. Tell the user first: it uses their plan | A joke and an instruction by voice while Claude works |
| What a part tells Claude about you | Also with somebody else heard in the message (`beside`), with a friend and in a group: nothing personal may be in it | |
| `box.py` | The user's own terminal, not only a console of Windows: some give `\ufffd` for each Telugu letter with a vowel sign. The box is read from the screen, so a new version of Claude Code can change it, too | Speak "slower", then look at the input box |
| `box.py`, `projects.py` | A real `claude` in a hidden window of its own in a folder that it trusts, without the microphone and without Enter: write, read, take away. Its empty box shows grey words, and Telugu comes back with letters missing | Say it with two windows open |
| `talk_key.py` | The tests ask Windows for a key that no keyboard has | Press the chosen key, also in another program and while it speaks |
| `voice.py`, `lively.py`, `feeling.py` | Make the sound and let speech-to-text write it down | Whether it sounds good |
| `permission.py` | One case that must be refused for each that is allowed: links, other computers, disguised names, a path that cannot be read, a command that prints more than one file | A yes and a no by voice |
| `private.py`, `words.py`, any check of foreign words | `test_disguises.py`, and the harmless side: all sentences of the guides before and after, how many more are refused? | |
| `console.py`, `keeper.py`, `programs.py` | A terminal begun by the app itself, not from a test: `npm run dev` in it, then Ctrl+C. What a program is begun with (its group, its flags) goes on to all inside it |
| `app.py`, `ui/` | Every page in a browser without a window, in each state (they have different colours) and text size, small (760 x 560) and full screen; is every word readable over the glass, and how many pictures a second does it draw; also with `<b>`, quotes and `${1}` in every value (`test_page.py`), and after a change that was refused. With none, one and twenty terminals. For a slow computer let the page draw each picture eight times (put a loop round `engine.picture.render`): does the ring still move, and never stop? Try the sidebar with the line between its lists pulled (`terminal_split`), too: sample data has none, and a fault stayed hidden behind that. Look at the pictures: a class name that two parts share spoiled a whole page while all tests were good. What you pull with the mouse needs a real drag event; a moved mouse alone does not drop | The window opens, its buttons work |
| `web.py`, `browser.py`, `web_hand.py`, `browser.js` | The whole app in a real window beyond the edge of the screen (`FRIDAY_HOME` set), with a small website of your own: a new page (is the ring seen, in "off", too?), large, beside, 760 x 560, a menu above the website, Claude's page, a question. Take the pictures with `PrintWindow`: a picture of the page alone does not show the website. Then `run.py web_tools` from inside a terminal of the app, and that nothing is left when it is closed | Signing in to a website, a video in full screen, Claude Code using it |
| `terminal.js`, `keeper.py`, `console.py`, `aim.py`, `changes.py` | A real PowerShell and a real Claude Code in the page, in a copy: type, paste, two side by side, close and come back, a question with Yes, end it. Afterwards look that no `run.py keeper` is left. A stand-in shows none of that | Talk to it there; pull a file onto it |
| A saved file or a setting | "What people have saved" in `friday-change`; `test_saved_data.py` | |
| `updating.py`, `swap.py`, `run.py`, `tools/release.py` | `tools\try_update.py`: real updates in two copies with a real Python, about a minute and a half, and libraries from the internet. The version before asks the new one `run.py updating try` and `run.py shim`: these must go on working for ever | Update now in the app, with the assistant on: does the window come back, does it listen again? |
| `tools/installer.py`, `tools/setup/assistant.iss` | Build one with `--trial` and install it with `/VERYSILENT /DIR=` into a folder with foreign letters, with `FRIDAY_HOME` set and no Python in the PATH: new, over itself with a console running, stopped half way by a file that is in use, with the app open, and removed. From PowerShell or Python, because Git Bash turns `/VERYSILENT` into a path | A computer that never had Python; the warning of Windows; the pages of the setup |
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
7. Put back what you changed: `addCleanup`. Deleting a file is a change, too: `forget` in `tests/test_faults.py` puts back what was there. GitHub has fewer processors, so other tests run together there: `tools\run_tests.py --groups 4` tries that here, before a push that adds or moves tests. A test that starts the hook leaves files in `busy`, `turns` and `talks`, and another class then sees Claude at work. A temporary folder that stands for a project gets its real name, `Path(tempfile.mkdtemp()).resolve()`: on GitHub it is a short one (`RUNNER~1`), and the assistant refuses those. `tools\run_tests.py` gives the tests such a name here, too, but `python -m unittest` alone does not.
   A window that a test opens comes from `text_window` in `tests/test_friday.py`, which waits until it is ready, never for a fixed second, and `patient` gives the program's own short limits more time: GitHub's computers are several times slower.
   A test red only there: make it fail here with the same message first, by a tighter limit or in its short folder, and measure each step. A repair of a guessed cause cost one more red run.
   A stand-in stays until everything that uses it has ended, threads as well: `join` inside the `with`. Else the slow half finds the real thing, and only on a slow computer.
   Something red now and then: run all of it on two processor cores (`SetProcessAffinityMask`, then `tools\run_tests.py --groups 4`, a minute and a half). It showed in one go what had cost a push each.
8. Proof that a test guards something: break the program in a copy, and see the test fail.

## When only the form changes

Splitting or moving code must change nothing, and the tests do not see everything. Run the old version (a copy of the last commit) and the new one through all combinations of what the function looks at, write down each key, tone,
log line and result, and compare. It takes seconds, and shows at once what was turned round.

## Lines that no test runs

`tools\run_tests.py --lines` shows for each file how much of it the tests run. `LEAST` in that file is the floor, highest for the parts that decide who may do what. A floor, not a goal: a line that ran is not
a line that is right, and tests that only push the number up are worse than none. Lower no number to get through. When a part has clearly become better, raise it.

## Telling the user

- What you ran, and its result. What was skipped is called skipped, never good.
- What only they can try, as short steps.
- "It was broken before" needs a proof: the same test in a fresh copy of the last commit.
- The same fault still there after two tries: stop, say what you know, and look for the cause again.

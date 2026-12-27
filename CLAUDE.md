# Instructions for an AI assistant working on this project

This is a Windows voice assistant for Claude Code, written in Python. Everyone gives it a name of their own, so call it "the assistant" in guides, texts and commits.
Only its command and folders are called `friday`: renaming those would break what people have installed. `README.md` lists the guides; `docs/HOW-IT-WORKS.md` explains the parts and files.
The user may speak Telugu mixed with English, and prompts may come from speech, so read odd words by their sound.

## Setting it up on a new computer

Follow `docs/INSTALL.md` in order and check each step before the next. What you can do, and what only the user can:

1. Check, without changing anything: `claude --version`, `py -3 --version` (3.12 or newer), `git --version`, that the folder is in its final place,
   and that it is not in OneDrive.
2. You may run `.\install.cmd --files-only` in PowerShell. It only creates `venv`, installs the libraries and renews an older `friday` command. Allow it several minutes. Then run the tests.
3. **The user must double-click `install.cmd` themselves.** It asks questions and records their voice, so it hangs when you run it. Tell them the
   questions beforehand: the wake name, 20 seconds of speech, start with Windows.
4. The user must also allow the microphone in Windows and sign in to Claude Code with a claude.ai account.
5. Claude Code need not be reopened, and nobody signs in again. Check `friday status`, and offer the commands in step 7 of `docs/INSTALL.md`. Then go through `docs/FIRST-STEPS.md` with them.

With the setup file `voice-assistant-setup.exe` Python and the libraries are inside, and steps 2 and 3 are one double click by the user. `tools/installer.py` builds it; never run a built one on a computer where a copy is in use, not even to look: Claude Code would then use that one.

If a step fails, look in `docs/TROUBLESHOOTING.md`, then in `%USERPROFILE%\.friday-voice\friday.log`.

## Skills

The steps for the common jobs are in `.claude/skills`; the rules below hold for all of them.

- `friday-setup`: install, move, update or remove it
- `friday-diagnose`: something does not work; find the cause before changing anything
- `friday-change`: add or change a setting, a command, a page, a language, or fix a fault
- `friday-test`: which check a change needs, how to write a test, and what tests cannot show
- `friday-review`: look over a change, or the whole program, without changing it
- `friday-security`: can somebody else give orders, get at private data or run something? Before every commit of code
- `friday-upgrade`: newer versions of the libraries
- `friday-release`: everything before a commit or push

## Rules

- **Never commit, upload, print or send anything from `%USERPROFILE%\.friday-voice`.** It holds voiceprints, names and keys.
- Commit and push only when the user says so for that change.
- **Mandatory before every push of code, however small, to any branch. Push only when all three are done:**
  1. **Every `.md` file in the project:** read each one thoroughly against the change (`git ls-files "*.md"`), `README.md`, `CLAUDE.md`, `CHANGELOG.md` and all of `docs/` included, and update what is no longer true
     or missing. Do not only run the tests. The updated files go along in the same push.
  2. **Every skill in `.claude/skills`:** does it still say the right thing, and did this work teach something that belongs in it? Update it.
  3. **The app:** does the change need something in it, such as a switch, a text, a line in the History (`EVENTS` in `rules/events.py`) or the Help page? Change it.
     **Pictures only when this change made the app itself look different:** then take only those pages again (`tools\pictures.py help today`, with sample data). Otherwise do not run it, and open no window or browser.

  **Security review, strictly, for every commit and push of code:**
  1. Before the commit: `friday-security` over the whole change, with its table of pairs. A proved finding of high weight is fixed first.
  2. `git commit` and `git push` never in the same command. After the commit wait for the review of Anthropic's plugin, about two minutes.
  3. Fix what it found, commit that, and wait again. Then `venv\Scripts\python tools\reviewed.py`; without it `.githooks/pre-push` refuses the push.
  4. Never go round it: no `--no-verify`, no other `core.hooksPath`, no `--answered` or `--by-hand` for something that was not really done. `git config core.hooksPath` must say `.githooks`; look before each push.
  Tell the user for each of the three what was updated, or that nothing had to be.
- **Mandatory after every push: look how the run "tests" on GitHub ended, and only then go on to the next thing.** It takes about three minutes.
  1. **Green** on every Python version: `venv\Scripts\python tools\reviewed.py --green <address of the run>`. Only now is the work finished.
  2. **Red:** nothing else is begun. Read its log, make it fail here with the same message, repair it, `--red "what failed, and how it is repaired"`, push the repair alone, and look again, until it is green.
  3. **Cannot be seen** by you: ask the user to look at the Actions tab, and wait for the answer. "Should be green" does not count.
  `.githooks/pre-push` refuses every push while the last run is not noted. Never note a run as green that nobody has seen green.
- Before each push, ask the user: a new branch, or directly to `main`?
- Never delete saved wake names or voice data. Switch between them instead.
- Never ask for an API key in the chat. The user types it into `friday sarvam-key` or the app.
- The key that signs new versions (`tools/release.py`) and its password belong to the user alone. Never ask for them, open them or run that tool for them. Never weaken the check in `updating.py`, and never put in a new version without the user's yes.
- Never remove hashes from `requirements.txt`, and never weaken `permission.py` or the voice check to make something work.
- Always start parts through `friday/run.py` with `python -I`. Otherwise a project's own files could run inside the assistant.
- Foreign words are checked only through `words.bare`, `private.says` and `private.permits`, and each such check stands in `GUARDS` in `tests/test_disguises.py`.
- A new place that starts a program, goes online, presses keys or opens the microphone goes into `DOORS` in `tests/test_rules.py`, after `friday-security`.
- **Four layers, one way only:** `ui` loads only `logic`; `logic` loads `rules` and `outside`; `outside` loads only `rules`; `rules` loads nothing else and touches no file, window or program. Nobody loads from above. `docs/HOW-IT-WORKS.md`
  ("Four layers") says what belongs where, `Layers` in `tests/test_rules.py` checks it. A new exception there is not a repair: move the code.
- `prompts.py`, `state.py`, `languages.py`, `heard.py`, `style.py`, `memory.py`, `notes.py`, `private.py`, `feeling.py`, `diary.py`, `words.py`, `extras.py`, `telling.py`, `sorting.py`, `small_talk.py`, `own_commands.py`, `how_far.py`, `morning.py`, `projects.py`, `box.py` and `hook.py` use the standard library only: Claude Code runs the hook on every prompt, so it must start fast.
- Do not switch `private` on unless asked. The user tried it and prefers Claude Code's own voice input and REC sign. Do say honestly that the sound then goes to Anthropic.
- Off must mean off. Nothing but the user turns the assistant on again: no restart, update, hook or test. If you turned it off for your work, turn it on again only if it was on before.
- For everything about safety (who spoke, what is allowed, private or not, on or off) an error means **no** or "not known", never yes. The other kinds of errors are in `friday-change`.
- What people have saved must still open after every change: add, never rename in one step, and never make the samples in `tests/old` again.
- In group mode nobody's word counts as the user's when it is unclear who spoke. An error, a missing file or a late result must end in "not known", never in "it was the user".
- The parts in `EXTRAS` (`extras.py`) can each be taken out. No file imports one of them at its top; ask the plug board. A new part that adds something to the talk goes there, too.
- Talk beside the project (`small_talk.py`): not sure, late or a fault means that Claude Code gets the message. Nothing decides "just talk" without the small Claude, and it gets no tools that touch files.
- Words in a voice that was not certain may wait in the box, but only the user's own Enter sends them. A message goes to another window only when exactly one is meant and its box was seen to be empty; never guess (`projects.py`).
- **The app's page can type into a terminal.** So nothing foreign becomes a part of it: `esc()` or `textContent`, and `tests/test_terminal_page.py` tries it. Your voice reaches a terminal only through `aim.py`, and only while Claude Code runs in it. Pasted lines never run by themselves.
- **The app's page never gets to the internet;** the websites have an engine of their own (`outside/web.py`). Claude uses that browser only when the user allowed it, asks before each website that is not on this computer, and never writes passwords, codes or payments. Never weaken that to make a page work.
- A terminal goes on when the app is closed or updated: only the user ends one. End those that you opened for a trial, and no others.
- The key to talk is off until the user switches it on, and is asked for with `RegisterHotKey` only: nothing here ever listens to all keys.
- The memory (`memory.py`) takes in and gives out only what is certainly between the user and Claude: nothing of a friend, a group, an unknown voice or a program, and no secrets.
- Never write one user's name for the assistant into guides, texts or examples: "the assistant", and "Nova" where an example needs a name.
- Something made by others, such as a model, a font or a sound, needs its line in the licence table of `README.md` and its text in `licenses`.
- Do not build a second recording sign or bring the widget back by default. See "Tried and dropped" in `docs/HISTORY.md`.

## Changing it

- Set `FRIDAY_HOME` to an empty temporary folder for every experiment, so that the user's own data is not touched.
- Run `venv\Scripts\python tools\check.py` before and after: the code checker (`ruff.toml`) and all tests. Add a test for each fixed fault.
- A rule that a program can check belongs in `tests/test_rules.py` or `ruff.toml`, not only in a guide. The same mistake twice is a rule.
- When a rule stops you, change the code. An exception needs its reason beside it (`# noqa: S310  the address is fixed`). Never loosen a limit to get through, `LEAST` in `tools/run_tests.py` included.
- Mocked tests cannot show that a microphone, a window or a key press really works. Say what you could not check.
- `friday off` and `friday on` load a change. It interrupts the user, so tell them.
- A new setting goes into `DEFAULTS` in `rules/settings.py`, `SWITCHES` or a function in `logic/choices.py`, its word in `ui/cli.py`, and the page in `ui/pages.js`.
- Keep the guides in step with the code, and add a line to `docs/HISTORY.md` for a larger change. Tests check that every command, setting,
  program file and link is right in the guides.

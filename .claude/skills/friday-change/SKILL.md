---
name: friday-change
description: Use when adding or changing anything in the program - a setting, a command, a spoken command, a page of the app, a language, or a fix. Covers trying it without touching the user's voice data, every place a new setting has to be added, and the limits that must hold.
---

# Changing the assistant

`CLAUDE.md` has the rules, `docs/HOW-IT-WORKS.md` the parts. This is the way through them.

## Try it without touching the user's data

Set `FRIDAY_HOME` to an empty temporary folder **before** the assistant's code is loaded. Then settings, names, Claude Code's settings, the Start menu and the `friday` command
are all copies. `friday protect` is the exception.

The hook runs from this folder on every prompt. **While the assistant is on, a mistake in `hook.py`, `prompts.py` or in a file that it loads, is live at once.** The rest is loaded with
`friday off` and `friday on`: tell the user first, and turn it on only if it was on before.

## Where a new thing goes

| New | Places |
|---|---|
| Setting | `DEFAULTS` in `rules/settings.py`, there also `OPTIONS` or `LIMITS` for a choice or a number; `SWITCHES` or a function in `logic/choices.py`; its word in `ui/cli.py`, its page in `ui/pages.js` (rare ones under `rest`, longer words behind the question mark); `docs/USAGE.md`. A switch: every place that has to stop when it is off, also in what `prompts.py` tells Claude |
| Command | `cli.py` leads to it. Teaching is in `teaching.py`, setup and care in `upkeep.py`: they say what they do with `channel.tell` and refuse with `Refused`, never with `print` or `sys.exit`. Then `docs/USAGE.md`, and `COMMANDS` in `rules/texts.py` if Claude should offer it |
| Spoken command | `COMMANDS` in `languages.py` (only whole sentences), `obey` in `speaking.py`. May a friend say it? See `obey` in `prompts.py` |
| Spoken sentence | Every language in `languages.py`; in `FIXED`, too, when it is always the same |
| Way to start a program, go online, press keys or open the microphone | `friday-security` first, then `DOORS` in `tests/test_rules.py` and the table in that skill |
| Check of foreign words (a name, a note, an answer that is kept) | Through `words.bare`, `private.says` or `private.permits`, never a search of its own; then a line in `GUARDS` in `tests/test_disguises.py` |
| Something on the Terminal page | `ui/terminal.js`, its windows in `ui/sheets.js`; what it asks for is a method of `Asked` in `logic/terminals.py`; what is right is decided in `rules/shells.py`. A running keeper stays as it was when it began, also after an update: add an answer to `keeper.py`, never change one |
| Something in the browser | `ui/browser.js`; a method of `Asked` in `logic/browser.py`; a tool for Claude in `TOOLS` of `outside/web_tools.py` and a method of the same name in `logic/web_hand.py`; what is allowed in `rules/browsing.py`. A menu of the app above a website needs its place in `ABOVE`, else the website covers it |
| A key or words for Claude Code | `self.press`, `self.write` and the others of `logic/aiming.py`, never `window` itself: the target can be a terminal of the app |
| Something in the 3D glass | `ui/src/engine.js`, then build it ("`engine.js` is built" in `docs/HOW-IT-WORKS.md`). It gets a state, a place and a loudness from the page, and decides only how finely it draws (`Quality`). A new effect: measure its cost in each of the `STEPS`, on a weak chip, too |
| State of the assistant | `MOODS` in `outside/live.py`, `MOODS` in `ui/scene.js`, `STATES` in `ui/src/engine.js`, `SKY` in `ui/app.py`; a test compares them |
| Question of the page | A method of `Asked` in `logic/desk.py`, in `logic/terminals.py` for the terminals, or in `ui/app.py` when it is about the window itself. Check every value: the page counts as untrusted. Escape with `esc()`; the texts of the pages are in `pages.js` |
| Kind of log line | No words the user said and no names of friends (`state.without_name`). Add it to `EVENTS` in `rules/events.py`, and to `docs/TROUBLESHOOTING.md` if it is a problem |
| Something that adds to the talk with Claude (it knows, notes, learns or answers something) | A file of its own with `plug_...` functions, and its name in `EXTRAS`; the top of `extras.py` describes them. Never import such a part at the top of another file |
| Limit or decision | `rules`. It gets what it has to know as values; reading that from a file is done by whoever asks |
| Program file | The right layer (`docs/HOW-IT-WORKS.md`, "Four layers"): how it looks `ui`, in which order `logic`, what is right `rules`, the computer `outside`. A line for it in that guide. Is it personal data? Then `WANTED` in `backup.py` and `docs/PRIVACY-AND-SECURITY.md` |

## When something goes wrong

Decide for each error which kind it is, before you write `except`:

| Kind | Example | What to do |
|---|---|---|
| Safety: who spoke, what is allowed, private or not, on or off | The file with the voices cannot be read | **It means no**, or "not known", and the keyboard. Never "it was the user", never "everybody may" |
| The user is waiting for it | A message that cannot be sent | A tone or a word, and a line in the log |
| Something small on the side | Your way of talking could not be compared | A line in the log, and go on |
| It passes by itself | A file is in use for a moment, most of all one that another part has just written | `state.patiently`, for reading, too; then one of the kinds above |
| Not to be expected | A mistake in the program | Let it through to the outermost place, which writes it down and goes on |

- Think of the whole way: when the hook stopped because of an error, Claude was told nothing, and a friend's words looked like typed ones.
- Write an error down once, where it is dealt with, without the user's words, names or keys. `tests/test_rules.py` refuses an `except Exception` that forgets the error.
- After the hook has printed its answer, nothing may fail: a second answer behind it makes both unreadable, and Claude gets what was to be held back.
- "Not there" and "cannot be read" are two things: a new user has no voice saved, a damaged file is a fault. And "not there" is a fault, too, when something beside it shows that it was there (`config-last-good.json`).

## What people have saved

Settings, voices, names and notes cannot be made again. For every change of a saved file or a setting:

1. **Add, do not change.** A new setting has a usual value in `DEFAULTS` that keeps the assistant as it was.
2. **Never rename or remove in one step.** Read the old name, too, as `load_config` does with `only_me`, and write the new one.
3. **A change to all saved data can run twice** and the second time does nothing. It touches only what still needs it, and keeps the old file until the new one is complete.
4. **Old backups still open.** `tests/old` has one with everything in it, `tests/test_saved_data.py` opens it. Never make an old one again to get through. For a new format or a new kind of file add a new sample
   beside it, with made-up sounds and names only.
5. **A list that is read, changed and written again** begins with `state.before_change`: otherwise a damaged file is read as empty, and the next entry replaces everything in it.
   For arrays it is `wake.before_learning`. Reading and writing both stand inside `state.one_at_a_time`, also when everything is deleted; it cannot be taken twice by the same part, so never call one such function from inside another.
6. An older version may meet the new file, after going back a version. It must not lose it.
7. The user's own data is no place to try something. Deleting any of it needs their yes.

## What it learns by itself

- Does it learn only from what its own limit let through? Then the limit moves. Simulate some hundred messages, with the feedback in it.
- Does the newest entry have a chance in a full list? Is "looking something up" really only a look, or does it leave a trace that is learned?
- Whose voice or words can get in: compare with everybody who is known, also when only you may talk.

## Order

1. `venv\Scripts\python tools\check.py` before you begin.
2. For a fault: a test that fails because of it. Then the change, then all tests.
3. Try the real thing: the command in a copy, the page in a browser without a window. The table in `friday-test` says what each part needs, and what only the user can try. Say what you
   could not check.
4. Thresholds (`voices.py`, `matching.py`, `conversation.py`, `together.py`, `turn.py`) are measured, not guessed. Change one only with numbers for both sides: the user kept out, and strangers let in.
   Write them beside it. Measure with the sound as the assistant really cuts it, and with other people than those the limit was made from.
   What a model writes or hears needs the real model, too: a test with an ideal text ("turn off") passes while the model writes "ternof".
5. Guides and `CHANGELOG.md`. Do not commit unless asked; then use `friday-release`.

**A test that replaces something** replaces it where it is used now. After a function has moved, a stand-in at the old place replaces nothing, and the real thing runs: that once opened the real microphone in a test. `test_friday.py` locks it for all tests.

`hook.py` and all it loads: standard library only, and quick. Everything starts with `python -I friday/run.py`. Files are written with `state.write_atomic`.

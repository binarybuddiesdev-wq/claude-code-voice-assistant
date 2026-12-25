---
name: friday-change
description: Use when adding or changing anything in the program - a setting, a command, a spoken command, a page of the app, a language, or a fix. Covers trying it without touching the user's voice data, every place a new setting has to be added, and the limits that must hold.
---

# Changing the assistant

`CLAUDE.md` has the rules, `docs/HOW-IT-WORKS.md` the parts. This is the way through them.

## Try it without touching the user's data

Set `FRIDAY_HOME` to an empty temporary folder **before** the assistant's code is loaded. Then settings, names, Claude Code's settings, the Start menu and the `friday` command
are all copies. `friday protect` is the exception.

The hook runs from this folder on every prompt. **While the assistant is on, a mistake in `hook.py`, or in a file that it loads, is live at once.** The rest is loaded with
`friday off` and `friday on`: tell the user first, and turn it on only if it was on before.

## Where a new thing goes

| New | Places |
|---|---|
| Setting | `DEFAULTS` in `state.py`; `SWITCHES` or a command in `cli.py`; `OPTIONS` or `LIMITS` in `state.py` for a choice or a number, `SWITCHES` in `app.py` for a switch; its page in `ui/window.js`; `docs/USAGE.md`. A switch: every place that has to stop when it is off, also in what `hook.py` tells Claude |
| Command | `cli.py` leads to it. Teaching is in `teaching.py`, setup and care in `upkeep.py`. Then `docs/USAGE.md`, and `COMMANDS` in `telling.py` if Claude should offer it |
| Spoken command | `COMMANDS` in `languages.py` (only whole sentences), `obey` in `speaking.py`. May a friend say it? See `obey` in `hook.py` |
| Spoken sentence | Every language in `languages.py`; in `FIXED`, too, when it is always the same |
| Way to start a program, go online, press keys or open the microphone | `friday-security` first, then `DOORS` in `tests/test_rules.py` and the table in that skill |
| Check of foreign words (a name, a note, an answer that is kept) | Through `words.bare`, `private.says` or `private.permits`, never a search of its own; then a line in `GUARDS` in `tests/test_disguises.py` |
| Question of the page | A method of `Asked` in `app.py`. Check every value: the page counts as untrusted. Escape with `esc()` in `window.js` |
| Kind of log line | No words the user said and no names of friends (`state.without_name`). Add it to `EVENTS` in `history.py`, and to `docs/TROUBLESHOOTING.md` if it is a problem |
| Something that adds to the talk with Claude (it knows, notes, learns or answers something) | A file of its own with `plug_...` functions, and its name in `EXTRAS`; the top of `extras.py` describes them. Never import such a part at the top of another file |
| Program file | `docs/HOW-IT-WORKS.md`. Is it personal data? Then `WANTED` in `backup.py` and `docs/PRIVACY-AND-SECURITY.md` |

## When something goes wrong

Decide for each error which kind it is, before you write `except`:

| Kind | Example | What to do |
|---|---|---|
| Safety: who spoke, what is allowed, private or not, on or off | The file with the voices cannot be read | **It means no**, or "not known", and the keyboard. Never "it was the user", never "everybody may" |
| The user is waiting for it | A message that cannot be sent | A tone or a word, and a line in the log |
| Something small on the side | Your way of talking could not be compared | A line in the log, and go on |
| It passes by itself | A file is in use for a moment | `state.patiently`; then one of the kinds above |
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
6. An older version may meet the new file, after going back a version. It must not lose it.
7. The user's own data is no place to try something. Deleting any of it needs their yes.

## Order

1. `venv\Scripts\python tools\check.py` before you begin.
2. For a fault: a test that fails because of it. Then the change, then all tests.
3. Try the real thing: the command in a copy, the page in a browser without a window. The table in `friday-test` says what each part needs, and what only the user can try. Say what you
   could not check.
4. Thresholds (`speaker.py`, `wake.py`, `turn.py`, `group.py`) are measured, not guessed. Change one only with numbers for both sides: the user kept out, and strangers let in.
   Write them beside it. Measure with the sound as the assistant really cuts it, and with other people than those the limit was made from.
   What a model writes or hears needs the real model, too: a test with an ideal text ("turn off") passes while the model writes "ternof".
5. Guides and `CHANGELOG.md`. Do not commit unless asked; then use `friday-release`.

`hook.py` and all it loads: standard library only, and quick. Everything starts with `python -I friday/run.py`. Files are written with `state.write_atomic`.

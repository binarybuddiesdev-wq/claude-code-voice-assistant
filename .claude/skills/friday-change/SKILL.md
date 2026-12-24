---
name: friday-change
description: Use when adding or changing anything in Friday's program - a setting, a command, a spoken command, a page of the app, a language, or a fix. Covers trying it without touching the user's voice data, every place a new setting has to be added, and the limits that must hold.
---

# Changing Friday

`CLAUDE.md` has the rules, `docs/HOW-IT-WORKS.md` the parts. This is the way through them.

## Try it without touching the user's data

Set `FRIDAY_HOME` to an empty temporary folder **before** Friday's code is loaded. Then settings, names, Claude Code's settings, the Start menu and the `friday` command
are all copies. `friday protect` is the exception.

The hook runs from this folder on every prompt. **While Friday is on, a mistake in `hook.py`, or in a file that it loads, is live at once.** The rest is loaded with
`friday off` and `friday on`: tell the user first, and turn it on only if it was on before.

## Where a new thing goes

| New | Places |
|---|---|
| Setting | `DEFAULTS` in `state.py`; `SWITCHES` or a command in `cli.py`; `OPTIONS` or `LIMITS` in `state.py` for a choice or a number, `SWITCHES` in `app.py` for a switch; its page in `ui/window.js`; `docs/USAGE.md` |
| Command | `cli.py` leads to it. Teaching is in `teaching.py`, setup and care in `upkeep.py`. Then `docs/USAGE.md`, and `INSTRUCTION` in `hook.py` if Claude should offer it |
| Spoken command | `COMMANDS` in `languages.py` (only whole sentences), `obey` in `speaking.py`. May a friend say it? See `obey` in `hook.py` |
| Spoken sentence | Every language in `languages.py`; in `FIXED`, too, when it is always the same |
| Question of the page | A method of `Asked` in `app.py`. Check every value: the page counts as untrusted. Escape with `esc()` in `window.js` |
| Kind of log line | No words the user said. Add it to `EVENTS` in `app.py`, and to `docs/TROUBLESHOOTING.md` if it is a problem |
| Program file | `docs/HOW-IT-WORKS.md`. Is it personal data? Then `WANTED` in `backup.py` and `docs/PRIVACY-AND-SECURITY.md` |

## Order

1. `venv\Scripts\python tools\check.py` before you begin.
2. For a fault: a test that fails because of it. Then the change, then all tests.
3. Try the real thing: the command in a copy, the page in a browser without a window. Mocked tests cannot show that a microphone, a key press or a window works, so say
   what you could not check.
4. Thresholds (`speaker.py`, `wake.py`, `turn.py`, `group.py`) are measured, not guessed. Change one only with numbers for both sides: the user kept out, and strangers let in.
   Write them beside it. Measure with the sound as Friday really cuts it, and with other people than those the limit was made from.
   What a model writes or hears needs the real model, too: a test with an ideal text ("turn off") passes while the model writes "ternof".
5. Guides and `CHANGELOG.md`. Do not commit unless asked; then use `friday-release`.

`hook.py` and all it loads: standard library only, and quick. Everything starts with `python -I friday/run.py`. Files are written with `state.write_atomic`.

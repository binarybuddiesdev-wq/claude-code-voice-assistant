# A terminal in the app: plan

> **For agentic workers:** carried out in the session that wrote it (superpowers:executing-plans). Steps are ticked when their check has passed. Some names became others while building; the code counts. The voice in a terminal is still to be tried by the user.

**Goal:** the clickable design becomes real: PowerShell with Claude Code on a page of the app, which goes on when the app is closed.

**Architecture:** one small keeper program for each terminal holds it in a console of Windows' own and remembers what was shown. The app and the listener come and go through a pipe with a key. `ui` draws, `logic` orders the steps, `rules` decides, `outside` touches Windows.

**Tech stack:** Python's own library with ctypes (ConPTY), xterm.js 6.0.0 with its fit addon (MIT), the glass engine that is there.

**Spec:** `docs/superpowers/specs/2026-12-26-claude-in-the-app-design.md`

## Global constraints

- No new Python library. Program files up to 600 lines, complexity up to 9. The four layers, and `python -I friday/run.py`.
- Looks and behaves as the clickable design; what was only there for the preview stays out.
- A mistake about safety means no: a voice goes in only when Claude Code is certainly there.
- What people have saved still opens. Nothing of the user's own data is touched in trials.
- Claude Code runs the hook on every prompt: nothing new is loaded by it.

## Review focus

1. The app is closed and opened while a lot is printed: nothing is missing, nothing is typed by the replay.
2. A folder or a dropped file with `$(…)`, quotes or a new line in its name: named, never run.
3. A project with its own Git settings (filters, fsmonitor): "What changed" starts none of its programs.
4. The words were meant for terminal A, and B or another window is in front when they are finished: nothing is sent.
5. Windows was shut down, a keeper was killed, or its file is damaged: the list says so and offers to open it again.

## Tasks

- [x] **1. Keeper.** `outside/console.py`: `Console(command, folder, environment, cols, rows)` with `read() write(bytes) resize(cols, rows) close()`, `fresh_environment()`. `outside/keeper.py`: `Memory`, the program, and for others `ask(id, do, **more)`, `alive(id)`, `begin(id)`. Tests: `test_terminals.Remembering`, `test_terminals.ARealTerminal` (a real console: type, resize, come back, end).
- [x] **2. Rules.** `rules/shells.py`: `quoted(path, shell)`, `good_name`, `good_folder`, `good_address`, `ground(value)`, `size(cols, rows)`, `differences(old, new)`, `lines_to_type`. Tests: `test_terminals.Rules`, each with the bad ways.
- [x] **3. Steps.** `logic/terminals.py`: list with states, new, again, rename, end, backgrounds, pictures, recent folders; `outside/changes.py`: what changed, by Git without the project's own settings. Settings `terminal_*` through `choices.change` and `friday terminal`.
- [x] **4. Voice.** `outside/aim.py`: `in_front() ready(target) reach(target) press(target, key) write(target, text) holds() belongs_to()`; `listener.py`, `sending.py`, `speaking.py` use it in place of `window`. "Send now" and "Cancel" of the page.
- [x] **5. Page.** `ui/terminal.js`, `terminal.css`, `walls.js`, `xterm.js`; the ring moves (`Engine.to`), rests while you type; the new switch everywhere.
- [x] **6. Tried for real:** the page in a browser without a window against the real program, then the real window, with Claude Code.
- [x] **7. Safety:** `friday-security` over everything, `DOORS`, `GUARDS`, guidance for the plugin.
- [ ] **8. Guides, skills, pictures, licences, change list.** Commit, review, push, green on GitHub.

# How it works

Python 3.12 or newer, on Windows only. No server and no open network port.

## One message, from start to end

1. **listener.py** runs in the background and reads the microphone in pieces of 0.1 second.
2. **wake.py** compares the sound with your three recordings of the name and with some of your real calls. Nothing is sent while it waits. Once **tuning.py**
   knows how your calls sound, a similar sound in another voice is ignored. A very clear call needs only half the likeness to your voice, and a second call within ten seconds always counts:
   the message after it is checked in any case.
3. On a match, **window.py** makes sure that a Claude Code window is in front, and presses the key for Claude Code's own voice input ("tap" mode).
   The red REC appears. Two tones tell you to speak. **recording.py** asks Windows' sound system whether Claude Code really has the microphone open. It has not when there are
   words in its box already, because Space then types a space: the assistant says so and presses nothing more.
4. **speaker.py** checks all the time whether it is your voice, in any of the tones it knows. A message of 2 to 5 seconds is judged once more as a whole. A word or two is judged
   without the silence around it, together with the call just before it. **turn.py** judges whether your sentence sounds finished.
   How long it then waits is 0.8 seconds (sure), 1.5 (likely) or your own limit, after the 0.4 seconds in which silence is noticed. When you go on talking after
   a message was sent, tuning.py makes these longer.
5. When you stop, **sending.py** presses the key again and Claude Code sends the text. In an unknown voice it presses Escape instead. It then watches until Claude Code has taken the
   message, so that a prompt which you type later is never taken for a spoken one. Meanwhile **group.py** has sorted the voices, and leaves for hook.py who said what in this message.
6. Claude Code runs **hook.py** for each prompt. It adds the request to end the answer with one line that starts with 🔊, the words that are often misheard
   (**heard.py**), what is known about how you talk (**style.py**), and signs of the moment: you spoke differently from usual, had to say it again, called from
   another program, or it is late. Claude judges your mood from your words together with these signs. If Claude was still busy, the listener presses Claude Code's "send now" keys.
7. When Claude finishes, hook.py puts that line in a queue. The listener has it spoken by **voice.py**, then listens again for 12 seconds.

With `friday private on`, steps 3 and 5 differ: the assistant records by itself, **stt.py** turns speech into text on this computer, and the assistant types it.

## On and off

The file `wanted` in `%USERPROFILE%\.friday-voice` exists while you want the assistant to be on. `friday on` leads to it, and every way of turning off removes it.

- Windows starts `run.py listener signin` when you sign in. With `signin` it ends at once when `wanted` is missing, so off stays off.
- When the program died by accident, `wanted` is still there, and hook.py starts it again with your next prompt, also with `signin`: turning it off at that
  moment holds, too.
- `listener.py` ends when the file `stop` appears. `let_go` then also ends Claude Code's recording.
- "Turn off" by voice is one of the `COMMANDS` in `languages.py`. hook.py does not pass it on to Claude, and refuses it from a friend and from a group. It takes it from you, and
  from anybody when the assistant cannot know who speaks: with `friday listen everyone`, or before it has learned your voice.
  When the voice check is not certain of such a short word, but the call before it was yours, `perhaps_turn_off` in `listener.py` reads it on this computer and obeys only "turn off" and "go to sleep".

## Files

| File in `friday/` | What it does |
|---|---|
| `run.py` | The way in: `python -I -X utf8 friday\run.py <part>`, with the parts `command`, `listener` and `app`, and `shim` for the installer. Only `hook.py` is started directly by Claude Code, also with `-I` |
| `listener.py`, `sending.py`, `speaking.py` | The background program: when to listen and recover; the keys that start, send and throw away a recording; what to say next, and what a spoken command does |
| `group.py` | Several people in one message: who said what, with their words, while you still talk |
| `recording.py` | Which programs have a microphone open now, from Windows' sound system |
| `wake.py` | The wake name, saved names, speech detection, the class `Conversation` |
| `speaker.py` | Voiceprints: you, friends, everybody else |
| `turn.py` | Did the sentence end? |
| `voice.py`, `offline.py`, `sarvam.py` | Speaking: Microsoft online, on this computer, Sarvam |
| `stt.py` | Speech to text on this computer: private mode, the words of each person in group mode, and a short "turn off" that the voice check was not certain of |
| `hook.py` | What Claude Code calls: a prompt, a finished answer, a permission question |
| `permission.py`, `answers.py` | Which permission questions may be answered by voice; your yes and no |
| `progress.py` | Short news during long work |
| `window.py` | Windows, keys, processes |
| `app.py`, `live.py`, `ui/` | The app window and the optional widget; its live picture of the sound |
| `cli.py`, `teaching.py`, `upkeep.py` | The `friday` command: its small settings; names, voices, yes and no; setup, on, off, backup, removal |
| `shim.py` | Makes `friday.exe`, the command itself, with the same tool that pip uses |
| `checkup.py`, `missed.py` | `friday check`; calls that just failed, for "That was me" |
| `claude_settings.py` | Adds the assistant to `~/.claude/settings.json` and takes it out again |
| `tuning.py`, `heard.py`, `style.py` | Your usual way of talking and calling; words that are often misheard; your slang and how you like your answers |
| `reminders.py`, `diary.py` | What to say aloud at a time; what was finished each day |
| `backup.py` | Everything personal in one locked file, and back |
| `identity.py` | The name you gave: icon, title, task bar, Start menu |
| `startup.py`, `secret.py` | Start with Windows; encryption of the Sarvam key |
| `state.py` | Settings with their defaults, and the small files the parts use to talk to each other |
| `languages.py` | Everything that differs per language |

`models/` holds the speech models. All are in the repository, so nothing else has to be downloaded, except the 290 MB speech-to-text model (`stt.py`).

## Who may use whom

```mermaid
flowchart TD
  hook["hook.py: called by Claude Code"] --> small
  app["app.py: the window"] --> small
  cli["cli.py: the friday command"] --> small
  listener["listener.py: the background program"] --> sound
  app -. only when needed .-> sound
  cli -. only when needed .-> sound
  sound["sound and models: wake, speaker, group, turn, voice, stt"] --> small
  small["small parts: settings, languages, notes, permission, window"] --> state["state.py"]
```

`tests/test_rules.py` checks the first three and the last of these, so they cannot slip:

- The hook runs on every prompt, so all that it loads is Python's own library.
- The window and the command load sound and models only inside the function that needs them. Otherwise they would start slowly.
- No two files load each other, and nobody uses `app.py`, `cli.py` or `run.py` as a library.
- The programs talk to each other through small files in your data folder (`state.py`), and the window sees the sound of the moment in shared memory (`live.py`); never directly. So one can stop or crash
  without the others. No test checks this one.
- No program file is longer than 600 lines.

## What the installer changes outside this folder

| Where | What |
|---|---|
| `%USERPROFILE%\.friday-voice` | Voice data, settings, log, backups |
| `%USERPROFILE%\.claude\settings.json` | Hooks. While the assistant is on, also voice input in "tap" mode; your own voice setting comes back when it goes off |
| `%USERPROFILE%\.local\bin` | The `friday` command (`friday.exe`); the folder is added to your PATH. `friday uninstall` takes the folder out again only when nothing else is in it |
| Start menu, and the start list of your Windows account if you agreed | An entry with the name you gave |

## Working on it

- **Before a commit:** `venv\Scripts\python tools\check.py` runs the code checker (rules in `ruff.toml`) and all tests. It needs one more library:
  `venv\Scripts\python -m pip install --require-hashes -r tools\requirements.txt`. With `--quick` it takes a few seconds. `git config core.hooksPath .githooks`, once in
  this folder, makes git do that before each commit.
- Only the tests: `venv\Scripts\python tools\run_tests.py` runs them all in groups at the same time and says how much of the program they run; `--lines` shows it for each file, and `LEAST` in that file is the least that is allowed (or one after the other: `venv\Scripts\python -m unittest discover tests`). They use their own temporary folder and never your voice data.
- To try a change by hand without touching your own data, set the environment variable `FRIDAY_HOME` to an empty folder first. Then Claude Code's settings, the Start
  menu, the `friday` command and the start list stay as they are, too. `friday protect` still changes who may write to the folder it is run from.
- One test presses a real key (F24, which no program uses). It is skipped unless you ask for it: set `FRIDAY_REAL_KEYS` to 1 first.
- After every push GitHub runs the same check on fresh Windows computers with Python 3.12, 3.13 and 3.14 (`.github/workflows/tests.yml`, the Actions tab). It gets no voice data and no keys.
- `venv\Scripts\python tools\pictures.py` takes the pictures of the guides again, with sample data. The window is in front for half a minute.
- `tests/old` holds a locked backup with made-up data as the assistant wrote it on that day. A test opens it, so that what people have saved still works after a change. Never make it again; add new ones beside it.
- Claude finds seven skills in `.claude/skills` when it works in this folder: `friday-setup`, `friday-diagnose`, `friday-change`, `friday-test`, `friday-review`, `friday-upgrade`, `friday-release`.
- Restart after a change: `friday off`, then `friday on`.
- `friday/ui/wall.js` is built from `friday/ui/src/wall.js` with three.js (revision 188) and esbuild. Only for changes to the 3D wall, in a folder outside this one with Node.js:
  `npm install three@0.188 esbuild`, copy `src/wall.js` there, then
  `npx esbuild wall.js --bundle --minify --format=iife --outfile=out.js --legal-comments=inline`, and copy `out.js` over `friday/ui/wall.js`.
- A new or changed library needs its version and SHA-256 fingerprints in `requirements.txt`. Once a month GitHub suggests newer ones, also of its own tools for the tests (`.github/dependabot.yml`); the skill `friday-upgrade` says what to look at.

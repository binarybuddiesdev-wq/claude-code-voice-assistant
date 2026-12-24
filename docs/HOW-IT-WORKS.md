# How Friday works

Python 3.12 or newer, on Windows only. No server and no open network port.

## One message, from start to end

1. **listener.py** runs in the background and reads the microphone in pieces of 0.1 second.
2. **wake.py** compares the sound with your three recordings of the name and with some of your real calls. Nothing is sent while it waits. Once **tuning.py**
   knows how your calls sound, a similar sound in another voice is ignored, however much it sounds like the name. A second call within ten seconds always counts.
3. On a match, **window.py** makes sure that a Claude Code window is in front, and presses the key for Claude Code's own voice input ("tap" mode).
   The red REC appears. Two tones tell you to speak.
4. **speaker.py** checks all the time whether it is your voice, in any of the tones it knows. A message of 2 to 5 seconds is judged once more as a whole. **turn.py** judges whether your sentence sounds finished.
   How long it then waits is 0.8 seconds (sure), 1.5 (likely) or your own limit, after the 0.4 seconds in which silence is noticed. When you go on talking after
   a message was sent, tuning.py makes these longer.
5. When you stop, Friday presses the key again and Claude Code sends the text. In an unknown voice it presses Escape instead.
6. Claude Code runs **hook.py** for each prompt. It adds the request to end the answer with one line that starts with 🔊, the words that are often misheard
   (**heard.py**), what is known about how you talk (**style.py**), and signs of the moment: you spoke differently from usual, had to say it again, called from
   another program, or it is late. Claude judges your mood from your words together with these signs. If Claude was still busy, the listener presses Claude Code's "send now" keys.
7. When Claude finishes, hook.py puts that line in a queue. The listener has it spoken by **voice.py**, then listens again for 12 seconds.

With `friday private on`, steps 3 and 5 differ: Friday records by itself, **stt.py** turns speech into text on this computer, and Friday types it.

## On and off

The file `wanted` in `%USERPROFILE%\.friday-voice` exists while you want Friday to be on. `friday on` leads to it, and every way of turning off removes it.

- Windows starts `run.py listener signin` when you sign in. With `signin` it ends at once when `wanted` is missing, so off stays off.
- When the program died by accident, `wanted` is still there, and hook.py starts it again with your next prompt, also with `signin`: turning it off at that
  moment holds, too.
- `listener.py` ends when the file `stop` appears. `let_go` then also ends Claude Code's recording.
- "Turn off" by voice is one of the `COMMANDS` in `languages.py`. hook.py accepts it only from the owner's voice and does not pass it on to Claude.

## Files

| File in `friday/` | What it does |
|---|---|
| `run.py` | The only way in: `python -I -X utf8 friday\run.py <part>`, with the parts `command`, `listener` and `app` |
| `listener.py`, `speaking.py` | The background program: when to listen, send and recover; what to say next, and what a spoken command does |
| `wake.py` | The wake name, saved names, speech detection, the class `Conversation` |
| `speaker.py` | Voiceprints: you, friends, everybody else |
| `turn.py` | Did the sentence end? |
| `voice.py`, `offline.py`, `sarvam.py` | Speaking: Microsoft online, on this computer, Sarvam |
| `stt.py` | Speech to text on this computer, for private mode |
| `hook.py` | What Claude Code calls: a prompt, a finished answer, a permission question |
| `permission.py`, `answers.py` | Which permission questions may be answered by voice; your yes and no |
| `progress.py` | Short news during long work |
| `window.py` | Windows, keys, processes |
| `app.py`, `live.py`, `ui/` | The app window and the optional widget; its live picture of the sound |
| `cli.py`, `teaching.py`, `upkeep.py` | The `friday` command: its small settings; names, voices, yes and no; setup, on, off, backup, removal |
| `checkup.py`, `missed.py` | `friday check`; calls that just failed, for "That was me" |
| `claude_settings.py` | Adds Friday to `~/.claude/settings.json` and takes it out again |
| `tuning.py`, `heard.py`, `style.py` | Your usual way of talking and calling; words that are often misheard; your slang and how you like your answers |
| `reminders.py`, `diary.py` | What to say aloud at a time; what was finished each day |
| `backup.py` | Everything personal in one locked file, and back |
| `identity.py` | The name you gave: icon, title, task bar, Start menu |
| `startup.py`, `secret.py` | Start with Windows; encryption of the Sarvam key |
| `state.py` | Settings with their defaults, and the small files the parts use to talk to each other |
| `languages.py` | Everything that differs per language |

`models/` holds the speech models. All are in the repository, so nothing else has to be downloaded, except the 290 MB model of private mode.

## What the installer changes outside this folder

| Where | What |
|---|---|
| `%USERPROFILE%\.friday-voice` | Voice data, settings, log, backups |
| `%USERPROFILE%\.claude\settings.json` | Hooks. While Friday is on, also voice input in "tap" mode; your own voice setting comes back when it goes off |
| `%USERPROFILE%\.local\bin` | The `friday` command; the folder is added to your PATH |
| Start menu, and the start list of your Windows account if you agreed | An entry with the name you gave |

## Working on it

- Tests: `venv\Scripts\python tools\run_tests.py` runs them all in four groups at the same time (or one after the other: `venv\Scripts\python -m unittest discover tests`). They use their own temporary folder and never your voice data.
- To try a change by hand without touching your own data, set the environment variable `FRIDAY_HOME` to an empty folder first. Then Claude Code's settings, the Start
  menu, the `friday` command and the start list stay as they are, too. `friday protect` still changes who may write to the folder it is run from.
- One test presses a real key (F24, which no program uses). It is skipped unless you ask for it: set `FRIDAY_REAL_KEYS` to 1 first.
- After every push GitHub runs the same tests on a fresh Windows computer (`.github/workflows/tests.yml`, the Actions tab). It gets no voice data and no keys.
- `venv\Scripts\python tools\pictures.py` takes the pictures of the guides again, with sample data. The window is in front for half a minute.
- Claude finds four skills in `.claude/skills` when it works in this folder: `friday-setup`, `friday-diagnose`, `friday-change`, `friday-release`.
- Restart after a change: `friday off`, then `friday on`.
- `friday/ui/wall.js` is built from `friday/ui/src/wall.js` with three.js (revision 188) and esbuild. Only for changes to the 3D wall, in a folder outside this one with Node.js:
  `npm install three@0.188 esbuild`, copy `src/wall.js` there, then
  `npx esbuild wall.js --bundle --minify --format=iife --outfile=out.js --legal-comments=inline`, and copy `out.js` over `friday/ui/wall.js`.
- A new or changed library needs its version and SHA-256 fingerprints in `requirements.txt`.

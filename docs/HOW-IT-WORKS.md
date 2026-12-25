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
   Did you switch on a key, **talk_key.py** has Windows tell it when that one is pressed, and it stands for the name from here on; it says nothing about whose voice it is.
4. **speaker.py** checks all the time whether it is your voice, in any of the tones it knows. A message of 2 to 12 seconds is judged once more as a whole, a longer one more strictly. A word or two is judged
   without the silence around it, together with the call just before it. **turn.py** judges whether your sentence sounds finished.
   How long it then waits is 0.8 seconds (sure), 1.5 (likely) or your own limit, after the 0.4 seconds in which silence is noticed. When you go on talking after
   a message was sent, tuning.py makes these longer.
5. When you stop, **sending.py** presses the key again and Claude Code sends the text. In an unknown voice it presses Escape instead; after your own call **box.py** writes one sign into the box, which ends the recording too, but leaves the words there for your Enter. It then watches until Claude Code has taken the
   message, so that a prompt which you type later is never taken for a spoken one. A Claude that a program has started (`claude -p`) never takes the mark that a spoken message leaves for hook.py. Meanwhile **group.py** has sorted the voices, and leaves for hook.py who said what in this message.
6. Claude Code runs **hook.py** for each prompt. A spoken message of yours is first looked at by **small_talk.py**: is it for the project, or just talk? See "Two conversations" below. What is for the project gets
   the texts of **telling.py** and of the parts on the plug board (**extras.py**). That adds the request to end the answer with one line that starts with 🔊, the words that are often misheard
   (**heard.py**), what is known about how you talk (**style.py**), and signs of the moment: you spoke differently from usual, had to say it again, called from
   another program, or it is late. Claude judges your mood from your words together with these signs. When it was certainly you, it also adds what fits from the memory (**memory.py**), and what was finished on a day you ask about (**diary.py**). The list of `friday` commands is added at first and then
   once in a quarter of an hour, because it stays in the conversation. All of it together stays under 10,000 letters, the most that Claude Code takes from a hook. If Claude was still busy, the listener presses Claude Code's "send now" keys.
7. When Claude finishes, hook.py puts that line in a queue. The listener has it spoken by **voice.py**, then listens again for 12 seconds. A sign such as 😄 at its beginning says how it should sound (**feeling.py**).
   The lively voice makes the next sentence while you hear one. When it has a fault, another voice speaks.
8. Then **notes.py** saves what Claude noted in lines with 📝 at the very end of the answer, and keeps your message with the beginning of the answer in the memory, without secrets (**private.py**). A note whose words stand in a file or a page that
   Claude read, and not in what you said, is left out; whatever did not come from you counts as read: files that you named with `@`, a project's `CLAUDE.md` and skills, messages of programs, summaries of the conversation, what a command printed that you ran with `!`, and every part of a kind that is not known. Only what the assistant itself told Claude does not count.
   The last two million letters of the conversation are looked at whole; from before that, only the parts in which all words of the note stand close together. `📝 about` holds other words for the same thing: when you talked about a sister who marries, "when is the wedding" finds it, too.
   Typed messages are kept, too, but get no extra text, so also no such words. A fault in the memory never stops the spoken answer. In a conversation of more than eight million letters a program of its own does this step, so that Claude Code need not wait.

## Two conversations

What you say that has nothing to do with the project is answered aloud beside Claude Code. It never enters the conversation there, and work that is going on is not stopped.

1. **sorting.py** knows words that clearly mean work, some from the first day and more from you. A message with enough of them goes to Claude Code at once. It never decides "just talk" by itself.
2. For every other message, hook.py starts `run.py small_talk`, which asks a small, quick Claude (`claude -p`, model Sonnet, no tools, no files, nothing kept). Its first word is WORK, TALK or LOOK (talk that needs the internet).
   That takes about 1.5 seconds. For WORK, hook.py goes on as always. For the others it tells Claude Code to drop the message (`decision: block`), and the program has the answer spoken and keeps it in the memory.
3. Both in one sentence, or not sure: work. No answer in 6 seconds, no connection, a used-up plan, an odd answer: to Claude Code, as before. After two such misses in a row it rests for ten minutes, then twice as long each time.
   The file `.claim` decides who is right when both sides come to an end at the same moment, so a message is never answered twice and never by nobody.
4. Claude Code puts a dropped text back into its input box, where it would stick to the next message. **box.py** reads the window's own text and presses Ctrl+U there, but only while the box holds nothing but that text.
   A window without a console of its own, such as the panel of an editor, cannot be read; there the text stays, and the log says so.
5. The small Claude also sees the last talks of both sides, so "yes" finds the right one, "build that" brings the talk along to Claude Code, and "no, that was for the project" sends the message on.

It learns from three teachers: each decision of the small Claude, a note `📝 talk` of the Claude in the project when a message was no work, and you, when you say that something went to the wrong place. Your word counts four times,
and the message is shown to the small Claude as an example from then on. What sorting.py decided alone teaches nothing, or it would only agree with itself.

Friends, groups, unknown voices and typed messages always go to Claude Code. When you spoke but somebody else was heard in it, too, the small Claude answers without anything personal, nothing is kept or learned, and it can only set a reminder or change the speed.

## The plug board

`extras.py` has the list `EXTRAS`: `notes`, `heard`, `style`, `memory`, `diary`, `morning`, `sorting`, `own_commands`, `how_far`, `projects`, `small_talk`. hook.py, the window and these parts themselves call "whoever has something to say to this" and do not know who answers.

- **Take a part out:** take its name out of `EXTRAS`, or delete its file. The rest goes on; a test really deletes each file in turn and tries it. Its own `friday` command then says that it is missing.
- **Add one:** a file with one or more functions called `plug_...`, and its name in `EXTRAS`. The top of `extras.py` says what each function gets and gives back.
- A fault in one part is written into the log, and the others still get their turn.
- No other file may import one of them at its top; a test checks it. What several parts need is in files without a will of their own: `words.py`, `private.py`, `state.py`.

The listener's own parts (microphone, wake name, voice check, sending, speaking) are not on the board: each needs the one before it. What can be left out or exchanged there, such as a voice, already falls back to another.

## Private mode

With `friday private on`, steps 3 and 5 differ: the assistant records by itself, **stt.py** turns speech into text on this computer, and the assistant types it.

## On and off

The file `wanted` in `%USERPROFILE%\.friday-voice` exists while you want the assistant to be on. `friday on` leads to it, and every way of turning off removes it.

- Windows starts `run.py listener signin` when you sign in. With `signin` it ends at once when `wanted` is missing, so off stays off.
- When the program died by accident, `wanted` is still there, and hook.py starts it again with your next prompt, also with `signin`: turning it off at that
  moment holds, too.
- `listener.py` ends when the file `stop` appears. `let_go` then also ends Claude Code's recording.
- "Turn off" by voice is one of the `COMMANDS` in `languages.py`. hook.py does not pass it on to Claude, and refuses it from a friend and from a group. It takes it from you, and
  from anybody when the assistant cannot know who speaks: with `friday listen everyone`, or before it has learned your voice.
  When the voice check is not certain of such a short word, but the call before it was yours, `perhaps_turn_off` in `sending.py` reads it on this computer and obeys only "turn off" and "go to sleep".

## A newer version

1. **tools/release.py** makes four files out of a commit: `update.json` with the number, what is new and a fingerprint for each file; its signature; and two archives, because the models are large and seldom change. They are published as a release on GitHub.
2. **updating.py** gets the first two. Only when the signature fits the public key in `friday` and the number is higher does it go on: it loads what is different, checks each file and lays it into the folder `.update`. Do the libraries differ, a second `venv` is made there. The assistant goes on meanwhile.
3. Then it turns the assistant off, asks the window to close and starts a copy of **swap.py** with the Python outside of `venv`, because no program can move the folder it runs from.
4. **swap.py** waits until both have ended, keeps a copy of the old files, and puts each new one in the place of the old one in a single step. While they are mixed there is the file `swapping`; `run.py` looks for it at each start. The new version is asked to load all its parts (`run.py updating try`), and turned on if it was on before. When one of these fails, everything goes back.

## Files

| File in `friday/` | What it does |
|---|---|
| `run.py` | The way in: `python -I -X utf8 friday\run.py <part>`, with the parts `command`, `listener`, `app`, `small_talk`, `box`, `projects`, `notes` and `updating`, and `shim` for the installer. When an update was cut off in the middle, it lets `swap.py` put the old version back first. Only `hook.py` is started directly by Claude Code, also with `-I` |
| `listener.py`, `sending.py`, `learning.py`, `speaking.py` | The background program: when to listen and recover; what becomes of a message, and the keys that start, send and throw away a recording; what a message teaches it about you; what to say next, and what a spoken command does |
| `talk_key.py` | The key that makes it listen: which ones are possible, and Windows' word that it was pressed |
| `group.py` | Several people in one message: who said what, with their words, while you still talk |
| `recording.py` | Which programs have a microphone open now, from Windows' sound system |
| `wake.py` | The wake name, saved names, speech detection, the class `Conversation` |
| `speaker.py` | Voiceprints: you, friends, everybody else |
| `turn.py` | Did the sentence end? |
| `voice.py`, `offline.py`, `lively.py`, `sarvam.py` | Speaking: Microsoft online, plain on this computer, lively on this computer, Sarvam |
| `feeling.py` | How a line should sound, and in which language it is |
| `fetch.py` | Gets a model from its makers and uses only the original; also the files of a newer version |
| `updating.py`, `swap.py` | Looks for a newer version, gets and checks it; puts it in the place of the old one, or the old one back |
| `stt.py` | Speech to text on this computer: private mode, the words of each person in group mode, and a short "turn off" that the voice check was not certain of |
| `hook.py` | What Claude Code calls: a prompt, a finished answer, a permission question |
| `telling.py` | What Claude is told together with your message |
| `extras.py` | The plug board: which parts add something, and what they may do |
| `small_talk.py`, `sorting.py` | The second conversation, for all that is not about the project; what it learned about what belongs where |
| `box.py` | Claude Code's input box: empties it after a message that was not passed on; leaves words there that wait for your Enter; reads whether it is empty |
| `own_commands.py`, `how_far.py`, `morning.py` | Your own short commands; the answer to "how far are you?", read from Claude Code's file of the conversation; what "good morning" brings along |
| `projects.py` | Which project is open in which window, and a message for another one of them. The program `projects` writes it there: one letter first to see that the box is empty, Enter only when all the words are seen. Its mark in `handed` tells the hook there that they are yours, and lets it refuse them when letters were lost on the way |
| `report.py` | The report of a problem: names from fixed lists and numbers, never a line of the log |
| `words.py` | Short texts: cleaned, read without disguises (`bare`), and compared by their words, also in another form or another script |
| `permission.py`, `answers.py` | Which permission questions may be answered by voice; your yes and no |
| `progress.py` | Short news during long work |
| `window.py` | Windows, keys, processes |
| `app.py`, `history.py`, `live.py`, `ui/` | The app window and the optional widget; what its History page reads out of the log; its live picture of the sound |
| `cli.py`, `teaching.py`, `upkeep.py` | The `friday` command: its small settings; names, voices, yes and no; setup, on, off, backup, removal |
| `shim.py` | Makes `friday.exe`, the command itself, with the same tool that pip uses |
| `checkup.py`, `missed.py` | `friday check`; calls that just failed, and messages in a voice that was not certain, for "That was me" |
| `claude_settings.py` | Adds the assistant to Claude Code's settings (`~/.claude/settings.json`, or where `CLAUDE_CONFIG_DIR` leads) and takes it out again; sees whether Claude Code is signed in. Claude Code reads a change there while it runs |
| `tuning.py`, `heard.py`, `style.py` | Your usual way of talking and calling; words that are often misheard; your slang and how you like your answers |
| `memory.py`, `notes.py` | What you talked about in every project, what it knows about you, and finding it again; what Claude noted in an answer |
| `private.py` | Takes addresses, keys and told secrets out of what is spoken or kept, and sentences that allow something out of kept answers |
| `reminders.py`, `diary.py` | What to say aloud at a time; what was finished each day |
| `backup.py` | Everything personal in one locked file, and back |
| `identity.py` | The name you gave: icon, title, task bar, Start menu |
| `startup.py`, `secret.py` | Start with Windows; encryption of the Sarvam key |
| `state.py` | Settings with their defaults, and the small files the parts use to talk to each other |
| `languages.py` | Everything that differs per language |

`models/` holds the speech models. All are in the repository, so nothing else has to be downloaded, except the 290 MB speech-to-text model (`stt.py`) and the 123 MB of the lively voice (`lively.py`), each when it is first used.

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
  hook --> board["extras.py: the plug board"]
  app --> board
  cli --> board
  board -. looks them up by name .-> parts["memory, notes, heard, style, diary, morning, sorting, own_commands, how_far, projects, small_talk"]
  parts --> small
  parts --> board
  small["small parts: settings, languages, words, permission, window"] --> state["state.py"]
```

`tests/test_rules.py` checks the first three and the last of these, so they cannot slip:

- The hook runs on every prompt, so all that it loads is Python's own library. While the assistant is off it loads only `state.py`, and what only some events need is loaded there.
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
- Only the tests: `venv\Scripts\python tools\run_tests.py` runs them all in groups at the same time and says how much of the program they run; `--lines` shows it for each file, and `LEAST` in that file is the least that is allowed. The tests get a short folder name such as `RUNNER~1` there, as on GitHub, and no marks of the test before (or one after the other: `venv\Scripts\python -m unittest discover tests`). They use their own temporary folder and never your voice data.
- To try a change by hand without touching your own data, set the environment variable `FRIDAY_HOME` to an empty folder first. Then Claude Code's settings, the Start
  menu, the `friday` command and the start list stay as they are, too. `friday protect` still changes who may write to the folder it is run from.
- One test presses a real key (F24, which no program uses). It is skipped unless you ask for it: set `FRIDAY_REAL_KEYS` to 1 first.
- After every push GitHub runs the same check on fresh Windows computers with Python 3.12, 3.13 and 3.14 (`.github/workflows/tests.yml`, the Actions tab). It gets no voice data and no keys.
- `venv\Scripts\python tools\pictures.py` takes the pictures of the guides again, with sample data; `pictures.py help` only that page. The window is in front meanwhile. Only after a change that can be seen in the app.
- `tests/old` holds a locked backup with made-up data as the assistant wrote it on that day. A test opens it, so that what people have saved still works after a change. Never make it again; add new ones beside it.
- Claude finds eight skills in `.claude/skills` when it works in this folder: `friday-setup`, `friday-diagnose`, `friday-change`, `friday-test`, `friday-review`, `friday-security`, `friday-upgrade`, `friday-release`.
- **Before a push of code** `.githooks/pre-push` asks `tools/reviewed.py` whether a security review of each commit is finished, and git refuses the push when not. Only changes of pictures and of the guides that it names go without. That file notes it: from what Anthropic's plugin says, or by hand. The notes are in the `.git` folder.
- **After every push** somebody looks how the run "tests" on GitHub ended, and notes it with `--green <address of the run>` or, for its repair, `--red "what failed"`. The same lock refuses the next push until then, also one of guides, a new branch or a version. It believes the note; it cannot look at GitHub itself.
- `.claude/claude-security-guidance.md` tells Anthropic's plugin `security-guidance`, which looks at each commit, what matters in this project.
- Restart after a change: `friday off`, then `friday on`.
- `friday/ui/wall.js` is built from `friday/ui/src/wall.js` with three.js (revision 188) and esbuild. Only for changes to the 3D wall, in a folder outside this one with Node.js:
  `npm install three@0.188 esbuild`, copy `src/wall.js` there, then
  `npx esbuild wall.js --bundle --minify --format=iife --outfile=out.js --legal-comments=inline`, and copy `out.js` over `friday/ui/wall.js`.
- A new or changed library needs its version and SHA-256 fingerprints in `requirements.txt`. Once a month GitHub suggests newer ones, also of its own tools for the tests (`.github/dependabot.yml`); the skill `friday-upgrade` says what to look at.

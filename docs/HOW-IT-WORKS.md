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
4. **speaker.py** and the limits in **voices.py** check all the time whether it is your voice, in any of the tones it knows. A message of 2 to 12 seconds is judged once more as a whole, a longer one more strictly. A word or two is judged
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

## A terminal in the app

1. The page shows what a terminal writes with **xterm.js**, drawn by the graphics card as in VS Code. Without that part it builds every sign from the font, and pictures out of blocks, such as the one of Claude Code, get gaps. It works only for the terminals that you see, because a browser has room for 16 such surfaces. Two things of ours are added: a Telugu word gets the room of its letters (`narrow` in `letters.js`), and the ground behind grey letters stays clear (`clear` in `terminal.js`). The terminal itself does not live in the app: `run.py keeper <number>` (**keeper.py**) is a program of its own for each, started with the Python outside of `venv`, so that an update can exchange the libraries meanwhile. It holds a console of Windows (**console.py**), in which PowerShell runs, and remembers the last four million bytes.
2. So closing the app ends nothing. The app comes back through a pipe of this computer whose key lies in `terminals` in your data folder, asks for everything from the first byte it does not know, and goes on.
3. **aim.py** sees by the programs that run whether Claude Code is in a terminal, and types there by its number. Before every key it looks again: without Claude Code your words would be commands for PowerShell. **aiming.py** is the one place that knows the difference between a window and a terminal of the app; everything about
   sending and speaking uses it.
4. The app writes down which terminal is on its page. While its window is in front, only that one counts, and never another behind it.
5. Which shells there are is decided in `shells.py`; the menu shows those that are on this computer. The two of Visual Studio are PowerShell and the Command Prompt with its tools loaded first; its folder is only looked for where its installer puts it (`programs.visual_studio`). All of them say after each command in which folder they are, with a sign that you do not see. The app reads the folder there, and from the title whether Claude Code is working.
6. **changes.py** asks Git what changed. A project's own Git settings can name programs that Git then starts, so Git gets an empty settings folder of our own and of the project only its list of files and its commits.
7. The page can type into a terminal, so whatever became a part of it could run commands. Names, folders, lines of files and titles are written there as text only, and pasted text loses every sign that is a key.

## The plug board

`extras.py` has the list `EXTRAS`: `notes`, `heard`, `style`, `memory`, `diary`, `morning`, `sorting`, `own_commands`, `how_far`, `projects`, `small_talk`. hook.py, the window and these parts themselves call "whoever has something to say to this" and do not know who answers.

- **Take a part out:** take its name out of `EXTRAS`, or delete its file. The rest goes on; a test really deletes each file in turn and tries it. Its own `friday` command then says that it is missing.
- **Add one:** a file with one or more functions called `plug_...`, and its name in `EXTRAS`. The top of `extras.py` says what each function gets and gives back.
- A fault in one part is written into the log, and the others still get their turn.
- No other file may import one of them at its top; a test checks it. What several parts need is in `rules` and `outside`.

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

## The setup file

`tools/installer.py` builds `releases\voice-assistant-setup.exe` out of a commit, for people who have no Python. Inside are Python's own small package from python.org (checked by its fingerprint), the libraries of `requirements.txt` in a finished `venv`, and Microsoft's C++ runtime, which a new Windows may lack.
The small Python gets `venv` and `ensurepip` from the full one of the same number, because an update with newer libraries needs them. Nothing in it may name the computer it was built on: the tool looks through every file and refuses. `tools/setup/assistant.iss` tells Inno Setup what to do on the other computer:
all of the version before is moved aside, and comes back when anything goes wrong; the Python of a terminal that is open stays where it is; the place of Python is written into `venv\pyvenv.cfg`.

`.github/workflows/build-installer.yml` does the same on a fresh computer of GitHub, when it is started by hand (Actions, "build installer") or a tag beginning with `v` is pushed. It gets Python's package and Inno Setup from their makers, checks both by their fingerprints and keeps the setup file with the run. It publishes and signs nothing.
The libraries were built on GitHub's computers and name their account, so the workflow gives the build an empty home folder of its own; otherwise the search for names would refuse them.

## Four layers

```mermaid
flowchart TD
  ui["ui: what you see, click and type"] --> logic["logic: the steps, one after the other"]
  logic --> rules["rules: decisions only"]
  logic --> outside["outside: files, keys, sound, windows, internet, models"]
  outside --> rules
```

Everything points one way, and nobody knows who is above them:

| Folder in `friday/` | What belongs there | It may load |
|---|---|---|
| `ui/` | How something looks: the window, the typed command, what is asked in a text window. No decision and no file of yours | `logic` |
| `logic/` | What happens in which order: a call, a message, an answer, a changed setting | `rules`, `outside` |
| `rules/` | What is right: may this be allowed by voice, is it your voice, is the sentence over, is that a secret. It gets everything it has to know, and touches no file, window, clock that waits, or program | nothing else |
| `outside/` | The computer and the world: it does what it is told, and decides nothing about you | `rules` |

- **Only the look changes:** only `ui` changes. The window asks `logic/desk.py` for one picture of everything, and sends back what was clicked. Nothing else needs to know that there is a window.
- **A decision changes:** only `rules` changes, and it can be tried without a microphone.
- **A step tells something while it goes on:** `channel.tell(...)`. Whoever is above listens: the command prints it, the window draws it, the hook hands it to Claude. What cannot be done is `Refused`, with the sentence for you.
- **A setting changes:** always through `logic/choices.py`, whether it was said, typed or clicked, so the same conditions hold for all three.
- `run.py`, `hook.py` and `__main__.py` stand beside the layers. They are only doors: Windows and Claude Code know their places.

`Layers` in `tests/test_rules.py` checks this for every line that loads something, also inside a function. It also checks that a rule touches nothing, that only `outside` uses Windows, sound and the internet, and that only `ui` prints.
These hold, too:

- The hook runs on every prompt, so all that it loads is Python's own library. While the assistant is off it loads only what tells it that, and what only some events need is loaded there.
- The window and the command load sound and models only inside the function that needs them. Otherwise they would start slowly.
- No two files load each other, and no two have the same name.
- The programs talk to each other through small files in your data folder (`state.py`), and the window sees the sound of the moment in shared memory (`live.py`); never directly. So one can stop or crash
  without the others. No test checks this one.
- No program file is longer than 600 lines.

## Files

| Doors, in `friday/` | What it does |
|---|---|
| `run.py` | The way in: `python -I -X utf8 friday\run.py <part>`, with the parts `command`, `listener`, `app`, `keeper`, `small_talk`, `box`, `projects`, `notes`, `updating` and `web_tools`, and `shim` for the installer. When an update was cut off in the middle, it lets `swap.py` put the old version back first. Only `hook.py` is started directly by Claude Code, also with `-I` |
| `hook.py` | What Claude Code calls: a prompt, a finished answer, a permission question. The work is in `prompts.py` |

| `ui/` | What it does |
|---|---|
| `app.py` | The app window and the optional widget: opens them, passes on what the page asks, colours the title bar |
| The page: `window.html`, `window.js`, `pages.js`, `jump.js`, `style.css`; the widget: `widget.html`, `widget.js` | The six places: what a press does, the texts and settings of each page, and Ctrl+K, which finds all of them; the small window |
| The Terminal page: `terminal.js`, `terminal.css`; `sidebar.js`, `sidebar.css`; `sheets.js`, `walls.js` | The terminals and what changed; projects, tabs and the list of Claudes, also the one on the first page; the windows for the background, the settings and a new terminal, and the pictures behind them |
| `xterm.js`, `xterm-fit.js`, `xterm-webgl.js`, `xterm.css` | Draws a terminal, with the graphics card; made by others, see below |
| `letters.js` | How many places a letter takes there, and Indian scripts drawn as whole words |
| `browser.js`, `browser.css` | The browser: its tabs, address box and menu, large or beside a terminal, and what Claude asks there. The websites are no part of the page: the program draws them over the place that is left free for them |
| `scene.js`, `engine.js` | What both share: the words and the colour of each state, and the glass. The engine knows only a state, a place and how loud it is, and finds out by itself how finely this computer can draw it; without it the page works as well |
| `ring.jpg`, `friday.ico` | A picture of the glass ring, into which `outside/identity.py` draws the first letter of your name for it; the icon without a letter, for the day on which that does not work |
| `cli.py`, `terminal.py` | The `friday` command: its words and how its answers look; the first setup, and everything that is typed unseen |

| `logic/` | What it does |
|---|---|
| `listener.py`, `sending.py`, `learning.py`, `speaking.py` | The background program: when to listen and recover; what becomes of a message, and the keys that start, send and throw away a recording; what a message teaches it about you; what to say next, and what a spoken command does |
| `awake.py`, `prompts.py`, `telling.py` | The hook: is the assistant on at all; what happens with a prompt, an answer, a question; what Claude is told together with your message |
| `desk.py`, `history.py`, `missed.py`, `checkup.py` | What a window can show and ask for; what the History reads out of the log; calls and messages for "Was that you?"; `friday check` |
| `choices.py`, `teaching.py`, `upkeep.py`, `backup.py` | Changing a setting; names, voices, yes and no; setup, on, off, removal; everything personal in one locked file, and back |
| `channel.py` | How a step tells what it does, without knowing who listens |
| `group.py`, `answers.py`, `progress.py` | Several people in one message, while you still talk; your yes and no; short news during long work |
| `extras.py` | The plug board: which parts add something, and what they may do |
| `small_talk.py`, `sorting.py` | The second conversation, for all that is not about the project; what it learned about what belongs where |
| `own_commands.py`, `how_far.py`, `morning.py` | Your own short commands; the answer to "how far are you?", read from Claude Code's file of the conversation; what "good morning" brings along |
| `projects.py` | Which project is open in which window, and a message for another one of them. The program `projects` writes it there: one letter first to see that the box is empty, Enter only when all the words are seen. Its mark in `handed` tells the hook there that they are yours, and lets it refuse them when letters were lost on the way |
| `memory.py`, `notes.py` | What you talked about in every project, what it knows about you, and finding it again; what Claude noted in an answer |
| `tuning.py`, `heard.py`, `style.py` | Your usual way of talking and calling; words that are often misheard; your slang and how you like your answers |
| `terminals.py`, `aiming.py` | The terminals of the app, and all that their page can ask; where your words and keys go, a window or a terminal |
| `browser.py`, `web_hand.py` | The browser of the app: its tabs, where they stand, and all that the page can ask about them; what Claude does there, and when you are asked |
| `reminders.py`, `diary.py` | What to say aloud at a time; what was finished each day |
| `report.py` | The report of a problem: names from fixed lists and numbers, never a line of the log |
| `updating.py` | Looks for a newer version, gets and checks it |

| `rules/` | What it decides |
|---|---|
| `permission.py` | Which permission questions may be answered by voice |
| `voices.py`, `together.py`, `whose.py` | Whose voice it is; who said what among several people; whose word a message is, and what follows from that |
| `private.py`, `words.py` | What must not be spoken or kept: addresses, keys, told secrets, sentences that allow something; short texts cleaned, read without disguises (`bare`) and compared |
| `conversation.py`, `matching.py`, `sound.py` | From your call to the end of your message; whether two sounds are the same word; how sound is counted |
| `shells.py` | What is right for a terminal: its folder, name and picture, how a dropped file is written there, which address may be opened, and how Git's answer is read |
| `browsing.py` | What is an address and what a search, which website it belongs to, where Claude may go by itself, which fields only you fill in, and how a page is told to Claude |
| `settings.py` | Which settings there are, what each can be, and what follows from them |
| `languages.py`, `feeling.py`, `spoken.py` | Everything that differs per language, the voices included; how a line should sound; which line is spoken, and what must not be in it |
| `asked.py`, `manner.py`, `when.py` | Whether you only ask how far it is; what is special about the way you talk just now; when a reminder is due |
| `texts.py`, `events.py`, `refusal.py`, `versions.py` | The fixed texts for Claude; what a line of the log means; something that cannot be done; which version is newer |

| `outside/` | What it does |
|---|---|
| `state.py` | Reads and writes your settings, and the small files the parts use to talk to each other |
| `disk.py`, `programs.py` | Where a path really leads; starts other programs, the assistant's own parts included |
| `window.py`, `box.py`, `talk_key.py` | Windows and keys; Claude Code's input box: empties it, leaves words there that wait for your Enter, reads whether it is empty; the key that makes it listen |
| `keeper.py`, `console.py`, `aim.py` | Keeps one terminal alive while the app is closed; a console of Windows; whether Claude Code is in it, and keys for it |
| `web.py` | The websites: Edge's engine, one page for each tab, and what a website is refused |
| `web_tools.py`, `web_door.py` | The tools that Claude Code gets for the browser (MCP), and the way from there to the app: a pipe of this computer with a key |
| `ports.py` | Which programs on this computer show something at an address, for "Running in your terminals" |
| `changes.py` | What changed in a project since its last commit, from Git, without the project's own Git settings |
| `microphone.py`, `recording.py`, `live.py` | The microphone; which programs have one open now, from Windows' sound system; the live picture of the sound |
| `wake.py`, `speaker.py`, `turn.py`, `stt.py` | The models for the wake name and speech, for voices, for the end of a sentence, and speech to text on this computer: private mode, group mode, and a short "turn off" that the voice check was not certain of |
| `voice.py`, `offline.py`, `lively.py`, `sarvam.py` | Speaking: Microsoft online, plain on this computer, lively on this computer, Sarvam |
| `small_claude.py` | Asks a small, quick Claude once |
| `fetch.py`, `swap.py` | Gets a model from its makers and uses only the original, also the files of a newer version; puts that in the place of the old one, or the old one back |
| `claude_settings.py` | Adds the assistant to Claude Code's settings (`~/.claude/settings.json`, or where `CLAUDE_CONFIG_DIR` leads) and takes it out again; sees whether Claude Code is signed in. Claude Code reads a change there while it runs |
| `identity.py`, `startup.py`, `shim.py` | The name you gave: icon, title, task bar, Start menu; start with Windows; makes `friday.exe`, the command itself, with the same tool that pip uses |
| `secret.py` | Encryption of the Sarvam key |

`models/` holds the speech models. All are in the repository, so nothing else has to be downloaded, except the 290 MB speech-to-text model (`stt.py`) and the 123 MB of the lively voice (`lively.py`), each when it is first used.

## What the installer changes outside this folder

| Where | What |
|---|---|
| `%USERPROFILE%\.friday-voice` | Voice data, settings, log, backups |
| `%USERPROFILE%\.claude\settings.json` | Hooks. While the assistant is on, also voice input in "tap" mode; your own voice setting comes back when it goes off |
| `%USERPROFILE%\.claude.json` | Only when you let Claude use the browser of the app: an entry for its tools, written and taken out by Claude Code itself (`claude mcp`) |
| `%USERPROFILE%\.local\bin` | The `friday` command (`friday.exe`); the folder is added to your PATH. `friday uninstall` takes the folder out again only when nothing else is in it |
| Start menu, and the start list of your Windows account if you agreed | An entry with the name you gave |

## The browser

- **Two engines.** The app's own page can type into a terminal, so it has no way to the internet. The websites run in a second engine (Edge's WebView2, part of Windows) with a folder of its own, `browser` in your data folder. The switch that takes the internet away is set for the whole program and lifted only in the moment in which the second engine begins, so a mistake leaves something shut, never open.
- **One browser, two places.** The page tells the program where the website stands, in points of the screen, and which parts stay free for a menu. So a video goes on when you move it from the terminal to the large page.
- **Claude's way:** Claude Code starts `run.py web_tools`, which offers eight tools, but only in a terminal of the app; elsewhere the list is empty and costs nothing. Each call goes through the pipe to `web_hand.py`. That one finds out for itself in which terminal the caller runs, and it asks you where that is needed.
- **Its tab** is a private one with cookies of its own. It is worked on through the engine's tools for developers, also while you look at something else.

## Working on it

- **Before a commit:** `venv\Scripts\python tools\check.py` runs the code checker (rules in `ruff.toml`) and all tests. It needs one more library:
  `venv\Scripts\python -m pip install --require-hashes -r tools\requirements.txt`. With `--quick` it takes a few seconds. `git config core.hooksPath .githooks`, once in
  this folder, makes git do that before each commit.
- Only the tests: `venv\Scripts\python tools\run_tests.py` runs them all in groups at the same time and says how much of the program they run; `--groups 4` puts the same tests together as on GitHub, `--lines` shows it for each file, and `LEAST` in that file is the least that is allowed. The tests get a short folder name such as `RUNNER~1` there, as on GitHub, and no marks of the test before (or one after the other: `venv\Scripts\python -m unittest discover tests`). They use their own temporary folder and never your voice data.
- To try a change by hand without touching your own data, set the environment variable `FRIDAY_HOME` to an empty folder first. Then Claude Code's settings, the Start
  menu, the `friday` command and the start list stay as they are, too. `friday protect` still changes who may write to the folder it is run from.
- One test presses a real key (F24, which no program uses). It is skipped unless you ask for it: set `FRIDAY_REAL_KEYS` to 1 first.
- After every push GitHub runs the same check on fresh Windows computers with Python 3.12, 3.13 and 3.14 (`.github/workflows/tests.yml`, the Actions tab). It gets no voice data and no keys.
- `venv\Scripts\python tools\pictures.py` takes the pictures of the guides again, with sample data; `pictures.py help` only that page. It uses Microsoft Edge without a window, so nothing appears on the screen. Only after a change that can be seen in the app.
- `tests/old` holds a locked backup with made-up data as the assistant wrote it on that day. A test opens it, so that what people have saved still works after a change. Never make it again; add new ones beside it.
- Claude finds eight skills in `.claude/skills` when it works in this folder: `friday-setup`, `friday-diagnose`, `friday-change`, `friday-test`, `friday-review`, `friday-security`, `friday-upgrade`, `friday-release`.
- **Before a push of code** `.githooks/pre-push` asks `tools/reviewed.py` whether a security review of each commit is finished, and git refuses the push when not. Only changes of pictures and of the guides that it names go without. That file notes it: from what Anthropic's plugin says, or by hand. The notes are in the `.git` folder.
- **After every push** somebody looks how the run "tests" on GitHub ended, and notes it with `--green <address of the run>` or, for its repair, `--red "what failed"`. The same lock refuses the next push until then, also one of guides, a new branch or a version. It believes the note; it cannot look at GitHub itself.
- `.claude/claude-security-guidance.md` tells Anthropic's plugin `security-guidance`, which looks at each commit, what matters in this project.
- Restart after a change: `friday off`, then `friday on`.
- **Memory of the picture.** What costs most is drawing, not the terminals, so four rules hold. Edges are smoothed in four strips through one small buffer (`Smooth` in `src/engine.js`), not in one for the whole window; the lighter steps below do it in one pass. Frosted glass is drawn by the engine (`Frost`; which parts are made of it stands in `FROSTED` in `window.js`):
  for a single `backdrop-filter` the browser copies the whole window for each picture, so only what opens for a moment may use it, and a test looks. Nothing is drawn, and the buffers are given back, when the ring rests, the window is minimised or a website covers it (`release`, `cover`).
  And the text of a terminal that you have not looked at for ten minutes is let go, except of the last six, and read again from its keeper.
- **How finely the ring is drawn** is found out by `Quality` in `src/engine.js`, from nothing but the moments at which pictures really came. `STEPS` go from the full picture to one that costs about a tenth. Two slow looks of half a second, and it jumps to the step that fits by the measured `cost`; after a calm while it tries the next sharper one for a moment, and each failed try doubles the wait, up to ten minutes.
  When lowering changes nothing (a screen with 30 pictures a second, a busy processor), all is given back. The name of the graphics chip only says where to begin. `strain` in `window.js` lets the ring rest only when `engine.spent` says that nothing is left to take away. [RING-PERFORMANCE.md](RING-PERFORMANCE.md) has the numbers.
- `friday/ui/engine.js` is built from `friday/ui/src/engine.js` with three.js (revision 180) and esbuild. Only for changes to the glass, in a folder outside this one with Node.js:
  `npm install --ignore-scripts three@0.180.0 esbuild@0.28.2`, copy `src/engine.js` there as `src.js`, then in Git Bash
  `npx esbuild src.js --bundle --minify --format=iife --outfile=out.js --legal-comments=inline --banner:js="/* built from src/engine.js, sha256 $(sha256sum src.js | cut -d' ' -f1), see docs/HOW-IT-WORKS.md */"`, and copy `out.js` over `friday/ui/engine.js`.
  The first line then names what it was built from; a test compares it.
- `xterm.js`, `xterm-fit.js`, `xterm-webgl.js` and `xterm.css` are the files of the npm packages `@xterm/xterm` 6.0.0, `@xterm/addon-fit` 0.11.0 and `@xterm/addon-webgl` 0.19.0, without the last line that names a source map. Exchange them only for a newer version as a whole.
- `conpty.dll` and `OpenConsole.exe` in `friday/conpty` are Microsoft's console 1.25.260303002 of Windows Terminal and VS Code, signed by Microsoft. `console.py` loads them only with the right fingerprint (`FILES`), otherwise the console inside Windows is used. That one gives each vowel sign of Telugu, Hindi and others a place of its own, Claude Code does not, and so
  letters were lost and old lines stayed. `letters.js` counts in the page as the console in use does.
- A new or changed library needs its version and SHA-256 fingerprints in `requirements.txt`. Once a month GitHub suggests newer ones, also of its own tools in the workflows (`.github/dependabot.yml`); the skill `friday-upgrade` says what to look at.

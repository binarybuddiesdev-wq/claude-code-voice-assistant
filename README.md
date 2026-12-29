# A voice assistant for Claude Code

Talk to [Claude Code](https://code.claude.com) on Windows. Give the assistant any name you like, say it, wait for two rising tones, speak, and
hear a short spoken answer. It works in every project on the computer, in Telugu, English, Hindi, Tamil and Kannada, and it
listens only to the voices you teach it.

![The app: a ring of glass blades in a blue sky, the words Say Nova, and the buttons Pause, Repeat last reply and Turn off](docs/images/home.jpg)

**Version 0.9 beta.** Complete and in daily use, but so far tried on one computer and with one voice. [Tell us](CONTRIBUTING.md) what does not work for you. [What is new](CHANGELOG.md)

## Quick start

### [⬇ Download for Windows](https://github.com/binarybuddiesdev-wq/claude-code-voice-assistant/releases/latest/download/voice-assistant-setup.exe)

One file of about 160 MB for Windows 11, 64 bit. Python and everything else is inside. Its fingerprint stands on the [page of the release](https://github.com/binarybuddiesdev-wq/claude-code-voice-assistant/releases/latest).

1. Install Claude Code and sign in with a paid claude.ai account.
2. Double-click the file. It is not signed yet, so Windows warns about it: **More info**, then **Run anyway**. (Without the setup file, or to work on it yourself: get this folder, for example at `C:\friday-voice`, and double-click `install.cmd` in it.)
3. Follow the questions. It takes about five minutes, most of it teaching the assistant your voice.
4. That is all: it is connected to the Claude Code you use already, also in windows that are open. No second sign-in, no restart.
5. Say the name you gave it, wait for the tones, and speak a full sentence.

New computer, or never done this before? Follow **[docs/INSTALL.md](docs/INSTALL.md)**, step by step. Then **[docs/FIRST-STEPS.md](docs/FIRST-STEPS.md)**: how it gets to know your voice, and what to say first.

## The app

A ring of 168 glass blades moves with the real sound, and the sky has another colour for each thing the assistant does.

| It listens to you | Claude works |
|---|---|
| ![An orange sky: the blades move with your voice, and the words I'm listening](docs/images/listening.jpg) | ![A violet sky with turning rings, and the words Claude is on it](docs/images/thinking.jpg) |
| **It answers** | **Claude needs a yes or no** |
| ![A green sky with the answer in large words, and a Stop button](docs/images/speaking.jpg) | ![A golden sky, and the words Yes, or no?](docs/images/asking.jpg) |

It has six places: **Now** (above), **Terminal**, **Browser**, **Today**, **People & memory** and **Settings**. The glass takes another shape in each, and every change works at once.

**Your terminals are in the app, too.** They are real ones (PowerShell, the Command Prompt, Git Bash, and those of Visual Studio): type `claude`, and Claude Code opens there with the sign-in that you have. Talk to it, see what changed in the project, and close the window: the work goes on.

![The Terminal page: a list of terminals at the left, Claude Code in a terminal at the right, the glass ring behind it](docs/images/terminal.jpg)

| Two side by side, or beside one what changed in its project | A picture of your own behind each terminal |
|---|---|
| ![A terminal, and beside it the changed lines of two files in green and red](docs/images/changes.jpg) | ![The window for the background, with the ring, three pictures and a place for your own](docs/images/background.jpg) |

**A browser is in the app, too.** Look something up, or see what your project shows, on its own page or beside the terminal. If you allow it, Claude tries out there what it built while you watch, and asks before each website that is not yours.

![The browser beside a terminal: Claude tries out the sign-in of a small shop, with a violet edge around the page and a button Stop](docs/images/browser.jpg)

| See what was finished, and add reminders | Whose voice counts, and what it knows about you |
|---|---|
| ![The Today page: Was that you, with the buttons Me and Not me, and finished work with the project of each](docs/images/today.jpg) | ![The People page](docs/images/people.jpg) |
| **Give it any name, in any script** | **Say yes or no to small questions; risky ones need the keyboard** |
| ![The Listening page: I answer to Nova, with a button Change](docs/images/names.jpg) | ![The Safety page](docs/images/safety.jpg) |
| **Choose the language and the voice** | **See and delete what it remembers about you** |
| ![The Speaking page with a play button for each voice](docs/images/voice.jpg) | ![The Memory page with a place to search](docs/images/memory.jpg) |
| **Check that everything works, and see what it did with each sound** | **Off is off: the glass goes dark, and the microphone is closed** |
| ![The Help page](docs/images/help.jpg) | ![A dark ring, and the words I'm off](docs/images/off.jpg) |

## Every day

- **Another name?** Change it in the app: Settings, Listening. The window, the icon and the Start menu then use the new name, so look for that one.
- **Open the app:** press the Windows key, type the name you gave it, press Enter. Every setting is there. Closing it does not stop the assistant.
- **Talk:** say the name, wait for the tones and the red REC in Claude Code's input box, then speak. The assistant sends your message when you
  stop talking. After its answer it listens again for 12 seconds, so you need not say the name again.
- **No name, if you like:** switch on a key of your choice on the Listening page, and press it instead. The name goes on working.
- **Work in the app, if you like:** the Terminal page holds your terminals, as tabs for each project, and lists every Claude that needs you, has finished or works. Closing the window ends none of them; the × does.
- **Browse in the app:** the Browser page, or Alt+B beside a terminal. Claude may use it only when you allow that, and never for passwords or payments.
- **Go anywhere:** Ctrl+K in the app, then a few letters of a project, a page or a setting.
- **Talk while Claude is working:** you need not wait. The assistant asks Claude to read your message at once, and says so when an answer takes long.
- **"How far are you?"** is answered at once, and the work goes on. **"Tell the shop project to run the tests"** goes to the window of that project. **"Good morning"** sums up where you stopped.
- **Your own commands:** "ship it" can mean "run the tests, then show me the changes". Add them on the Listening page, under More.
- **Talk about anything meanwhile:** a joke, your day, the weather or "remind me at five" is answered aloud beside your project. It never gets into the conversation there, and the work goes on. It learns from you what belongs where.
- **It remembers:** what you talk about, in every project, stays on your computer. Tell it about your day or a decision here, and it knows it in another project next week. "What did we talk about yesterday?" works, too.
- **It has a character:** it jokes, is glad or sorry with you, fits its tone to yours, and the voice follows. It speaks the language you chose, whichever one you use yourself.
- **It learns:** your tones, how you call it, how you talk, and words that were written wrongly. Say "not X, I said Y" once and it is remembered.
- **Interrupt:** just start talking while it speaks.
- **Stop, remind, look back:** "cancel that" stops Claude, "remind me in 20 minutes to check the tests" is said aloud at that time (also "every day at nine"), and "what did we finish today?" sums up the day. The app's Today page shows both; click a finished line, and that project opens.
- **Back up:** `friday backup D:\` puts your names, voices, notes and settings in one file, locked with a password. `friday restore` brings them back.
- **Several people:** say "group mode on", and two people or a whole table can talk to it together. Claude is told who said what.
- **Take a break:** Pause and Resume on the app's Now page, or `friday pause` and `friday resume`.
- **Turn it off completely:** **Turn off** on the Now page, or say the name and then only "turn off", or `friday off`. The microphone closes, and
  the assistant stays off, also after a restart, until you press **Turn on** or run `friday on`.
  Meanwhile Claude Code's own voice key works your way again, for example hold Space and speak.
- **It did not hear you:** press **Me** under "Was that you?" on the app's Today page, and it learns how you called, or how you sounded in a message that it did not send. Your words then wait in the input box, and Enter sends them.
- **A newer version:** the App page in the settings, "Check for updates", or `friday update`. Your names, voices and settings stay.
- **Something is wrong:** the Help page, or `friday check`, looks at every part and says what to do. "Write a report" there makes a text without anything private for whoever helps you. See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).

## The guides

| Guide | What it answers |
|---|---|
| [docs/INSTALL.md](docs/INSTALL.md) | What to download, how to set up another computer, how to check it, how to update and remove it |
| [docs/FIRST-STEPS.md](docs/FIRST-STEPS.md) | The first day: how it is connected to Claude Code, how to teach it its name and your voice, what to try |
| [docs/USAGE.md](docs/USAGE.md) | Everything you can say, every command, voices, languages, the app |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | It beeps, does not wake up, writes the wrong words, does not start |
| [docs/PRIVACY-AND-SECURITY.md](docs/PRIVACY-AND-SECURITY.md) | What goes online, where your voice data is, what must never be uploaded |
| [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) | The parts, the files, one message from start to end |
| [docs/design](docs/design/README.md) | The design that the app was built from, to click through in your browser |
| [docs/HISTORY.md](docs/HISTORY.md) | What was built, in which order, what was tried and dropped, and why |
| [CHANGELOG.md](CHANGELOG.md) | Every change, the newest first |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to report something or take part |
| [SECURITY.md](SECURITY.md) | How to report a security problem |
| [CLAUDE.md](CLAUDE.md) | Instructions for an AI assistant that installs or changes the assistant |

**Your voice is not in this folder.** Voiceprints, wake names and settings are in `%USERPROFILE%\.friday-voice`. Never upload that one.

## Help, report, take part

A fault or an idea: open an issue. A security problem: [SECURITY.md](SECURITY.md), not an issue. Changing something: [CONTRIBUTING.md](CONTRIBUTING.md).

This is a project of its own. It is not made or approved by Anthropic; Claude and Claude Code are its names.

## Licences

The program is free software under the [GNU General Public License 3](LICENSE) or any later version, without any warranty. It has to be that one, because it uses
[Piper](https://github.com/OHF-Voice/piper1-gpl), which has the same.

These parts in this folder were made by others and keep their own terms. The texts are in [licenses](licenses):

| Part | From | Terms |
|---|---|---|
| Wake word: `melspectrogram.onnx`, `embedding.onnx` | Google's speech embedding model, as packaged by [openWakeWord](https://github.com/dscripka/openWakeWord) | Apache 2.0 |
| Speech detection: `silero_vad.onnx` | [Silero VAD](https://github.com/snakers4/silero-vad) | MIT |
| Whose voice: `speaker.onnx` | [3D-Speaker](https://github.com/modelscope/3D-Speaker) (CAM++) | Apache 2.0 |
| End of a sentence: `turn.onnx` | [Smart Turn](https://huggingface.co/pipecat-ai/smart-turn-v3) | BSD-2 |
| Voice without internet, English | [Piper voices](https://huggingface.co/rhasspy/piper-voices), ljspeech | Public domain |
| Voice without internet, Telugu | Piper voices, padmavathi, from IndicVoices-R by AI4Bharat | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| The glass in the app | [three.js](https://threejs.org) | MIT, `friday/ui/THREE-LICENSE.txt` |
| The terminal in the app: `xterm.js`, `xterm-fit.js`, `xterm-webgl.js`, `xterm.css`, and three of them again in `docs/design` | [xterm.js](https://xtermjs.org) 6.0.0 | MIT, `licenses/xterm-MIT.txt` |
| The console behind it: `conpty.dll`, `OpenConsole.exe` | [Windows Terminal](https://github.com/microsoft/terminal) 1.25, Microsoft | MIT, `licenses/Windows-Terminal-MIT.txt` |
| Only in the setup file: [Python](https://www.python.org) 3.14 | Python Software Foundation | PSF licence, in the file `LICENSE.txt` beside it |
| Only in the setup file: `msvcp140.dll`, `vcruntime140.dll` and their seconds | Microsoft Visual C++ runtime | Microsoft's terms for its redistributable files |
| Icons | [Lucide](https://lucide.dev) | ISC |
| Fonts | [Funnel Display and Funnel Sans](https://github.com/Dicotype/Funnel), Anek Telugu | OFL 1.1 |

`install.cmd` loads the libraries in `requirements.txt` from their makers, each with its own licence; the setup file, packed with [Inno Setup](https://jrsoftware.org/isinfo.php), has them inside, with their licences. Private mode, group mode and a short "turn off" load Meta's Omnilingual ASR, through sherpa-onnx, when you first use them.
The voices luna and leo load [Supertonic 3](https://huggingface.co/Supertone/supertonic-3) by Supertone when you first choose one. Its code is MIT, the model has the
[OpenRAIL-M licence](https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE), which forbids harmful uses.
No sound of the online voices is in this folder: the app gets an example from Microsoft when you press play. Microsoft's and Sarvam's own terms hold for what their voices say.
For commercial use, check all of these terms yourself.

## Code signing policy

**The setup file is not signed yet.** We plan to apply to [SignPath Foundation](https://signpath.org) for free code signing for open source. Until then Windows warns about it, and the fingerprint on the page of the release is the way to check your copy.

- **What is built:** the workflow [build-installer.yml](.github/workflows/build-installer.yml) builds the setup file from this repository. The file of 27 December 2026 was built before that, on the author's computer.
- **Who does what:** author, reviewer and approver of releases: [binarybuddiesdev-wq](https://github.com/binarybuddiesdev-wq). Changes from others are reviewed before they are taken in.
- **Privacy:** what leaves your computer, and when, is in [docs/PRIVACY-AND-SECURITY.md](docs/PRIVACY-AND-SECURITY.md).

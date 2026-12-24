# Friday: talk to Claude Code

Friday is a voice assistant for [Claude Code](https://code.claude.com) on Windows. Say "Friday", wait for two rising tones, speak, and
hear a short spoken answer. It works in every project on the computer, in Telugu, English, Hindi, Tamil and Kannada, and it
listens only to the voices you teach it.

![The Friday app: the name built from yellow blocks on a dark wall, with the buttons for voice, people, repeat, turn off and pause](docs/images/home.jpg)

## Quick start

1. Install Claude Code and sign in with a claude.ai account.
2. Get this folder onto the computer, for example at `C:\friday-voice`.
3. Double-click `install.cmd` and follow the questions. It takes about five minutes, most of it teaching Friday your voice.
4. Close and reopen Claude Code.
5. Say "Friday", wait for the tones, and speak a full sentence.

New computer, or never done this before? Follow **[docs/INSTALL.md](docs/INSTALL.md)**, step by step.

## The app

The wall of blocks shows what Friday is doing at this moment.

| It listens to you | It answers |
|---|---|
| ![Rings that move with your voice, and the words I'm listening](docs/images/listening.jpg) | ![A wave that moves with the spoken answer, and a Stop button](docs/images/speaking.jpg) |

Every setting has its own page, and a change works at once.

| Give it any name, in any script | Choose the language, the voice and the speed |
|---|---|
| ![The Names page with Friday, Jarvis and a Telugu name](docs/images/names.jpg) | ![The Voice page with a play button for each voice](docs/images/voice.jpg) |
| **Say yes or no to small questions; risky ones need the keyboard** | **See what stays on the computer and what goes online** |
| ![The Permissions page](docs/images/permissions.jpg) | ![The Privacy page](docs/images/privacy.jpg) |
| **See what was finished, and add reminders** | **Teach it a call it missed, and check that everything works** |
| ![The Today page with two reminders](docs/images/today.jpg) | ![The Help page](docs/images/help.jpg) |

Three looks: Carbon (above), Paper and Ultramarine.

| Paper | Ultramarine |
|---|---|
| ![The app in white and blue](docs/images/paper.jpg) | ![The app in deep blue and white](docs/images/ultramarine.jpg) |

## Every day

- **Another name?** Change it on the app's Names page. The window, the icon and the Start menu then use the new name, so look for that one.
- **Open the app:** press the Windows key, type **Friday**, press Enter. Every setting is there. Closing it does not stop Friday.
- **Talk:** say the name, wait for the tones and the red REC in Claude Code's input box, then speak. Friday sends your message when you
  stop talking. After its answer it listens again for 12 seconds, so you need not say the name again.
- **Talk while Claude is working:** you need not wait. Friday asks Claude to read your message at once, and says so when an answer takes long.
- **It learns:** your tones, how you call it, and words that were written wrongly. Say "not X, I said Y" once and it is remembered.
- **Interrupt:** just start talking while it speaks.
- **Stop, remind, look back:** "cancel that" stops Claude, "remind me in 20 minutes to check the tests" is said aloud at that time (also "every day at nine"), and "what did we finish today?" sums up the day. The app's Today page shows both.
- **Back up:** `friday backup D:\` puts your names, voices, notes and settings in one file, locked with a password. `friday restore` brings them back.
- **Several people:** say "group mode on", and two people or a whole table can talk to it together. Claude is told who said what.
- **Take a break:** Pause and Resume on the app's Home page, or `friday pause` and `friday resume`.
- **Turn it off completely:** **Turn off** on the Home page, or say the name and then only "turn off", or `friday off`. The microphone closes, and
  Friday stays off, also after a restart, until you press **Turn on** or run `friday on`.
  Meanwhile Claude Code's own voice key works your way again, for example hold Space and speak.
- **It did not hear you:** press "That was me" on the app's Help page, and it learns how you called.
- **Something is wrong:** the Help page, or `friday check`, looks at every part and says what to do. See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).

## The guides

| Guide | What it answers |
|---|---|
| [docs/INSTALL.md](docs/INSTALL.md) | What to download, how to set up another computer, how to check it, how to update and remove it |
| [docs/USAGE.md](docs/USAGE.md) | Everything you can say, every command, voices, languages, the app |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | It beeps, does not wake up, writes the wrong words, does not start |
| [docs/PRIVACY-AND-SECURITY.md](docs/PRIVACY-AND-SECURITY.md) | What goes online, where your voice data is, what must never be uploaded |
| [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) | The parts, the files, one message from start to end |
| [docs/HISTORY.md](docs/HISTORY.md) | What was built, in which order, what was tried and dropped, and why |
| [CHANGELOG.md](CHANGELOG.md) | Every change, the newest first |
| [CLAUDE.md](CLAUDE.md) | Instructions for an AI assistant that installs or changes Friday |

**Your voice is not in this folder.** Voiceprints, wake names and settings are in `%USERPROFILE%\.friday-voice`. Never upload that one.

## Licences

Window: [pywebview](https://pywebview.flowrl.com) (BSD-3) and [three.js](https://threejs.org) (MIT).
Fonts: Host Grotesk and Anek Telugu (OFL). Wake word: Google's speech embedding model as packaged by
[openWakeWord](https://github.com/dscripka/openWakeWord). Speech detection: Silero VAD. End of sentence:
[Smart Turn](https://huggingface.co/pipecat-ai/smart-turn-v3) (BSD-2). Private mode, group mode and a short "turn off": Meta Omnilingual ASR through sherpa-onnx. Backup voices:
[Piper](https://github.com/OHF-Voice/piper1-gpl) (GPL); the Hindi one is for non-commercial use only. The example voices in
`friday/ui/voices` were made with Microsoft's online voices. Check all licences before you publish this or use it commercially.

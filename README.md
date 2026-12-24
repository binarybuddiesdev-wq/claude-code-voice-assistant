# Friday: talk to Claude Code

Friday is a voice assistant for [Claude Code](https://code.claude.com) on Windows. Say "Friday", wait for two rising tones, speak, and
hear a short spoken answer. It works in every project on the computer, in Telugu, English, Hindi, Tamil and Kannada, and it
listens only to the voices you teach it.

## Quick start

1. Install Claude Code and sign in with a claude.ai account.
2. Get this folder onto the computer, for example at `C:\friday-voice`.
3. Double-click `install.cmd` and follow the questions. It takes about five minutes, most of it teaching Friday your voice.
4. Close and reopen Claude Code.
5. Say "Friday", wait for the tones, and speak a full sentence.

New computer, or never done this before? Follow **[docs/INSTALL.md](docs/INSTALL.md)**, step by step.

## Every day

- **Open the app:** press the Windows key, type **Friday**, press Enter. Every setting is there. Closing it does not stop Friday.
- **Talk:** say the name, wait for the tones and the red REC in Claude Code's input box, then speak. Friday sends your message when you
  stop talking. After its answer it listens again for 12 seconds, so you need not say the name again.
- **Interrupt:** just start talking while it speaks.
- **Take a break:** Pause and Resume on the app's Home page, or `friday pause` and `friday resume`.
- **Turn it off completely:** **Turn off** on the Home page, or say the name and then only "turn off", or `friday off`. The microphone closes, and
  Friday stays off, also after a restart, until you press **Turn on** or run `friday on`.
- **Something is wrong:** `friday status` says why. See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).

## The guides

| Guide | What it answers |
|---|---|
| [docs/INSTALL.md](docs/INSTALL.md) | What to download, how to set up another computer, how to check it, how to update and remove it |
| [docs/USAGE.md](docs/USAGE.md) | Everything you can say, every command, voices, languages, the app |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | It beeps, does not wake up, writes the wrong words, does not start |
| [docs/PRIVACY-AND-SECURITY.md](docs/PRIVACY-AND-SECURITY.md) | What goes online, where your voice data is, what must never be uploaded |
| [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) | The parts, the files, one message from start to end |
| [docs/HISTORY.md](docs/HISTORY.md) | What was built, in which order, what was tried and dropped, and why |
| [CLAUDE.md](CLAUDE.md) | Instructions for an AI assistant that installs or changes Friday |

**Your voice is not in this folder.** Voiceprints, wake names and settings are in `%USERPROFILE%\.friday-voice`. Never upload that one.

## Licences

Window: [pywebview](https://pywebview.flowrl.com) (BSD-3) and [three.js](https://threejs.org) (MIT).
Fonts: Host Grotesk and Anek Telugu (OFL). Wake word: Google's speech embedding model as packaged by
[openWakeWord](https://github.com/dscripka/openWakeWord). Speech detection: Silero VAD. End of sentence:
[Smart Turn](https://huggingface.co/pipecat-ai/smart-turn-v3) (BSD-2). Private mode: Meta Omnilingual ASR through sherpa-onnx. Backup voices:
[Piper](https://github.com/OHF-Voice/piper1-gpl) (GPL); the Hindi one is for non-commercial use only. The example voices in
`friday/ui/voices` were made with Microsoft's online voices. Check all licences before you publish this or use it commercially.

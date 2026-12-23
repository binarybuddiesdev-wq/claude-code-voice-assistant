# Friday: talk to Claude Code

Say a wake phrase, speak, and hear a short reply. Works in every project on this Windows computer.

## Install (this or another computer)

1. Install [Python 3.10 or newer](https://www.python.org/downloads/) if you do not have it.
2. Double-click `install.cmd`. Choose a wake phrase and say it three times.
3. Restart any open Claude Code window, then run `friday on`.

Claude Code must be signed in with a claude.ai account, because it turns your speech into text.

## Use

Say "Hey Friday", wait for the two rising tones, then speak. Friday sends your message about 1.6 seconds after a sentence
that clearly ended, and waits up to 3.9 seconds when you seem to be thinking. After each spoken reply it listens again for
12 seconds, so you can answer without the wake phrase. Short answers such as "yes" are sent too.

- **Interrupt:** start talking while Friday speaks (about a second is enough), or click the dot. This needs your voiceprint,
  and your voice must be about as loud as the speakers; with headphones it always works.
- **Say to Friday itself:** "repeat that", "speak slower", "speak faster", "normal speed", "go to sleep", "listen only to me",
  "listen to my friends", "listen to everyone". Anything else goes to Claude, which can also change these settings for you.
- **Spoken alerts:** when Claude needs a permission, when a spoken task fails, and when a typed task took over two minutes.
- **Permission questions are answered on the keyboard only.** While one is open Friday presses no key at all.
- The Claude Code window must be the active window. A single low tone means nothing was sent; `friday status` says why.

The dot in the corner: grey = asleep, green = listening, blue = Claude is working, purple = speaking. Drag it anywhere.
Click it to stop the speech, or to pause and resume.

| Command | What it does |
|---|---|
| `friday on` / `off` / `pause` / `resume` / `status` | Start, stop, take a break, look |
| `friday startup on` / `off` | Start when you sign in to Windows |
| `friday name "Jarvis"` | Another wake word, in any language; you say it three times |
| `friday also "Friday"` / `friday not "Friday"` | Add one more wake word, or remove it |
| `friday me` | Learn your voice (20 seconds, alone, in a quiet place) |
| `friday friend "Ravi"` / `friday forget "Ravi"` | Add or remove the voice of a friend |
| `friday listen me` / `friends` / `everyone` | Whose voice counts |
| `friday language telugu` | Also english, hindi, tamil, kannada |
| `friday voice ava` / `friday speed slower` | Another voice, another speed |
| `friday private on` / `off` | Turn speech into text on this computer (downloads 290 MB once) |
| `friday sensitivity easy` / `normal` / `strict` | Wake up more readily, or avoid false wake-ups |
| `friday silence 5` / `friday smart-end off` | The longest silence before sending; always wait that long |
| `friday replies voice` / `always` / `never` | When to speak |
| `friday alerts`, `on-it`, `icon`, `conversation`, `learn` + `on` / `off` | Switch single features |
| `friday say "హాయ్"` / `friday repeat` / `friday test` | Hear the voice, the last reply, check the wake phrase |
| `friday export D:\` / `friday uninstall` | Make a zip for another computer / disconnect and restore |

## Whose voice

A message in an unknown voice is thrown away. When a friend speaks, Claude is told who it was and asks for your own word before
it deletes, publishes, pays or changes settings. That is a request to Claude, not a lock. Only you can let more people in by voice.

Friday keeps learning from messages that are certainly yours: your voice, and the way you call it. `friday me` starts afresh.

Limits: a very similar voice can get through, and this is a convenience, not a security lock. Without private mode, words that
others say *while* you speak can end up in your message. Private mode cuts them out, unless you both talk at the same moment.

## Privacy

- The wake phrase, voice check and end-of-sentence check run on this computer. Audio is never saved, only number patterns.
- After the wake phrase, Claude Code's own voice input sends your speech to Anthropic, as it does when you press Space. In
  private mode only the finished text goes there. Its text is plainer: English words in a Telugu sentence are written in
  Telugu letters.
- Only the one line marked 🔊 in a reply is sent to Microsoft's online speech service. `friday replies never` stops that.
  `edge-tts` is an unofficial client for that service, so it can stop working. Then, or without internet, a plainer voice on
  this computer speaks (Telugu, English and Hindi).

Your settings are in `~/.friday-voice/config.json`; backups of your Claude Code settings are in `~/.friday-voice/backup`.
If you move this folder, run `install.cmd` again.

## Tests

`venv\Scripts\python -m unittest discover tests`

## Adding a language

Add one entry to `friday/languages.py`.

## Credits

Wake word: Google's speech embedding model as packaged by [openWakeWord](https://github.com/dscripka/openWakeWord).
Speech detection: Silero VAD. End of sentence: [Smart Turn](https://huggingface.co/pipecat-ai/smart-turn-v3) (BSD-2). Private
mode: Meta Omnilingual ASR through sherpa-onnx. Backup voices: [Piper](https://github.com/OHF-Voice/piper1-gpl) (GPL); the Hindi
one is for non-commercial use only. Check all licences before any commercial use.

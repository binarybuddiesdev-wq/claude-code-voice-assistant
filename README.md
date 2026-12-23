# Friday: talk to Claude Code

Say a wake phrase, speak, and hear a short reply. Works in every project on this Windows computer.

## Install (this or another computer)

1. Double-click `install.cmd`. It offers to install Python if that is missing, learns your wake phrase and your voice, and starts Friday.
2. Restart any open Claude Code window.

Then press the Windows key and type **Friday** to open its window.

Without private mode, Claude Code must be signed in with a claude.ai account, because it then turns your speech into text.

## Use

Say "Hey Friday", wait for the two rising tones, then speak. Friday sends your message about 1.6 seconds after a sentence
that clearly ended, and waits up to 3.9 seconds when you seem to be thinking. After each spoken reply it listens again for
12 seconds, so you can answer without the wake phrase. Short answers such as "yes" are sent too.

- **Interrupt:** start talking while Friday speaks (about a second is enough), or press stop on the widget. This needs your voiceprint,
  and your voice must be about as loud as the speakers; with headphones it always works.
- **Say to Friday itself:** "repeat that", "speak slower", "speak faster", "normal speed", "go to sleep", "listen only to me",
  "listen to my friends", "listen to everyone". Anything else goes to Claude, which can also change these settings for you.
- **Spoken alerts:** when Claude needs a permission, when a spoken task fails, and when a typed task took over two minutes.
- **Small permission questions by voice:** teach it once with `friday answers`, then say "Yes, allow it" or "No, stop there". Only in *your*
  voice, only for requests you spoke, and only to look at files, change a file inside the project, or run its tests, lint or build.
  Anything that deletes, pushes, installs, touches passwords and keys, or sets up what runs by itself stays on the keyboard, and
  so does everything Friday does not recognise. The question is on the screen too: look there when in doubt.
- **From any window:** when you call while another program is open, Friday brings Claude Code to the front (`friday any-window off` stops this).
- **News during long work:** a short line about once a minute, when Claude has something to say (`friday updates off`).
- A single low tone means nothing was sent; `friday status` says why.

## The app

- **Widget:** the small window in the corner. It shows what Friday is doing. Drag it anywhere. Its microphone button switches the
  microphone off and on; while Friday speaks there is a stop button. Click its picture to open the large window.
- **Window:** every setting, the history, and your names, voices and friends. Press the Windows key and type Friday, click the
  widget, say "open settings" after the wake word, or run `friday settings`. Closing it does not stop Friday.
- A change in the window works at once, and a change by voice or command shows up in the window.

| Command | What it does |
|---|---|
| `friday on` / `off` / `pause` / `resume` / `status` | Start, stop, take a break, look |
| `friday startup on` / `off` | Start when you sign in to Windows |
| `friday name "Jarvis"` | Another wake word, in any language. You say it three times, once; every name stays saved, so going back is instant |
| `friday names` | Every name you taught, and which ones work now (`friday name "Jarvis" --again` records one afresh) |
| `friday also "Friday"` / `friday not "Friday"` | Add one more wake word, or remove it |
| `friday settings` | The Friday window |
| `friday answers` | Learn your yes and no for small permission questions |
| `friday sarvam-key` | Save a [Sarvam](https://www.sarvam.ai) key for the Telugu voices kavitha, pooja and tarun |
| `friday me` | Learn your voice (20 seconds, alone, in a quiet place) |
| `friday friend "Ravi"` / `friday forget "Ravi"` | Add or remove the voice of a friend |
| `friday listen me` / `friends` / `everyone` | Whose voice counts |
| `friday language telugu` | Also english, hindi, tamil, kannada |
| `friday voice ava` / `friday speed slower` | Another voice, another speed |
| `friday private on` / `off` | Your voice never leaves this computer (downloads 290 MB once) |
| `friday local-voice on` / `off` | Speak only with the plainer voice on this computer; nothing Friday says goes online |
| `friday material carbon` / `movement calm` / `text-size large` / `corner left` | How the window and the widget look |
| `friday protect` | Let no other account on this computer change Friday's program files (done by the installer) |
| `friday sensitivity easy` / `normal` / `strict` | Wake up more readily, or avoid false wake-ups |
| `friday silence 5` / `friday smart-end off` | The longest silence before sending; always wait that long |
| `friday replies voice` / `always` / `never` | When to speak |
| `friday alerts`, `updates`, `any-window`, `voice-answers`, `on-it`, `widget`, `on-top`, `conversation`, `learn` + `on` / `off` | Switch single features |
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
  private mode only the finished text goes there, Claude Code's own voice input is switched off, and Friday sends nothing at
  all when its speech model is missing. Its text is plainer: English words in a Telugu sentence are written in
  Telugu letters, and Claude is told to read them by sound.
- Only the one line marked 🔊 in a reply is sent to Microsoft's online speech service. `friday replies never` stops that.
  `edge-tts` is an unofficial client for that service, so it can stop working. Then, or without internet, a plainer voice on
  this computer speaks (Telugu, English and Hindi).

- Paused means that the microphone is really off, not only ignored.

## Security

- **The window** is a page from this folder without any way to the internet: name lookup is switched off in its browser part, its
  content policy forbids connections, it cannot open another page, and it opens no network port. It can ask Friday only for a fixed
  list of things, and every value is checked.
- **Your Sarvam key** is encrypted with Windows' data protection, is sent only to Sarvam, and is never shown again.
- **Libraries and the speech model** are installed only when they match the fingerprints published by their makers.
- **Projects you work in** cannot run their own code inside Friday, even when Claude starts a `friday` command there.
- **Permissions by voice** refuse other computers' addresses, disguised file names, links that lead elsewhere, and files with secrets.
  For a file outside the project, the question says so.
- **What this cannot stop:** a harmful program that already runs under your Windows account can do what you can do, and a very good
  imitation or recording of your voice may pass the voice check. So nothing risky can be allowed by voice.

Your settings are in `~/.friday-voice/config.json`; backups of your Claude Code settings are in `~/.friday-voice/backup`.
If you move this folder, run `install.cmd` again.

## Sarvam voices (optional, not free for ever)

The voices kavitha, pooja and tarun come from Sarvam and need an account there. New accounts get ₹100 of credit, about 50,000
letters; after that ₹2 per 1,000 letters (December 2026). Save the key on the window's Voice page or run `friday sarvam-key` in your own terminal, so that the key stays out
of any chat. You can also save it in the window. It is encrypted for your Windows user. With one of these voices the 🔊 line goes to
Sarvam. When it does not answer or the credit is used up, the free voice speaks.

## Tests

`venv\Scripts\python -m unittest discover tests`

## Adding a language

Add one entry to `friday/languages.py`.

## Credits

Window: [pywebview](https://pywebview.flowrl.com) (BSD-3) and [three.js](https://threejs.org) (MIT, source of the wall in `friday/ui/src`).
Fonts: Host Grotesk and Anek Telugu (OFL).
Wake word: Google's speech embedding model as packaged by [openWakeWord](https://github.com/dscripka/openWakeWord).
Speech detection: Silero VAD. End of sentence: [Smart Turn](https://huggingface.co/pipecat-ai/smart-turn-v3) (BSD-2). Private
mode: Meta Omnilingual ASR through sherpa-onnx. Backup voices: [Piper](https://github.com/OHF-Voice/piper1-gpl) (GPL); the Hindi
one is for non-commercial use only. Check all licences before any commercial use.

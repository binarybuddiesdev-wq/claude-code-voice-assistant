---
name: friday-diagnose
description: Use when the voice assistant does not work as expected - it does not wake up, wakes up by itself, does not send, cuts the user off, stays silent, answers late, does not start, or the user asks "why isn't it working". Finds the cause before anything is changed.
---

# Finding out what is wrong with the assistant

Look first, then change. Nearly every fault so far left a line in the log.

1. `friday status`: on, off or paused, the settings, the last lines. **Off is not a fault:** it stays off until the user turns it on. Do not turn it on yourself.
2. `friday check`: microphone, name, voice, Claude Code, speech service. It opens the microphone for two seconds, so say that first, above all when the assistant is off.
3. The log, `%USERPROFILE%\.friday-voice\friday.log`, around the time the user means. Ask for the time if it is unclear. It holds no spoken words, but older lines have names of friends, so keep it here:
   never copy it into a commit, an issue or a search. Look at nothing else in that folder without a reason.
4. Find the line in `docs/TROUBLESHOOTING.md`. Common ones:

| In the log | Means |
|---|---|
| no line at all when the user called | It did not come close to the name. Microphone, distance, or another way of saying it |
| `almost woke up (distance a, limit b)` | Just missed. App, Today page, "Was that you?": **Me**, within ten minutes. Many of these are only noise |
| `something sounded like my name, but not in your voice` | The voice did not fit. Calling again within ten seconds always counts |
| `that was not a voice I know (likeness x, the call y)` | Own messages usually have 0.67 or more; strangers mostly less than 0.35. In between: too short or noisy. The seconds of speech stand in the same line: one or two words are often below 0.5, also your own. A call of 0.42 or more counts as the user's. Several in a row between 0.35 and 0.6: another microphone, a cold, another tone. **Me** on the Today page, or `friday me` |
| `not certain that it was you, but you called and said` | A short "turn off" or "go to sleep" was obeyed after the user's own call. As intended |
| `n people spoke in this message` | Somebody else talked, too, or one voice was taken for two; in a noisy room that still happens in about a quarter of the messages |
| `the voice began n s after the line was ready` | Usually below 1. More: the internet or the voice service. `the small talk decided in n s`: usually 1.5 |
| `voice 1, not known: ...` | Numbers about such a voice. Ask whether the user was alone. Several of these from messages when they were alone show the cause: near the end and quiet means noise or the voice fading, a likeness just below 0.35 means the user in another tone. Never fix it by learning such a voice |
| `answered outside the project` | The small talk took it; Claude Code never got it |
| `the small talk was not ready` | Claude Code got it instead. Internet, or the plan is used up |
| `sent`, but no answer | Claude is busy, or the hooks are not connected: `friday check` |
| `your words wait in the input box for your Enter` | The same, after the user's own call: Claude Code has the words, unsent |
| `the browser did not start`, `Claude Code cannot reach the browser` | The Browser page. WebView2 is missing or broken; or the file `browser.door` in the data folder could not be written |
| `a terminal did not start`, `a terminal could not go on`, `a terminal of the app did not take a key` | The Terminal page. The words behind it name the kind of fault; is the folder still there? Each open terminal is a program `run.py keeper`: never stop one that the user opened |
| `the key to talk is used by another program` | The key that the user chose is taken; another one on the Listening page |
| `you were still talking when I sent it` | It already waits longer by itself. Otherwise `friday silence 5` |
| `the update to ... did not work` / `was interrupted` | The version from before is back. The words behind it say why; after `was interrupted` the assistant is off until the user turns it on |
| `hook failed` / `stopped because of an error` | A fault in the program. Find it in the code |

5. Say the cause in one sentence, and how sure you are. With one single event you suspect; with several alike you know.
6. **Settings before code.** A setting or a new recording that solves it is better than a change. Never loosen the voice check or `permission.py` to make something work.
7. For a fault in the program use the skill `friday-change`: a test that fails first, then the fix. Add a line to `docs/TROUBLESHOOTING.md` when the user could meet it again.

Judging many events needs numbers, not a feeling: count them with a small script that prints only numbers, and compare with the time after the last change to the program.

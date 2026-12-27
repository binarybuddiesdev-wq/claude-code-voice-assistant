# First steps: getting to know each other

For the first day after [INSTALL.md](INSTALL.md). Ten minutes are enough; the rest it learns by itself.

## Is it connected to Claude Code?

You need not do anything for it. The installer adds the assistant to your own Claude Code settings, for every project.

- **No second sign-in.** The assistant has no account of its own. It uses the Claude Code that you use already, with the sign-in that is there.
- **In the app, too.** Its Terminal page holds real terminals. Type `claude` there: it is the same Claude Code with the same sign-in, and it goes on when you close the window. The app then shows what each Claude does, and which one needs you. An address there opens in the browser beside it (Alt+B); **Allow it** on a new page lets Claude try out there what it built.
- **No restart.** Claude Code notices the new connection by itself, also in windows that are open.
- **Claude Code comes later?** Install it and sign in once; the connection is there already.
- **Lost, for example after you set up Claude Code afresh?** Turn the assistant off and on: it connects itself again.

To look: the app's Help page, **Look now**, or `friday check`. The line "Claude Code" says "Connected, and signed in", or what is missing. The one thing it cannot do for you: the voice input of Claude Code
needs a claude.ai account, not an API key. With a key, type `claude` in a terminal, then `/login`.

## 1. Teach it its name

The installer asks for a name and has you say it three times.

- Two or three syllables that you do not say all day: "Hey Nova" is better than "Ok".
- Say it the way you will really call it: from the place where you sit, not louder and not slower than usual.
- "That sounded different" is no fault. Say it again, always the same way.

Later: the app's Listening page, or `friday name "Hey Nova" --again` to record it afresh.

## 2. Teach it your voice

Twenty seconds of talking, so that other people are ignored. This matters most for how well it works.

- Alone, in a quiet room, no television or music, with the microphone that you will use every day.
- Talk normally, in the language you will use, without long pauses. Nothing comes to mind? Tell what you did yesterday, or read these lines aloud:

> Good morning. Today I want to finish the page I began yesterday, and then look at the tests. If something goes wrong, tell me what it was and how we can put it right.
> After lunch I will go for a walk, buy some fruit, and call a friend. In the evening I want to cook, listen to some music and go to bed early.

- "I did not hear enough speech": go on talking until the second tone. "That did not sound like one person": somebody or something else could be heard.

Later: the app's People page, **Learn again**, or `friday me`. Do that with a new microphone or headset, too.

## 3. The first talk

1. Say the name. Wait for the two rising tones and the red **REC** in Claude Code.
2. "Tell me in one sentence what this folder is for." A whole sentence: one or two words are hard to recognise as your voice.
3. Stop talking. It sends by itself about a second later, and speaks the answer.
4. Go on without the name: it listens for another 12 seconds.

## 4. Things to try on the first day

| Say | What it shows |
|---|---|
| "Remember that I like short answers" | It remembers you, in every project |
| "Tell me a joke", while Claude works | Small talk beside the work, which goes on |
| "Not X, I said Y" | It learns words that were written wrongly |
| "Remind me in ten minutes to drink water" | Reminders |
| "Speak slower", "repeat that" | Orders to the assistant itself |
| "Cancel that" | Claude stops |
| "How far are you?", while Claude works | You hear it, and the work goes on |
| "Good morning" | What was finished last, and what comes today |
| "Turn off" | The microphone closes, and stays closed until you turn it on |

Your language for the answers: `friday language telugu` (or hindi, tamil, kannada, english), or the app's Speaking page.

## 5. Only if you want

- `friday answers`: it learns your "Yes, allow it" and "No, stop there" for small permission questions.
- `friday friend "Ravi"`: another person talks for 20 seconds, then it knows them, too.
- `friday group on`: several people talk to it together.
- A key instead of the name: the app's Listening page, **Also listen when I press a key**.
- Short commands of your own, such as "ship it": the app's Listening page, under **More**.

## What it learns by itself

Your other tones (tired, in a hurry), how you call it, how long you pause, your words, and which of them mean work. So it is better after some days than on the first. It learns only from messages that were clearly yours. You can see
and delete what it knows on the Memory page, beside People.

## When it does not understand you

| What happens | Do this |
|---|---|
| It does not wake up | Call once more. Then the app's Today page, "Was that you?": **Me** |
| A low tone, nothing sent | It was not sure that it was you. Are your words in the input box? Enter sends them. Otherwise say a whole sentence, or press **Me** on the Today page; if it happens often, `friday me` |
| It sends too early | Just go on talking. It notices, and waits longer from then on |
| Wrong words | Tell Claude what you said: "not X, I said Y" |

More in [TROUBLESHOOTING.md](TROUBLESHOOTING.md) and [USAGE.md](USAGE.md).

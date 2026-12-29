# When something does not work

Start with the Help page of the app, or `friday check`: it looks at every part and says what to do. Then `friday status` in a new PowerShell window. It shows whether the assistant is on, and its last messages say what happened.
The whole log is `%USERPROFILE%\.friday-voice\friday.log`. It holds no words that you said, and no names of friends.

## What the tones mean

| Tone | Meaning |
|---|---|
| Two rising | I am listening, speak now |
| One middle | Your message is finished |
| One low, or two falling | Nothing was sent; `friday status` says why. After a permission question: two rising mean that your yes was heard, two falling your no, one low neither |
| Two low | It wanted to say something, but no voice could speak. Your message was not lost; read the answer on the screen |

## While talking

| What happens | What to do |
|---|---|
| It does not wake up, and the log says `almost woke up` | Press **Me** under "Was that you?" on the app's Today page within ten minutes. If it goes on: `friday sensitivity easy`, or record the name afresh: `friday name "<your name for it>" --again` |
| It wakes up by itself | `friday sensitivity strict`, or a longer name such as "Hey Nova" |
| Your words appear while you speak but are not sent, and the log says `that was not a voice I know` | The assistant was not sure that it was you. It says so and listens again, or leaves your words in the box for your Enter. Speak a full sentence: one or two words are hard to recognise. Press **Me** under "Was that you?" on the app's Today page within ten minutes, and it learns how you sounded. If it happens often, your voice or microphone sounds different now: `friday me` |
| "Your words are in the box", and the log says `your words wait in the input box for your Enter` | It was not certain of your voice after your own call. Read them, then press Enter to send them, or call again |
| Your key does nothing | `friday check` says whether another program has it: choose another one on the Listening page. It does nothing while the assistant is paused or off, and only a low tone while a question is open |
| `the key to talk was held down` | Press it shortly and let it go: it begins when you let go |
| "I don't see that project open" | Send one message in that window first. Say the whole name of its folder, then "project" |
| `your message did not arrive whole in the other project` | The text window lost letters, so nothing was done with it. Say it there, or in English words |
| `your message could not be passed on to the other project` | Something is written in the box of that window, or a question is open there. Nothing was sent. A window without a console of its own, such as the panel of an editor, cannot be reached |
| Tones, but no red REC, and nothing is written | Close and reopen Claude Code. Check that `friday status` says "Private mode: off". In Claude Code press Space in the empty input box: REC must appear. If it does not, sign in with a claude.ai account |
| "There may already be something in the input box", and the log says `Claude Code did not record` | Send or clear what is written there, then call again. The box is empty? Press Space in it: the red REC must appear. If not, see the row above |
| `your message does not count as sent any more` | Claude Code did not take the words, or you began to type. Look into its input box: press Enter if they are there |
| `the active window changed while you were speaking` | Stay in the Claude Code window until you finish |
| `Claude Code may still be recording` | You were typing in another window, so the assistant did not take the keyboard away. Go to Claude Code and press Escape if you see the red REC |
| `a permission question came while you were speaking` | Answer it on the screen, then say your message again |
| It does not tell you about finished work | Are these your quiet hours? `friday quiet off` |
| `voice 1, not known: ...` although you were alone | The numbers say how much it sounded like you, how loud it was and where it began; no sound is kept. Ask Claude to look at them. Small talk still works then, but nothing is remembered from that message |
| Something for your project was answered as small talk, or the other way round | Say so: "no, that was for the project", or "that was just talk". It is put right and learned. A message that names the project, a file or Claude goes to Claude Code |
| `the small talk was not ready` | The message went to Claude Code instead, nothing is lost. Often no internet or a used-up plan. After two in a row the assistant leaves it out for ten minutes, then longer |
| Your words stay in the input box after small talk, and the log says `did not find the message in the input box` or `could not look into the input box` | Delete them with Ctrl+U, and ask Claude to look at it: it takes away only what it recognises as your message. In the panel of an editor the assistant cannot do it for you |
| `the part "..." failed` | The answer is not affected, only what this part adds is missing. The words behind it say why |
| It does not remember something | It remembers from the day you got a version with a memory; of the seven days before today it also knows what the spoken answers reported. `friday memory "a word of it"` shows whether it is there; try another word for it, too. Not kept: what was said while the assistant was off or paused, with other people or a voice that was not certain, with `friday learn off`, an answer that you stopped, and a sentence with a password. With `friday listen everyone` it cannot know that it is you, so nothing spoken is remembered once it has learned your voice |
| `left out a note that did not come from you` | Nothing to do: Claude noted something that stood in a file or a page, not in what you said. Is it true? Say it yourself |
| `the memory failed` | The answer is not affected, but this talk may be missing. If it comes often, look at the words behind it: is the disk full? |
| `the lively voice did not answer` | Another voice spoke instead. If it comes often, delete the folder `lively-voice` in `%USERPROFILE%\.friday-voice` and choose the voice again: it is downloaded anew |
| Words are spelled wrongly | Tell Claude what you really said: it remembers the word for the next time (`friday heard` lists them). In private mode also try `friday private off`: Claude Code's own voice input is more exact |
| `something sounded like my name, but not in your voice; ignored` | Usually a television or another person. Was it you? Call again within ten seconds, the second call always counts. If it happens often: `friday me` |
| `the active window is not running Claude Code` | Open Claude Code first |
| `a permission question is open` | Answer the question on the screen with the keyboard |
| It cuts you off | Go on talking: it notices and waits longer from then on. If that is not enough: `friday silence 5`, or `friday smart-end off` |
| It answers in writing but not aloud | `friday replies voice`; it speaks only when *you* spoke. `friday test` checks the wake name, `friday say "hello"` the voice |
| `is damaged and was left out` | Something the assistant had learned by itself could not be read; it learns it again. `a file in friends`: the voice of a friend; `friday backup` says whose. Then `friday friend "Ravi"` once more |
| A friend with a Telugu or Hindi name is shown without its vowel signs | An older version saved it that way. Press **Forget** there, then `friday friend "రాము"` |
| `is damaged and is left out of the backup` | The rest is in the backup, and `friday backup` shows the name of the file. Learn that one again: `friday me`, `friday name "Jarvis" --again` or `friday friend "Ravi"`, then make another backup |
| `left out 1 voice of a friend whose name would make it yours` | A friend was saved as "me", "user" or "the owner". Teach that voice again with the friend's real name |
| "My settings file was damaged" | Or it was gone. The last good settings are back; where nothing could be read, private mode and the voice on this computer are on and answers by voice off. A damaged file is kept beside them in `%USERPROFILE%\.friday-voice`, with `damaged` in its name |
| `these settings have a value that is not possible` | A setting was changed by hand to something that does not exist. The assistant uses the usual value, and for private mode, the voice on this computer and answers by voice the careful one; choose again in the app |
| In group mode it takes two people for one, or one for two | Sit closer to the microphone, one after the other. Teach it the voices that are often there: `friday friend "Ravi"`. The log says how many it found |
| `could not tell who spoke` | Your message was sent all the same, only without names. In group mode a "turn off" in it is then not obeyed. If it comes again, see the rest of that line |
| `hook failed` | A fault in the part between the assistant and Claude Code. Claude still gets your message, but is told that it is not known who said it, so it may ask you once more. If it comes again, ask Claude to look at the rest of that line |
| Its voice suddenly sounds plain | No internet, or Microsoft's voice service did not answer. The voice on this computer takes over. There is one for Telugu and English only; in the other languages you hear two low tones |

## Terminals in the app

| What happens | What to do |
|---|---|
| "Voice works here as soon as Claude Code is running" | Type `claude` in that terminal. Without it your words would be commands, so nothing is written |
| "The terminal did not start" | `friday status` shows the reason. Is the folder still there? For Git Bash, Git has to be on this computer, and for the two of Visual Studio, Visual Studio or its Build Tools in the usual folder |
| "This terminal could not be opened again" | After Windows was shut down, a terminal opens by itself where you were last. This one did not: is the folder still there? **Open it again** tries once more. What stood on the screen before is gone; Claude Code's conversation is not: press Enter behind `claude --continue` |
| "This would run 5 lines at once" | The Command Prompt, or a program in the terminal, runs each pasted line at once. Look at them, and paste again within six seconds if you want that |
| "I have nothing to compare it with" under What changed | The project has no Git folder. "I cannot look into the Git folder": its commits, or a project inside it, lie on another computer that the app does not touch. "Too many folders": looking through them took over four seconds |
| Telugu, Hindi or Tamil letters lie on top of each other in a terminal | It was opened with an older version, or the newer console could not be loaded (`friday/conpty`). End it with × and open a new one |
| "Another program runs in this terminal, and this name could mean something else to it" | You let a file fall on a program that the app does not know, and its name has more than English letters, digits, spaces and `_ . -`. Type it there yourself |
| No Yes and No buttons, although Claude asks | The question has other answers. Choose in the terminal itself |
| Only **Open** beside a Claude that needs you | You can answer from the list only what you could also allow by voice, and only when the whole question fits on the screen of its terminal. Everything else you read and answer there |
| "The question has changed. Read it once more." | Another question came in the same moment. Nothing was answered |
| Claude says it has no browser, or does not use the one of the app | Is "Claude may use it" on (Safety page)? Start Claude Code anew in a terminal of the app: it reads its tools only at the beginning, and in other windows it gets none. Did you move the program's folder? Switch it off and on |
| "Claude Code could not be told about the browser" | Type `claude mcp list` in a terminal: does Claude Code answer? Then switch it on again |
| A website wants the microphone or the camera, or says that you are not signed in | Three dots, **Open in your own browser**. This one gives no website a microphone, and it does not know the sign-ins of your own browser |
| `the browser did not start` | Is Microsoft Edge WebView2 there (Windows settings, Apps)? Close the app and open it again |
| `what websites kept could not be taken away` | A program still held the files. It is tried again when the app opens a page the next time |
| A Claude is missing in the list of agents | It shows those that run in the terminals of the app, not in other windows, and not the helpers that a Claude starts itself |
| The ring looks softer than before | The computer was busy, or its graphics chip cannot draw more. The ring becomes sharper again by itself, within some minutes |
| The ring stands still for a while | Even the lightest ring was too slow for the computer at that moment. It moves again by itself after some minutes. Always so? Close programs that need the graphics chip, and look whether Windows' "Animation effects" is on (Settings, Accessibility, Visual effects) |
| The ring makes the text hard to read | Background: make it darker, or choose Plain |

## Microphone

| What happens | What to do |
|---|---|
| `microphone problem, trying again` | Another program may hold it, or it was unplugged. The assistant tries again every few seconds |
| `the microphone gives no sound at all` | The microphone is muted, by a key on the laptop or in Windows. Step 4 of [INSTALL.md](INSTALL.md) |
| Nothing after the laptop slept | The assistant opens the microphone again by itself within seconds. If not: `friday off`, then `friday on` |

## Installing and starting

| What happens | What to do |
|---|---|
| `friday` is not recognised | Open a new terminal. If it stays, run `install.cmd` again |
| `The assistant needs Python` although it is installed | It is older than 3.12, or "Add to PATH" was not ticked. Let `install.cmd` install it |
| `THESE PACKAGES DO NOT MATCH THE HASHES` | A download was damaged or changed. Try again. Never remove the hashes to get past it |
| No matching version of a library | Python is too new for it. Install Python 3.13 or 3.14, delete the `venv` folder, run `install.cmd` again |
| `DLL load failed` | Install "Microsoft Visual C++ Redistributable" (x64) from Microsoft and try again |
| The setup file says that the version before is still used | Close the app and every window of Claude Code, press Back and try again. Until then nothing was changed |
| `Claude Code uses the copy in ..., not this one` | There are two copies on this computer. `friday uninstall` works for the one that is used; the other folder can simply be deleted |
| `belongs to another program` | Another tool already has a `friday` command in `%USERPROFILE%\.local\bin`. Rename that one |
| `friday uninstall` says that it still runs in the background | Everything else is removed. Sign out of Windows once |
| The assistant did not start after a restart | It was turned off before, and stays off on purpose. Open the app and press **Turn on**. Otherwise check Settings → App → Start with Windows |
| You said "turn off" and it stays on | Two words are often too short to recognise your voice. After a call in your own voice the assistant obeys them anyway, and the log says `not certain that it was you, but you called and said`. If you hear only a tone, it was not sure of the call either: call again, a little clearer. `friday off` and the button on the Now page always work |
| "Turn off" by voice went to Claude as a message | Say only "turn off", nothing else, in your own voice. A friend's voice cannot do it, except right after your own call. The button on the Now page always works |
| It cannot be turned on by voice | It cannot hear while it is off. Use the app or `friday on` |
| The app is not in the Start menu | It has the name you gave it last: search for that one. `friday settings` always opens it, and `friday off`, `friday on` makes the entry again |
| The task bar shows the old name | It was pinned under the old name. Unpin it, open the app and pin it again |
| The app shows a plain sky without the glass | The graphics part of this computer cannot draw it, or its driver is too old. Everything else works as usual; a newer driver from Windows Update may help |
| The app does not open | Install Microsoft Edge WebView2, see step 1 of [INSTALL.md](INSTALL.md) |
| Nothing works after moving the folder | Run `install.cmd` in the new place |
| `the update to ... did not work` | The version from before is here again, and nothing of yours is lost. The words behind it say why. "still running": close the app's windows, `friday off`, and try again. Otherwise wait for the next version, or tell us |
| "is not signed by the makers" | Something between you and GitHub changed the answer, or the project's place was broken into. Nothing was changed. Try another network; if it stays, please report it, see [SECURITY.md](../SECURITY.md) |
| "There is no finished version to get yet" | The makers have not published one yet, or the project is not public |
| "An update is being finished" | Wait a minute. After a power cut in the middle of an update the version from before is put back; then turn the assistant on yourself |
| You called, it took your message, but no answer comes | Claude is still busy. `friday status` shows "sent" when your message arrived, and "asked it to read your message now" when it was waiting. Needs Claude Code 2.1.275 or newer |
| Space does not record while the assistant is off | It works as you had set it before. Type `/voice hold` in Claude Code (hold Space, speak, let go, press Enter); the assistant remembers it. In private mode it stays closed |
| `friday check` says that Claude Code is not connected | `friday off`, then `friday on`: it connects itself again |
| `Its settings file cannot be read` | Claude Code's own settings are damaged, and the assistant leaves them alone. `friday off` and `friday uninstall` say so, too, and do the rest. See the next row |
| Claude Code complains about its settings | Backups are in `%USERPROFILE%\.friday-voice\backup`; copy the newest good one to `%USERPROFILE%\.claude\settings.json` |

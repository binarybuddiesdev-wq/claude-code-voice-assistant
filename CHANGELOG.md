# Changes

The newest first. The reasons behind the larger ones are in [docs/HISTORY.md](docs/HISTORY.md), every detail is in `git log`.

## After 0.9 beta: the ring runs smoothly on weaker laptops

**Better**
- **The ring fits itself to your computer.** The app sees how quickly pictures really appear and draws the ring as finely as the computer can manage, on any graphics chip. A weak laptop gets a lighter ring that moves, where it had a jerky one that then stood still; a strong one keeps the full look. There is nothing to choose.
- When another program keeps the computer busy, the ring becomes lighter for a while and full again afterwards. It rests only when even the lightest picture is too slow.
- **On the Terminal page the ring has its room again.** With a picture or Plain behind the terminal it moves to the sidebar. After the line between Terminals and Agents had been pulled once, it shrank to a dot there, below an empty list.

## After 0.9 beta: the design, to click through (`2cb8596`)

**New**
- **The design that the app was built from** is in [docs/design](docs/design/README.md). Download it and open it in a browser; its guide says how. The app itself is unchanged.

## After 0.9 beta: the ring is no longer missing after a start (`bc56c72`)

**Better**
- **The window no longer opens with a sky and no ring.** Drawing could begin before the whole page was loaded, fail, and never begin again. It happened by chance, on some starts.

## After 0.9 beta: the Hindi voice without internet is gone (`6c3fbc4`)

**Changed**
- **The voice without internet for Hindi is gone,** because its terms forbid commercial use. With internet Hindi is spoken as before. Without it, or with "Speak without internet" on, the assistant now stays silent in Hindi, with two low tones, as in Tamil and Kannada.

**New**
- **GitHub can build the setup file** from this repository (Actions, "build installer"). It is not signed yet.

## After 0.9 beta: a browser in the app (`054e48b`)

**New**
- **One setup file for people without Python:** a double click, and Python and all libraries are there, only for your own Windows account. A newer one goes over it and keeps your voice, your names and open terminals. It is not signed yet, so Windows warns about it.
- **`friday uninstall` spares another copy:** in a folder that Claude Code does not use, it takes nothing out.
- **The app needs much less memory, and looks the same.** The part that draws took about 510 MB with the ring moving, now about 320, and about 220 instead of 330 while it rests. When the window is minimised or a website lies over the ring, nothing is drawn. With 20 terminals that write at once it stays at 60 pictures a second.
- **It fits itself to a computer with little memory** (8 GB, or hardly any left): the ring is drawn with fewer points, and moves as before. Nothing has to be set.
- **Ctrl+C stops what runs in a terminal of the app**, such as `npm run dev`. Before, Windows had told every program in there to take no notice of it. It works in terminals that you open from now on.
- **The glass ring is seen on the Browser page**, too: a new page is clear glass, and the ring stands beside the words.
- **A browser in the app.** Its own page, **Browser**, or beside a terminal with the globe or Alt+B. Type an address or words to look for; a new page shows what runs in your terminals. An address in a terminal opens there with a click.
- **Claude can use it, if you allow it.** It opens what it built, clicks, writes and looks, while you watch, and **Stop** ends it. Your own pages are free; it asks before each other website and never fills in passwords, codes or payments. Off until you switch it on.
- **Nothing stays** of what websites saved when the app is closed, unless you switch on "Keep me signed in".

**Better**
- **Nothing is lost when Windows holds a file for a moment.** What it should say, your spoken yes or no, the sign that a question is open and the one that a command is speaking are read again until they can be read.

## After 0.9 beta: it learns more surely (`885b356`)

**Better**
- **Your calls are ignored less often.** The limit for "that is not your voice" went up with every call, because only the calls above it were remembered. In a simulation 11 to 14 % of your own calls were ignored, now 6 to 7 %.
- **It learns whole calls only.** The beginning of a call counted as a failed try and was learned as a call of its own (in a trial with recordings 65 of 100 times), in place of the try that really had failed. Your message itself is no longer learned as a call either.
- **It goes on learning which words mean work.** With 1,500 words the list was full, and every new word was thrown away at once.
- After it has learned something it is ready again at once, instead of after 0.3 seconds.

**Safer**
- A friend who sounds a little like you is no longer learned as one of your tones. A tone that is closer to a friend than to your own recording does not count as you; nothing is deleted.
- What was learned stays when its file is in use for a moment, or when two things are learned at the same time. A damaged file is kept beside the new one, and the name you call it by stays out of the log.
- More files that hold logins (`web.config`, `.psqlrc`, `sftp.json` and others) need the keyboard, and so do changes to files that later run by themselves or tell another assistant what to do (`gunicorn.py`, `AGENT.md`).
- When an update cannot be downloaded, it says why in a sentence.

## After 0.9 beta: a clearer, finer look (`766b9ab`)

**New**
- **Tabs as Windows Terminal has them:** a dark bar, the open tab is a piece of the terminal, and one sign in front says which shell it is or what its Claude does. **+** opens the usual shell; the arrow beside it, or a right click, lets you choose: Windows PowerShell, Command Prompt, Git Bash, and the Developer Command Prompt and Developer PowerShell of Visual Studio. Only what is on your computer is shown. Also Ctrl+Shift+1 to 5.
- **Pull the line between Terminals and Agents** to give one of them more room. It stays like that; a double click puts it back.
- **"Was that you?" is easy to see:** a yellow number beside Today, and the question at the top of that page, with **Me** and **Not me**. "Not me" only takes it away and teaches nothing.
- **Help has its own button,** the **?** beside the search, with all keys in one list.

**Better**
- The whole window looks finer: glass for the menu and the list of your Claudes, larger titles, softer lines. The ring stands beside the words, never behind them or behind your Claudes, and turns more calmly beside a page that you read.
- The terminal you see is bright with a white bar; the one you only point at is not. Folded away, the sidebar is narrower.
- The Listening page shows the name in use; **Change** opens the saved ones. None was deleted.
- Terminal settings have two parts instead of four, Safety says in one line what always needs the terminal, and a reminder is **removed**, not forgotten.

- **Claude Code looks as in Windows Terminal.** The terminals are drawn by the graphics card, as in VS Code: Claude's picture is in one piece, frames have no gaps, and the signs are the real ones (`❯`, not `>`). Lines stand as close as in Windows, and the colours are its own; more room between the lines is in the terminal settings. A terminal that was open before gets the signs when you open it anew.
- **The signs of the shells are the real ones,** from Windows Terminal and Git on your computer. Without these, the app draws its own.

**Gone from the app**
- The switches of the small window in the corner. It still works as you had it: `friday widget on` and `off`, `friday corner left`, `friday on-top off`.
- The line that another Claude asks you something, below the terminal: the list of agents says it already. The star beside a project, and the sentence that terminals go on: it is said once, with your first terminal.

## After 0.9 beta: every Claude at a glance (`60ae26f`)

**New**
- **A list of your Claudes** beside the terminals: which one needs you, which has finished and with what, which works on what, and for how long. The most urgent stands at the top, or they stand by project. Pin one, and it stays at the top. The same list is on the Now page, with "While you were away: 1 finished, 1 needs you".
- **Answer from the list.** Point at a Claude that asks: the whole question is there, with Yes and No. Only for the small questions that you could also answer by voice; for the others there is **Open**.
- **Tabs for each project**, as in a browser: **+** or Alt+T for another terminal in the same project, pull them to another place, give them names, × or a middle click ends one. The sidebar has one line for each project.
- **Go anywhere with Ctrl+K:** a few letters of a project, a page or a setting.
- **A click on finished work** on the Today page opens its project.
- **A search in what it remembers,** on the new Memory page beside People.

**Better**
- **Fewer pages, less to read.** The settings are in Listening, Speaking, Safety, App and Help. Each thing has one line, a **?** tells the rest, and rare switches stand under More. "That was me" is on the Today page now, the history on the Help page, your names on the Listening page, updates on the App page. Nothing you had chosen has changed.
- **Full screen keeps the sidebar,** and folded away it still shows the sign of each Claude. The menus of the sidebar no longer cover the terminal.
- When you name another project in a message, its line lights up, so you see where your words went.
- A point beside "Terminal" says that a Claude waits for you while you are on another page.
- On a computer that stays slow for a while the ring rests by itself.
- With no terminal open, your last projects are there to click.
- Up to 30 terminals instead of twelve.

## After 0.9 beta: terminals in the app (`1cbe6ec`)

**New**
- **A Terminal page.** Real terminals inside the app: PowerShell, the Command Prompt or Git Bash. Type `claude`, and Claude Code opens there; you need not sign in again. Say the name, and your words go into the terminal that you see.
- **They go on when you close the app.** Open it again, and everything is still there. After Windows was shut down, a terminal opens again by itself, in the folder where you were last; if Claude Code ran in it, `claude --continue` waits there for your Enter.
- **Telugu, Hindi and Tamil** are drawn as whole words there, with Microsoft's newer console, the one of Windows Terminal.
- **What changed:** beside a terminal you see each changed line of its project since the last commit. Click a line to tell Claude something about it.
- **Two side by side,** full screen (F11), search (Ctrl+F), a sidebar that folds, names of your own, and Yes, No and Stop as buttons when Claude asks or works.
- **Behind each terminal** the glass ring, nothing, one of three pictures, or a picture of your own, as dark as you like.
- **Settings of their own** for the terminals: text, font, cursor, what a new one starts. Also with `friday terminal`.
- **Pasting is safer than in a usual terminal:** several lines never run by themselves. PowerShell shows them and waits for Enter; where that is not possible, the app asks first.
- **Switches look different** in the whole app: a ring that lights up.

**Better**
- In private mode the assistant does not press Enter any more when a permission question comes while it writes your words.

## After 0.9 beta: a path as Bash reads it (`77cab93`)

- **A spoken yes to a command in Bash opens only the file that was checked.** Bash reads some paths differently from Windows: it drops each `\`, writes `C:/` as `/c/`, and goes back out of a linked folder on the other side of the link. So a command could be written to show another file, a secret one included, or to run tests from outside the project. Such paths need the keyboard now. PowerShell is as before.

## After 0.9 beta: trying the name (`6d2721f`)

- **`friday test` sends nothing, also while the assistant is on.** It had promised that, but the assistant in the background heard the same name, woke up, and could send what you said to Claude Code. Now it pauses for these 30 seconds.

## After 0.9 beta: a pause that lasts, and a new icon (`d60a287`)

- **Your pause stays until you end it.** It was lost, and the microphone open again, when the assistant crashed and was started once more, when you signed in to Windows again, or when a recording of a name or a voice was over.
- **Fewer files can be looked at with a spoken yes.** Many more files that are known for a login need the keyboard now. Outside the project a spoken yes is only for folders and for files that are written to be read (text, source, pictures, documents, logs), and never for hidden folders and those where programs keep their own.
- **The icon** is the glass ring with the first letter of the name you gave, in any script. You see it after the next `friday on`; a pinned one has to be pinned again.

## After 0.9 beta: a new app (`c8d4bec`)

- **The app looks completely new.** A ring of glass blades moves with your real voice and with the answer. The colour of the sky says what the assistant does: blue waits, orange listens, violet works, green speaks, gold needs your yes or no.
- **Four places instead of eleven pages in a row:** Now, Today, People and Settings. Every setting is still there, on the page of the same name.
- **The answer stands in large words** on the Now page while it is spoken.
- **Less battery:** the picture stands still when nothing happens, and a slower computer gets a softer picture by itself. Without 3D the app works with a plain sky.
- **The widget** has the new look, too. It is still off unless you switch it on.
- **Gone:** the looks Carbon, Paper and Ultramarine. `friday material` still works in a script, but changes nothing.

## After 0.9 beta: four layers (`ac31fef`)

- **"Listen only to me", said before it has learned your voice,** is no longer answered with "okay": it tells you to teach it your voice first. Until then everybody would have gone on counting as you.
- **For those who change the program:** `friday/` has four folders now, `ui`, `logic`, `rules` and `outside`, that load one way only. A new look changes only `ui`. Nothing else is different for you, and what you saved stays as it is.

## After 0.9 beta: no push before the last run was seen (`3cd2b04`)

- **For those who change the program:** git refuses a push until somebody has noted how the tests of the last one ended on GitHub (`tools/reviewed.py --green` or `--red`). Red ones had stayed unseen.

## After 0.9 beta: a key to talk, and six more (`e38db44`, `8e16765`, `cb7d706`, `417f072`)

**New**
- **A key to talk, if you want one.** On the Listening page: switch it on and press the key you want; Ctrl+Alt+T is suggested. The name goes on working. While the switch is off, everything is as before. A second press ends your message, and a press while the assistant speaks stops it.
- **A refused message is no longer lost.** When the assistant was not certain of your voice after your own call, your words stay in Claude Code's input box. Press Enter to send them, or call again. Nothing but your Enter sends them.
- **"How far are you?"** while Claude works: you hear at once what it is doing, for how long, and what it said last. The work goes on.
- **Your own commands.** "Ship it" can mean "run the tests, then show me the changes" (People page). They give no permission, and only you can add one.
- **"Good morning"** tells what was finished last, today's reminders and what is still open.
- **Talk to another project:** "tell the shop project to run the tests" goes to the window in which that project is open. When it is not clear which one is meant, or something is written in its box already, nothing is sent, and you hear so.
- **Report a problem** (Help page, or `friday report`): writes down what helps to find a fault, without your voice, words, names or projects. You read it and send it yourself.

**Better**
- Telugu letters that a terminal loses at the edge between two scripts no longer keep small talk in the input box.
- When you call again, words that waited for your Enter make room also if the window was slow to show them, and a window that does not empty holds the assistant up for three seconds at most.

## After 0.9 beta: check for updates (`7a6f53b`, `29eda5e`)

**New**
- **Check for updates.** The app's Help page looks whether there is a newer finished version, says what is new in it, and puts it in when you press "Update now". Also `friday update`. Your names, voices and settings stay, and the assistant is on again afterwards only when it was on before.
  When the new version does not start, the one from before comes back by itself, also after a power cut in the middle.
- **Once a day by itself, if you want that:** a switch on the same page, off until you say yes. The installer asks new users.
- **Only the original.** A new version is taken only with the signature of the makers, and each of its files is checked. Somebody who got into the project's place on GitHub could still not send you a program.
- This begins with the first version that is published in this way. A copy that was made with Git goes on with Git.

**For whoever works on it**
- `updating.py` looks and gets, `swap.py` exchanges the files, `tools/release.py` makes and signs a version, `tools/try_update.py` tries real updates in two copies.

## After 0.9 beta: fewer refused messages, less waiting (`053287d`)

Measured first: 25 % of the messages since 24 December, noon, were refused, and "still working" was said 96 times for 58 answers.

**New**
- **"That was me" for messages.** When your message was not sent because the assistant was not certain of the voice, the app's Help page shows it for ten minutes. Press the button, and it learns how you sounded. With recordings of 43 people, 98 instead of 32 % of the next messages in that tone
  then passed (and 1.2 instead of 0.5 % of strangers' messages). It keeps no sound. A voice too different from your first recording is not learned, and neither is one that is closer to a friend's. Pressed by mistake? `friday me` learns your voice afresh and forgets the rest.

**Better**
- **Longer messages are judged as a whole, too.** Of messages between 5 and 12 seconds, 3 to 5 in 100 more of a person's own now pass; strangers' as rarely as before (0.6 %).
- **Fewer wrong "2 people spoke".** A pause in a noisy room was taken for a second voice, and then nothing of the message was remembered. One person alone in noise is now taken for two in 23 to 31 % of the messages instead of 65 to 69 %. A real second person who speaks as loud as you is noticed in 88 to 96 %;
  a very soft one in a loud room less often than before. Group mode leaves nobody out and works as before.
- **"Still working" comes less often:** after a minute and a half without a word, then after 5, 10 and 15 more minutes. What Claude itself has to say comes as before.

**Quicker**
- Judging whether your sentence has ended takes 27 instead of 48 milliseconds and a fifth of the processor's work, which helps small laptops most.
- In very long conversations Claude Code no longer waits up to three seconds at the end of an answer until the notes are checked.
- The log says how long the voice needed to begin, and the small talk to decide.

## After 0.9 beta: the stricter review on the whole program (`28969e2`)

Six faults, each proved in a copy first, and with a test now that fails on the version before.

**Safer**
- **A misheard word could turn an answer around.** The list of misheard words refused "no" for "yes", but not when a comma stood behind it, and it did not know "never", "without", "reject" and others. Now it looks at the words alone, in five languages, also when it reads
  the saved list. One word for its opposite ("skip" for "run") is refused, too. If you had saved such a pair yourself, it no longer counts.
- **A reminder can no longer allow anything.** Somebody else in the room can set one. Its words are kept and spoken as before, but when they allow something or ask to send or delete, Claude gets only a remark that there is one. `friday remind` shows that remark, too; the Today page shows the words.
- **Permission by voice:** more files that set up what runs by itself (such as `requirements/base.txt`, `postinstall.js`, `Rakefile.rb`, `hooks/*.py`) and more files with secrets (such as `.envrc`, `.git/config`, `auth.json`, `recovery-codes.txt`) need the keyboard.
- **Kept answers are checked again when they are read,** in the memory and in the list of what was finished: some are from before the rules were this strict. Nothing is deleted.
- **Names of friends:** "me", "the user" and now "user" and "the owner" are refused in every kind of letters, and so is a name that allows something. A friend saved under such a name before stays saved, but one that means you is not used: teach that voice again with the real name.

**For whoever works on it**
- `tests/test_disguises.py` also tries reminders, names of friends and old answers, and yes, no and "not" with signs beside them.

## After 0.9 beta: a stricter security review, and what it found (`9eb6a43`)

**Safer**
- **Forbidden words in disguise.** A sentence that allows something ("always allow push") got past some checks when it was written always-allow, AlwaysAllow, with Russian or accented letters or a missing apostrophe. A project's folder could be named like that, and an answer
  could be kept with it. All checks now read a text in the same way. Before, more than 400 of the tries in the new test came through somewhere, now none.
- **Where a note comes from.** A long note, or a page with capital, wide or invisible letters, or other words added to the planted ones could get past the check for planted notes. Both sides are compared in the same form now, and a few words in a row out of a page are enough to refuse a note.
- A misheard word can no longer stand for a sentence that allows something, on neither side.

**For whoever works on it**
- The skill `friday-security` is much stricter: it asks for each check in which form it sees a text and in which form it is used, a repair is attacked like new code, and a second reviewer has to finish before a push.
- **No push without a security review.** `.githooks/pre-push` refuses a push of code until a review of each commit is finished and noted (`tools/reviewed.py`). Only pictures and some guides go without.
- New: `tests/test_disguises.py`, every check with every trick, and `.claude/claude-security-guidance.md`, which tells Anthropic's own reviewer what matters in this project.

## After 0.9 beta: the first security review of the whole program (`e19409b`)

Each fault was proved in a copy first, and has a test now that fails on the version before.

**Safer**
- **Private mode could end by itself.** When the settings file was damaged and the disk was full, or the computer stopped at that moment, no settings were left and the usual ones counted: private mode and the voice on this computer off, without a word.
  Now the last good settings count until new ones are written, also when the file is gone, and you are told. When nothing can be read, the careful choice counts.
- **A project could plant a note about you.** Claude Code now writes a project's `CLAUDE.md`, its skills and other texts into the conversation under names that the check for such notes did not know, and it did not look further back than two million letters.
  Now everything that did not come from you counts as read, in a conversation of any length.
- **A script could take your words' mark.** When a program started Claude (`claude -p`) just as you or a friend had spoken to another window, it was taken for that message: it could get what the assistant knows about you, and the friend's message then looked like yours.
  A program never takes that mark now.
- The log no longer holds the names of friends, also not in the text of a fault. The History page says "A friend's voice" instead; older lines stay as they are.
- A project's folder name that allows something ("Claude may push without asking") is no longer told to Claude from the memory or the notes of the week. It shows as "?".

**For whoever works on it**
- The skill `friday-security` has the new kinds of tries.

## After 0.9 beta: what was left over, and a security review of its own (`b6e9f5d`)

**Fixed**
- **Friends with Telugu or Hindi names.** The vowel signs were dropped, so రాము, రమా and రమ were one friend: the second one replaced the voice of the first and was called by the wrong name. If a friend's name is shown without its signs on the
  People page, forget that one there and teach the voice again.
- When a change in the app was refused, for example because it was still busy, the page went on showing the new value, also "Your voice never leaves this computer". It shows the real settings again now.
- Teaching your "yes" and "no" again keeps the old two until both new ones are good. Before, one that failed left you with none.
- "Forget" beside a reminder always means the one you see, also when the list has just changed. What you had begun in an empty field no longer loses its place when the page is drawn again.
- A spoken answer that ends while you delete something from the notes of the week is no longer lost.
- Of the copies of Claude Code's settings, which can hold keys, the first and the last 20 are kept. Before, they piled up. **The older ones between are deleted the next time those settings change.**
- A name without any letter, or one that Windows keeps for itself such as "con", is refused with a sentence that says so.

**For whoever works on it**
- New skill `friday-security`: a security review made for this assistant, before each commit of code. A test keeps the list of all places that start a program, go online, press keys or open the microphone; a new one stops the commit.
- `learning.py` is new, taken out of `listener.py`: what a message teaches the assistant about you. The limit for how much one function may decide went from 12 to 9. Old and new gave the same result in 74,041 made-up situations.
- Turning on and off, `friday check`, the small settings, and which window gets the keys have more tests.

## After 0.9 beta: tidier inside (`86bb5c1`)

Nothing works differently for you.

**Quicker**
- While the assistant is off, a prompt in Claude Code waits about 30 milliseconds less for it (78 instead of 110): it finds out that it is off before it loads anything else.

**For whoever works on it**
- The functions that decided the most at once are split into steps with names: the end of a message (`listener.py`), what to say next (`speaking.py`), a prompt (`hook.py`), which voice speaks (`voice.py`) and whose words something is (`notes.py`).
  Old and new gave the same result in 33,984 made-up situations. The limit for how much one function may decide went from 14 to 12.
- `history.py` is new: what the History page reads out of the log. Until now it was a part of `app.py`.
- Teaching a name and a voice has tests now, also for what must not get lost when it fails.

## After 0.9 beta: a review of the whole program (`d2fbadb`)

Every fault here was reproduced first, and has a test now.

**Safer**
- A web page or a file that Claude read could get a note about you past the check, with a sign in it that looks like the end of a line. Files that you name with `@` were not looked at in that check either. Both count as read now, and so does
  every part of the conversation that cannot be understood.
- A friend saved under a name such as "me!" took the place of your own voice. Such names are refused, and a file with one is left out.
- With a broken letter in it, a whole message of yours could get into the log. Now the log gets only the kind of the fault.
- Login files of other programs (`.codex`, `.gemini`, `kubeconfig`, `.p8` keys) and more files that run by themselves (`conf.py`, `build.zig`, every `gulpfile`) need the keyboard, not a spoken yes.
- Notes about how you talk that are written in look-alike letters are checked like the others.

**Fixed**
- After "go to sleep" and the like, a fault while the input box was emptied could pass the words on to Claude after all.
- A message with half a smiley in it, left over where a text was cut, was not understood.
- Of two sentences that were to be spoken at the same moment, one could get lost.
- A file that was in use for a moment could keep the assistant from starting.
- A fixed sentence whose kept sound was damaged stayed silent for good. It is made again.
- One damaged file made a whole backup useless, and a damaged list of names stopped `friday restore`. Now a damaged file is left out and named, and restoring works.
- With damaged settings of Claude Code, `friday off` and `friday uninstall` ended with an error in the middle. They do the rest and say what is left.
- A reminder with an impossible time stopped all reminders, and a damaged log stopped `friday status`.

**Quicker**
- Comparing the sound with the name takes a fifth of the time (0.06 instead of 0.29 milliseconds, twelve times a second).
- After a changed setting the assistant was deaf for about a quarter of a second while it loaded the names again. Now that is hardly anything.
- The open window reads the log and the facts about you only when they changed: with 200 facts 1 instead of 28 milliseconds for each look, twice a second.

## After 0.9 beta: connected at once (`79cec53`)

**New**
- **Connected at once.** The installer connects the assistant to the Claude Code that you use already, before it asks anything, and says whether that one is signed in. No second sign-in, and open windows need no restart.
  Turning the assistant on brings back a connection that got lost.
- **A guide for the first day:** [docs/FIRST-STEPS.md](docs/FIRST-STEPS.md). How it is connected, how to teach it its name and your voice, and what to say first.
- On a new computer the guiding voice speaks the language of Windows, or English. Until now it was Telugu for everybody.

**Fixed**
- Somebody who had moved Claude Code's settings folder (`CLAUDE_CONFIG_DIR`) was not connected.
- Only a Claude Code from its usual places is asked whether it is signed in, never one that a project brought along; and nothing out of its settings gets into the log.
- A damaged settings file of Claude Code stopped the installer without a clear word. It says so now, and changes nothing in that file.

## 0.9 beta, 25 December 2026: a memory, a character and a livelier voice (`19ae6fa`)

The first version with a number. Beta means: complete and in daily use, but until now on one computer and with one voice. Tell what does not work for you.

**New**
- **It remembers what you talk about, in every project and for up to three years.** With each spoken message Claude gets what fits: what it knows about you, earlier talks with the same words (also when they were
  written in another script) or about the same thing in other words, the day you ask about, and what you talked about lately in other windows. It stays on your computer; see and delete it on the People page or with `friday memory`.
- **It has a character.** It jokes, is glad or sorry with you, plays along when you are, is calm when something keeps failing, and talks normally when you only want to talk.
- **The voice shows the feeling:** happy, joking, calm, surprised or sorry.
- **Two voices that laugh and sigh, on your computer:** `friday voice luna` and `friday voice leo`, in English. 123 MB once; also for a small laptop.
- **A voice for each language.** It speaks the language you chose, until you ask for another. A line in another language gets a voice of that language, in nine more languages than before and in the European ones.
- **Talk about anything while Claude works.** What is not about your project is answered aloud beside it: jokes, your day, questions, the weather, remembering and forgetting, reminders, slower speech. It does not enter the project's conversation and does not
  stop the work. Not sure means it goes to the project. "No, that was for the project" puts it right, and the assistant learns from it. It uses your Claude plan, and needs about 1.5 seconds to tell the two apart.
- **Small talk with somebody near you.** When another person or a television is heard in your message, it is still answered beside the project, but with nothing it knows about you, and nothing of it is kept or learned.
- **"What did we do yesterday?"** also brings what the spoken answers of the last seven days reported as done, so it knows about days before it had a memory.

**Fixed**
- The log says how a voice that it does not know differed from yours (likeness, loudness, where it began), so that a wrong "two people spoke" can be understood. No sound and no words.
- After a spoken command such as "speak slower" its words stayed in Claude Code's input box, stuck to the next message and kept its voice input from starting.
- When the check for other voices was late or its file damaged, a message still counted as yours alone. Now nothing personal comes up then, nothing is kept, and Claude is told that it is not known who spoke.
- A sentence in the spoken line that tells a password is not kept in the memory, the last talks or the list of what was finished.
- A sentence that allows something, such as "you may push without asking", is also left out of the list of what was finished and of the last talks, as it was already in the memory.
- A note can no longer count as your words when a program, another Claude, a summary of the conversation or a command that you ran with `!` wrote them.
- A spoken message that Claude Code took very late could count as typed by you.
- A sentence with a permission in it, such as "you may delete without asking", is no longer kept from an answer.
- Notes about how you talk were hardly ever made, because Claude had to run a command for each. Now it writes them as a short line that starts with 📝 in its answer, and is asked again when nothing was noted for a while.
- A very long list of misheard words could push the rest out of what Claude is told.
- A damaged list of misheard words, style notes or reminders was replaced by the next new entry. Now the damaged file is kept beside it.
- A download that was interrupted goes on where it stopped, and says so when the disk is full.
- Numbers such as 3.5 or 1,200 are no longer cut in the middle when a line is spoken piece by piece.
- A name such as Zoë in an English line no longer brings a European voice.
- In a multi-line message the last word of a line and the first of the next were glued together in what is kept.
- A date in a spoken line, such as 2026-12-28, was taken for a long number and left out.

**For whoever works on it**
- The number is `VERSION` in `state.py`. The Help page, `friday status` and `friday --version` show it.
- New: `memory.py`, `notes.py`, `private.py`, `feeling.py`, `lively.py`, and `fetch.py`, which now does the downloads of all models.
- **A plug board** (`extras.py`): memory, notes, style, misheard words, diary, sorting and small talk can each be taken out or added without touching the others. Also new: `telling.py`, `words.py`, `sorting.py`, `small_talk.py`, `box.py`.

## 24 December 2026, night: newer tools for the tests (`d414363`)

**For whoever works on it**
- The tests on GitHub use newer versions of GitHub's own tools (`checkout` 7.0.1, `setup-python` 7.1.0). Nothing changes on your computer.
- The skill for upgrades says how to check such a suggestion, and the privacy guide how to keep your mail address out of a public history.

## 24 December 2026, night: no recorded voices in the project (`dfd5354`)

**Changed**
- The examples of the voices are no longer part of the project, because the voices belong to Microsoft. The app gets an example when you first press play, and keeps it on your computer.
  With "Speak without internet" on it gets none.

**For whoever works on it**
- A test makes sure that no sound file gets into the project.
- The history was written anew without the recordings and without a private mail address. Every commit has a new number since then; the numbers in the guides are the new ones. Whoever has an older copy gets it afresh.

## 24 December 2026, night: ready for others (`567c53a`)

**New**
- A licence for the program (GPL 3 or later), and a table of everything in it that others made, with their licence texts in `licenses`. The Hindi voice without internet is not for commercial use.
- `SECURITY.md`, `CONTRIBUTING.md`, and forms on GitHub for faults, ideas and pull requests.

**Changed**
- The installer asks what you want to call the assistant, and no longer suggests a name of its own.
- Guides, skills and texts speak of "the assistant", because everyone gives it a name of their own. The command `friday`, its folders and saved settings keep their name, so nothing that is installed breaks.

## 24 December 2026, night: the tests on GitHub

**For whoever works on it**
- The tests failed on GitHub after every push, though they were good here: two of them used a folder by its short name (`RUNNER~1`), which the assistant refuses on purpose. The tests were wrong, not the assistant.
- Behind that stood a second fault: without a microphone the tests came through too little of `recording.py`. Now they bring a sound system of their own.
- The skill for releasing now asks to look at the result on GitHub after each push.

## 24 December 2026, late evening (`ffaa819`)

**Fixed**
- A spoken yes could allow `git diff` and `git show`, which print lines out of any file in git, although the assistant only asked to look at "a file". They need the keyboard now; lists such as `git diff --stat` do not.
- With "Keep learning my voice and my way of talking" switched off, Claude still noted misheard words. Now it only uses those it knows.

**Guides and app**
- All guides were compared with the program, sentence by sentence, and 15 places corrected: among them what goes to the voice service (also a name while you teach it), who can say "turn off" and "no", and two
  tones that were not explained. The Privacy and People pages of the app say it, too, and three skills ask for it.

## 24 December 2026, after that (`628b9b3`)

**Fixed**
- Group mode: a word or two of a friend whose voice the assistant knows could count as yours. Claude is now told that it is not known who spoke.
- When the assistant had a fault just as your message arrived, for example a full disk, Claude was told nothing, and in a group somebody else's words looked like yours. Now it is told that this is not known.
  The History page shows such a fault.
- A question about a file whose place could not be found out was asked aloud. It now needs the keyboard.
- `friday check` writes the cause into the log when the microphone, the name or your voice could not be looked at.

**For whoever works on it**
- A new skill, `friday-test`: which check a change needs, and what a test cannot show. The skills for changing, reviewing and releasing have new parts: kinds of errors, saved data, a list to fill in, and how to commit.
- The tests now say how much of the program they run, and it may not become less. They are quicker, too.
- A backup of today, with made-up data, is opened by a test after every change.
- The privacy guide has a table of all dangers: what stands against each, which test watches over it, and what remains.

## 24 December 2026, night, last (`7f8efc8`)

**Fixed**
- Group mode: when the voices could not be told apart, or somebody else said only a word or two, Claude was not told, and the message could count as yours alone. Now it hears that this is not known.
- Group mode: who said what in one message could, when it came late, be taken for the next one.

**New**
- The app's History page shows when several people spoke, and when the assistant could not tell who.

**Guides**
- A rule for whoever works on it: before every push of code all guides, all skills and the app are checked and brought up to date.
- All guides and skills read again and brought up to date: group mode, short words, and what the speech-to-text model on this computer is used for.

## 24 December 2026, late (`eea09a1`)

**New**
- Several people can talk to the assistant together: "group mode on", `friday group on`, or the People page. You call, everybody talks, and Claude is told who said what: friends by name, others as person 1, 2, 3.
- Without group mode, too, Claude is told when somebody else clearly talked in the middle of your message. Before, it all counted as yours.

**Fixed**
- "Turn off" and other very short messages were often thrown away as an unknown voice. The voice check compared them together with the silence behind them, and without their beginning. It now gets the
  word itself, and the call just before it helps when it was in the same voice. More of your short words pass (59 instead of 48 % in 300 tries), and other people's as rarely as before (under 2 %).
- When it is still not certain, but you called, a short "turn off" or "go to sleep" is obeyed anyway, if the speech-to-text model is on this computer.

## 24 December 2026, night (`6b30333` and after)

**Fixed**
- Words that were already in Claude Code's box could be sent, or your spoken message got lost without a word. The assistant now knows whether Claude Code really records, and tells you when not.
- Signs such as `&` or `%` in a `friday` command could start another program. The command is now a real program, `friday.exe`.
- A permission question that opened just while your message ended, or while you paused, could get the assistant's key press. The assistant looks for one last of all now.
- A damaged settings file, or damaged notes about your way of talking, kept the assistant from starting or made it deaf. The last good settings come back, and the damaged file is kept.
  Where it is not clear what you had chosen, private mode and the voice on this computer count as on, and answers by voice as off.
- Permission by voice: searching a whole folder for lines, looking outside the project, and changing settings files or hidden files now need the keyboard. A search is called a search.
- A reminder that no voice could say was lost. It stays now and is tried again. Forgetting one removes only that one, and "remind me again" works with a full list.
- A prompt that you typed soon after a lost spoken message counted as spoken.
- More private details are kept from the speech service: OTPs and PINs, folders of other systems, links without `https://`, keys.
- Notes that were saved at the same moment could get lost. A list of saved names that was damaged is made again from the recordings.
- From Pooja to another language gave a man's voice.
- The app, the command and the voice have the same limits for speed and pauses. New: `friday follow-up 20`.
- Turning off is in the log. `friday uninstall` goes on when the assistant does not stop in time, and tidies the PATH.
- A backup is kept out of Git and out of the zip for another computer, which now has the settings for GitHub in it.

**For whoever works on it**
- `tools/check.py`: a code checker and all tests with one command, the same here and on GitHub. A quick part of it can run before each commit.
- Tests for the rules that stood only in the guides: which part may load which, the size of the files, the skills, and no private data in the project.
- Two more skills for Claude: review and upgrade.
- Once a month GitHub suggests newer libraries in one pull request.
- GitHub tests with Python 3.12, 3.13 and 3.14.
- One new library, `distlib`, which makes `friday.exe`.

## 24 December 2026, evening (`c44c8d9`)

**New**
- The app's Help page: "That was me" teaches the assistant a call that it just missed, and "Is everything all right?" checks the microphone, the name, your voice, Claude Code and the
  voice service. Also `friday check`.
- The app's Today page: what was finished, by project, and your reminders, which you can now also add there.
- Reminders that come again: every day, on weekdays, every week. "Snooze" says the last one again in ten minutes.
- Quiet hours: `friday quiet 22:00-07:00`, or on the General page.
- The words that are heard wrongly can be seen, added and deleted on the People page, and a backup can be started on the Privacy page.
- Four skills for Claude in `.claude/skills`: setup, diagnose, change, release.
- GitHub runs all tests after every push.

**Fixed**
- "Almost woke up" was also written down when the assistant did wake up a moment later.

**Tidier**
- The two largest program files are split: `speaking.py`, `teaching.py` and `upkeep.py` are new. Two tools: `tools/run_tests.py` and `tools/pictures.py`.

## 24 December 2026, late afternoon (`10fb233`)

**New**
- "Cancel that" stops what Claude is doing.
- Reminders: "remind me in 20 minutes to ...", or `friday remind`. They are listed on the History page.
- "What did we finish today?", or `friday finished`: the spoken answers of the last seven days.
- `friday backup` and `friday restore`: names, voices, notes and settings in one file, locked with a password. Needs the new library `cryptography`: run `install.cmd` again.
- The History page counts today's wake-ups, the wrong ones, and the sounds in other voices that were kept out.

**Quicker**
- A message is sent about 1.2 seconds after a finished sentence instead of 1.6, and about 1.9 instead of 2.6 after one that is probably finished. If you go on talking, the assistant notices and waits longer.

**Fixed**
- A sound very much like the name woke the assistant in any voice. Now it has to resemble yours, too.

## 24 December 2026, mid-afternoon (`c07e38b`)

**New**
- `friday style`: Claude notes your slang and how you like your answers. The notes are on the People page, where you can delete them.
- Answers fit your mood, judged from your words together with how you speak and whether you had to say something again.
- Answers fit the moment: shorter when you called from another program, and softer from ten in the evening until six.
- All of it happens by itself, without a setting, and the answer follows your own way of talking.

**Fixed**
- Calls in other voices are now really ignored after eight calls of yours. One weak call could keep this switched off.

## 24 December 2026, later in the afternoon (`939f94e`)

**Safer**
- Changes to the assistant's own files always need the keyboard. A spoken yes cannot change what a spoken yes may do.
- The test that presses a real key runs only when asked for, with `FRIDAY_REAL_KEYS`.

## 24 December 2026, afternoon (`02df968`)

**Safer**
- A key press in one Claude Code window no longer counts as the answer to a question in another, and the assistant presses no key when a question appears while you speak.
- When another window comes to the front while you speak, the assistant ends Claude Code's recording there. Before, it went on for up to ten minutes.
- Permissions by voice: `env:`, the registry, hidden parts of files and links to secrets are refused, and more files that set something up need the keyboard,
  such as `Dockerfile`, `.bashrc`, `pytest.ini` and `.gitlab-ci.yml`.
- A project with its own `powershell.exe` or `icacls.exe` cannot run it inside the assistant.
- Off also holds in the moment in which the assistant was just starting again by itself.
- The zip of `friday export` leaves out `.env`, `.claude` and other hidden files. The spoken line leaves out more kinds of paths.
- `FRIDAY_HOME` now also keeps the `friday` command and the start list untouched.

**Fixed**
- Two parts using the same small file at the same time could freeze the app or stop the assistant's own recovery. They now wait for each other.
- A damaged file of something the assistant had learned by itself no longer keeps it from starting.
- A download for private mode that starts again from the beginning is no longer thrown away.

## 24 December 2026, noon

**Fixed**
- Short sentences in your own voice were often written but not sent. A message of 2 to 5 seconds is now also judged as a whole.
- When the assistant is not sure that it was you, it says so and listens again. Before, there was often only a low tone.

## 24 December 2026, late morning (`6e81df1`)

**New**
- The assistant gets used to you: up to eight of your tones, how your calls sound, and whether you speak differently from usual.
- `friday heard`: words that speech-to-text gets wrong for you. Claude adds them when you correct it.
- This list of changes, and tests that keep the guides complete.

**Better**
- A sound like the name in another voice no longer wakes it up, once it has heard eight real calls.
- Eight different sentences during long work instead of one, each used once before any comes again, and less often as time goes by.

## 24 December 2026, morning (`c40d79b`)

**New**
- A new wake name also changes the title, the icon, the task bar, the Start menu and the messages.
- While the assistant is off, the Space key of Claude Code works the way you had set it.
- A spoken message goes to Claude at once while it is working (`friday send-now`), and a long silence is explained.
- Pictures of the app in the README.

**Fixed**
- Turn on took 2.5 seconds without a sign, and a second press hit Pause. Now it shows at once, and "on" means that it really hears you.

## 24 December 2026, early morning (`c87ac0a`, `69fbce2`)

**New**
- Off means off: a button on the Home page, by voice, and it stays off after a restart.
- All guides, for people and for an AI assistant on another computer.

**Fixed**
- It hears again after the laptop slept, starts again after a crash, notices a new or dead microphone, and says why a message was lost.

## 23 December 2026

- The first version, ten improvements, names in any language, the app with the wall of pins, and the security review.

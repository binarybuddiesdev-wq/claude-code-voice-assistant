# Using the assistant

## Talking

Say your wake name, wait for the two rising tones, then speak. The assistant sends your message about 1.2 seconds after a sentence
that clearly ended, and waits up to 3.9 seconds when you seem to be thinking. If it sends too early and you simply go on talking, it notices and waits longer from then on. After each spoken reply it listens again for
12 seconds, so you can answer without the wake phrase. Short answers such as "yes" are sent too, but a word or two is not always recognised as your voice; say it again then, or a whole sentence.

- **A key instead of the name, if you want one:** off until you switch it on (Listening page, **Also listen when I press a key**, or `friday key on`). The page then asks you to press the key you want and suggests Ctrl+Alt+T.
  Possible are F1 to F11, Insert, Pause, and letters together with Ctrl+Alt or Ctrl+Shift; keys that answer a question or that you type with are refused, and so is one that another program has. Press it, let go, and talk after the two tones. Press it again when you have finished, or just stop
  talking. While the assistant speaks, a press stops it and it listens. The name goes on working, and your voice is checked as always. While it is paused or off, the key belongs to your other programs.
- **Talk about anything, also while Claude works.** A joke, your day, a question about the world, the weather, "remember that my sister marries in February", "remind me at five", "speak slower": the assistant answers that itself, aloud. It does not
  enter the conversation of your project, and the work goes on. Claude Code shows "operation blocked by hook" and "Answered aloud" then; that is only a notice on the screen, and Claude does not read it. "Repeat that" says the answer again. Whatever is about your project goes to Claude Code as always, and so does a message with both in it, or one that is not clear. What you type always goes to Claude Code.
  Something went to the wrong place? Say "no, that was for the project" or "that was just talk": it is put right, and it learns from it. "Build that" after a talk brings the talk along.
  When somebody else or a television can be heard in your message, it still answers small talk, but uses nothing that it knows about you and keeps nothing.
- **Interrupt:** start talking while the assistant speaks, and go on for about two seconds, or press stop on the widget. This needs your voiceprint,
  and your voice must be about as loud as the speakers; with headphones it always works.
- **Say to the assistant itself:** "repeat that", "speak slower", "speak faster", "normal speed", "go to sleep", "turn off", "listen only to me",
  "listen to my friends", "listen to everyone", "group mode on", "group mode off". Anything else goes to Claude, which can also change these settings for you.
- **Spoken alerts:** when Claude needs a permission, when a spoken task fails, and when a typed task took over two minutes.
- **Small permission questions by voice:** teach it once with `friday answers`, then say "Yes, allow it" or "No, stop there". The yes counts only in *your*
  voice; a no counts from anybody, because it allows nothing. The assistant asks aloud only when it is going to speak the answer: for spoken requests, also a friend's, and with `friday replies always` for typed ones. And only to look at files, change a file inside the project, or run its tests, lint or build.
  Anything that deletes, pushes, installs, touches passwords and keys, or sets up what runs by itself stays on the keyboard, and
  so does every change to the assistant's own files and everything the assistant does not recognise. The question is on the screen too: look there when in doubt.
- **From any window:** when you call while another program is open, the assistant brings Claude Code to the front (`friday any-window off` stops this).
- **While Claude is working:** your spoken message does not wait in the queue. The assistant presses Claude Code's "send now" keys (Ctrl+X, Ctrl+S): a running
  command goes on in the background and Claude reads you at once; an answer it was just writing is interrupted. `friday send-now off` stops this.
- **News during long work:** a short line about once a minute, when Claude has something to say. If you hear nothing for a minute and a half, the assistant says that Claude
  is still working, then after 5, 10 and 15 more minutes, in different words each time. `friday updates off` stops both.
- **"How far are you?"** (or "what are you doing?", "ఎంతవరకు వచ్చింది?") while Claude works: you hear at once for how long, what it is doing, and what it said last. Claude is not asked, so the work goes on.
- **"Good morning"** (between four and two): what was finished on the last day you worked, today's reminders, and what is still open.
- **Your own commands:** "ship it" = "run the tests, then show me the changes". Add and remove them on the Listening page, under **More**. Say or type only these words. They allow nothing: Claude Code asks as always.
  Two to five words, and none that could be an answer, such as "go ahead". No `friday` command can add one, because Claude can run those, too; `friday commands` lists them.
- **Another project:** "tell the shop project to run the tests" or "shop project లో tests run చేయి". The message goes to the Claude Code window in which the folder `shop` is open, also behind other windows. Say the whole name of the folder with "project" behind it, at the beginning. It is sent only when exactly one window has it open,
  no question is open there and its input box is empty; otherwise you hear that it did not work, and nothing was sent. The assistant knows a window after you have sent a message in it once.
- A single low tone means nothing was sent; `friday status` says why.

## The app

- **Widget (off unless you switch it on: `friday widget on`):** a small window in the corner that shows what the assistant is doing. Drag it anywhere. Its microphone button switches the
  microphone off and on; while the assistant speaks there is a stop button. Click its picture to open the large window.
- **Its six places:** *Now* says what is going on, with the answer in large words while it is spoken, and lists your Claudes: which one needs you, which has finished, which works. *Terminal* holds your terminals, see [below](#terminals-in-the-app), and *Browser* shows websites, see [there](#the-browser-in-the-app). *Today* has finished work (click a line to open its project), and reminders. *People & memory* has the voices it knows and, beside them, what it remembers. *Settings* has Listening (with its names), Speaking, Safety (what a yes may do, and privacy) and App. **Help** is behind the **?** at the top right, with a check of everything, the keys and the history.
- **Was that you?** When it almost heard its name, or did not send a message because it was not certain of the voice, a yellow number stands beside *Today* for ten minutes. **Me** teaches it how you sounded; **Not me** only takes the line away and teaches nothing.
- **Go anywhere:** Ctrl+K, or the glass at the top right. Type a few letters of a project, a page or a setting, then Enter.
- **More to read:** the **?** beside a setting explains it. What you rarely need stands under **More** at the end of a page.
- **Its colour says what it does:** blue waits for your name, orange listens, violet means that Claude works, green speaks, gold needs a yes or no from you, grey is paused, nearly black is off. The same words stand beside the name at the top.
- **Little battery:** the glass moves only while there is something to see, and stands still when the assistant is off or paused. "Always calm" (App page, under More) lets it stand still while it waits, too. **It fits itself to your computer:** the app sees how quickly pictures appear, and draws the ring as finely as that allows, on a weak laptop lighter, on a strong one in full. While another program keeps the computer busy it becomes lighter, too, and full again afterwards. There is nothing to set. Only when even the lightest ring is too slow, it rests for some minutes.
- **Window:** on and off, every setting, the history, and your names, voices and friends. Press the Windows key and type the name you gave it, click the
  widget, say "open settings" after the wake word, or run `friday settings`. Closing it does not stop the assistant.
- **It goes by the name you give it.** The title, the icon (the glass ring with its first letter), the task bar, the Start menu entry and the messages follow the first
  wake name, in any script ("Hey Jarvis" becomes Jarvis). Press the Windows key and type the *new* name. Only the command stays `friday`. If you had pinned
  the app to the task bar, unpin the old one and pin it again. An added name (`friday also`) changes nothing here.
- A change in the window works at once, and a change by voice or command shows up in the window.

## Terminals in the app

The Terminal page. **New terminal** asks for the folder: one of your projects, one that you type, or **Choose another folder**. When none is open, your last projects are there to click. Type `claude` there, as in every terminal; it knows your sign-in.

- **Talk to it:** say the name. While the app is in front, your words go into the terminal that you see, also with two side by side: into the one with the bright edge. While you look at another program without Claude, they go into the one you talked to last. The line below the terminal says which.
  Without Claude Code in it nothing is written there, because your words would be commands.
- **Projects and tabs:** the sidebar has one line for each project, the terminals of it are the tabs at the top. **+** or Alt+T opens another one in the same project. The small arrow beside it, or a right click on **+**, asks which one: Windows PowerShell, the Command Prompt, Git Bash, and the two of Visual Studio with its tools, as far as they are on this computer (Ctrl+Shift+1 to 5). A tab is called by what runs in it until you give it a name (double click); pull it to another place; the wheel moves through many. A middle click or its × ends it. **×** beside a project ends all of its terminals, and asks first when there are several.
- **Agents**, below the projects: every Claude in these terminals, under *Needs you*, *Done*, *Working* and *Idle*, with what it works on or what came out, and since when. Press "Most urgent first" for an order by project; the pin keeps one at the top; a heading folds its part. Pull the line above *Agents* up or down to give one of the two lists more room; it stays like that, and a double click puts it back. The three small bars show where your spoken words go. When you name another project in a message, its line lights up.
- **Answer from there:** point at one that needs you. The whole question is shown, and for a small one **Yes** and **No**, by the same rules as for a spoken yes. Anything risky has only **Open**. The Now page has the same buttons.
- **Fold the sidebar** (the button at its top), and the letters of the projects with their signs stay. Full screen keeps the sidebar, too.
- **Close the window** and everything goes on. While Claude works in a terminal you have to press its × twice. Signing out of Windows or shutting it down ends all of them. They stay in the list and open again by themselves in the folder where you were last, and if Claude Code ran in it, `claude --continue` is written there and waits for your Enter.
- **Claude asks something?** Press **Yes** or **No** below the terminal, type the number, or say it (`friday answers`). **Stop** presses Escape for you.
- **What changed** (the button "2 files changed", or Alt+C): each line that is different from the last commit, in projects with Git. Click a line, and its place stands in Claude's input box; write the rest.
- **Background** (the picture above the list): the ring, plain, three pictures, or your own, for the terminal in use or for all. With plain or a picture the ring moves to the bottom of the sidebar. A picture is made smaller and saved again in your data folder, without the place where a photo was taken. Darkness keeps the text readable.
- **Terminal settings** (beside it, or Ctrl+,): *Look* has text size, font, space between lines (usually as in Windows) and cursor; *Behaviour* what a new terminal starts and where, copy what you select, ask before ending one that works, and let the ring rest while you type.
- **Paste** (Ctrl+V, or a right click): several lines are written and nothing runs before you press Enter. The Command Prompt and programs that cannot do that would run each line, so you have to paste them twice.
- **Pull a file** onto a terminal, and its name with the folder is written there.
- **Addresses** open in the browser beside the terminal with a click. When a program shows other words for an address, you see first where it leads.
- **Keys** (all of them stand on the Help page, too): Alt+N new, Alt+T a new tab in this project, Ctrl+Shift+1 to 5 a new tab with another shell, Alt+1 to 9 the projects in the list, Ctrl+K go anywhere, Alt+S two side by side, Alt+C what changed, Alt+B the browser beside it, Ctrl+F search, F2 another name, F11 full screen, Ctrl+Plus and Ctrl+Minus the text size, Shift+Enter a new line. Ctrl+C copies when something is selected, otherwise it stops the program, as always. Hold Alt to see the numbers.
- Up to 30 at a time. Pictures and terminals are not in a backup.

## The browser in the app

Look something up, or see what your project shows, without leaving the app. It is Edge's engine, so websites look and work as you know them.

- **Two places, one browser.** The **Browser** page has all of the window. The globe above a terminal, or Alt+B, puts the same pages beside it; the project list folds away meanwhile. The four corners make it large again, the × closes only that side. In a small window it always opens large.
- **Type an address or words** in the box at the top (Ctrl+L). Words are looked up with Google; Settings, App has Bing and DuckDuckGo.
- **A new page** (**+** or Ctrl+T) shows what runs in your terminals, such as `localhost:5173`, and your last pages. Ctrl+W closes a page, Ctrl+Tab goes to the next one, F5 loads it again.
- **The three dots:** find words on the page (Ctrl+F), open the page in your own browser (for websites where you are signed in there), downloads, stay signed in, and clear what websites saved. Without "Keep me signed in" everything is forgotten when you close the app.
- **A website gets no microphone and no camera here.** For a video call use your own browser.

**Let Claude use it:** press **Allow it** on a new page, or switch it on under the three dots or on the Safety page. Then say, for example, "open the page and try the sign-in". Claude Code that runs already has to be started anew once. It works only in the terminals of the app.

- **You see what it does:** its page stands beside the terminal with a violet edge, and an arrow shows where it clicks. **Stop** ends it at once. Claude Code itself may ask you, too, the first time it uses one of these tools.
- **Your own pages** (`localhost`) open at once. For each other website you are asked: **Allow** is for this project until the app is closed, **Always** for every project, **No** also when you do not answer within five minutes. The Safety page lists the websites that it may always open; **Ask again** takes one out.
- **Passwords, codes and payments** are for you. Claude stops there and asks you to fill them in. It has a tab and cookies of its own, so it does not have your sign-ins.

## Turning it off

All three close the microphone at once, and the assistant stays off, also after a restart, until you turn it on in the app or with `friday on`:

- the app: **Turn off** on the Now page;
- your voice: call it, then say only "turn off" (or "ఆఫ్ అయిపో"). The call has to be in your voice. For these two words after it the assistant is less strict, because so little speech is hard to
  recognise and turning off does no harm. That needs the speech-to-text model on this computer (`friday group on` or `friday private on` loads it; you can switch that off again at once);
- the command `friday off`.

It cannot hear you while it is off, so it cannot be turned on by voice. For a short break use Pause: it lasts until you press Resume, also when you sign in to Windows again meanwhile.

## Stop, remind, look back

- **"Cancel that"** (or "క్యాన్సిల్ చెయ్యి", "పని ఆపు"): call it, then say only this. It presses Escape for you, so Claude stops. What Claude had already changed stays changed.
  Only your own voice can do it (with `friday listen everyone` any voice), only in the window you are talking to, and not while a permission question is open.
- **"Remind me in 20 minutes to check the tests"**: Claude notes it and the assistant says it aloud once, at that time. If the assistant is off or paused then, it says it when it is on again.
  "Every day at nine", "on weekdays" or "every week" works, too. Days on which the assistant was off are not made up for: it says it once and goes on.
- **"Snooze"** (or "remind me again", "మళ్ళీ గుర్తు చెయ్యి"): the last reminder once more in ten minutes. For another time, say it: "remind me again in half an hour".
  Add, see and delete reminders on the app's Today page or with `friday remind`. A reminder that sounds like a permission or an order is spoken as always, but Claude does not get its words; the Today page shows them.
- **"What did we finish today?"**: Claude looks at what the spoken answers of all your Claude Code windows reported, kept for a week. Work you only typed is not in it, unless the assistant spoke the answer.
  "What did we do yesterday?" brings these lines together with what it remembers of that day.
  The Today page of the app shows the same; click a line, and its project opens.
- **Wrong wake-ups**: the history on the Help page says how often the assistant woke up today, how often for nothing, and how often it kept quiet for another voice.
- **Quiet hours** (Speaking page, or `friday quiet 22:00-07:00`): then the assistant speaks only to answer you, and for your reminders. No news during long work, and nothing about work you typed.

## When it did not hear you

- **"Was that you?"**: the app's Today page lists the sounds of the last ten minutes that were almost the name. Press **Me** beside the one that was you, and the assistant learns it.
  It refuses a sound that is too different from your recordings, or that ordinary talk comes close to. For a television or somebody else press **Not me**, or do nothing.
- **Your message was not sent**, because it was not certain of your voice? After your own call the words wait in Claude Code's input box: look at them, and press Enter to send them, or call again and they make room. The Today page shows it for ten minutes. Press **Me**, and it learns how you sounded; then say it again. Only for your own messages: it learns that voice as yours, except one that is closer to a friend you taught. Pressed by mistake: `friday me` starts afresh. Is it too different, teach it your voice again on the People page.
- **Report a problem**, on the Help page, or `friday report`: a text with versions, switches and how often something went wrong in the last seven days. No voice, words, names or projects are in it. You read it, add what happened, copy it, and send it yourself.
- **"Is everything all right?"**, on the same page, or `friday check`: looks at the microphone, the name, your voice, Claude Code and the voice service, and says what to do.
  It opens the microphone for two seconds, also while the assistant is off, and sends nothing.

## Newer versions

- The app's App page, **Check for updates**, or `friday update --look`: says whether there is a newer finished version, and what is new in it.
- **Update now**, or `friday update`: gets it, checks that it is the original, and puts it in. The assistant goes on listening until all of it is here. Then it is off for about ten seconds, and the window closes and opens again. After it was started with the command, open the window yourself.
- It is on again only when it was on before; when it was paused, it is off afterwards. Turning it off or pausing it in these ten seconds counts, too. Names, voices, settings and memory are not touched. When something goes wrong, the version from before comes back.
- **Check once a day** (the same page, or `friday update-check on`) looks by itself when the app is open. A point beside "Settings" and "App" then says that there is something new. It is never put in without you.
- Changes that you made to the program's own files are replaced. A file that the new version does not have is kept in `before-update` in `%USERPROFILE%\.friday-voice`.
- A copy that you made with Git is updated with Git, see [INSTALL.md](INSTALL.md#update).

## It gets used to you

With "Keep learning my voice, and remember what we talk about" on (Memory page; it is on unless you switch it off), every message that was certainly yours teaches the assistant something. Switched off, it learns nothing new.
It still uses the tones, words, style and memory it has, but no longer adapts to your pauses, compares you with your usual way of talking, or ignores calls in another voice:

- **Your tones:** up to eight ways you sound, such as tired, happy or in a hurry. Each must resemble your first recording, and be closer to you than to any friend it knows, which keeps other people out.
- **Your calls:** after eight real calls it knows how your voice sounds when you say the name (a single weak one does not matter), and ignores a similar sound in another voice. If it ever ignores
  you, just call again within ten seconds: the second call always counts.
- **Your pauses:** if you often go on talking after a message was sent, it waits longer, up to twice as long, and slowly gets quicker again when that stops.
- **Your words:** when speech-to-text writes a word wrong, correct Claude once ("not X, I said Y") and it is remembered. `friday heard` lists these words,
  `friday heard "X" "Y"` adds one, `friday heard "X"` forgets it. They are on the Memory page, too. Words that decide something, such as yes, no, never or stop, are not taken.
- **What belongs where:** with each message it learns better which of your words mean work and which are just talk, so more and more goes straight to its place.
- **Your style:** Claude notes your slang, favourite words and how you like answers, for example short or detailed. You can say it, too: "remember that I like short answers".
  See and delete the notes on the Memory page, or with `friday style` and `friday style --forget "the note"` (or `everything`).
- **What you talk about:** it remembers your talks in every project, typed or spoken, and what you told it about yourself, your plans and decisions. So you can go on in another project where you stopped, ask "what did we
  talk about yesterday?" or "which database did we choose?", and it may ask how your interview went. `friday memory` lists what it knows about you, `friday memory "login page"`, `yesterday`, `week` or `2026-12-20` finds talks,
  `friday memory --forget "login page"` deletes every fact and talk with these words, also from the list of what was finished (or `everything`), `friday memory --remember "likes trains"` adds a fact. Or just say "forget that". The facts are on the Memory page, where you can search them.
  You need not use the same words as before: when you spoke, Claude also noted others for the same thing. When something changes, the new fact takes the place of the old one.
  What a friend or a group says is not remembered, and they do not hear what you told it.
- **Lines with 📝** at the end of an answer are what Claude noted at that moment, and `📝 about` words by which it can find this talk again. They are not spoken.
- **Your mood:** Claude judges it from your words together with a few signs: you speak faster, louder, softer, higher or lower than usual, or had to say something again.
  When something keeps failing it is calm and starts with the fix; when you joke it jokes back; when you had a bad day it listens. Its voice follows: happy, joking, calm, surprised or sorry. It is a guess, so it never tells you how you feel.
- **Your language:** it always speaks the one that you chose (`friday language`, or the Speaking page), also when you say something in English. It changes only when you ask for it: "talk to me in English from now on", or "say that in Hindi" for one answer. What Claude writes on the screen is always in English; only the spoken line is in your language.
- **The moment:** shorter when you called from another program; from ten in the evening until six in the morning the assistant also speaks more softly.

All of this happens by itself; there is nothing to switch on.

## Commands

In any new terminal, or ask Claude to do it for you.

| Command | What it does |
|---|---|
| `friday on` / `off` / `pause` / `resume` / `status` | Start, stop, take a break, look |
| `friday --version` | Which version this is; also on the app's App page |
| `friday startup on` / `off` | Start when you sign in to Windows, unless you turned it off |
| `friday name "Jarvis"` | Another wake word, in any language. You say it three times, once; every name stays saved, so going back is instant |
| `friday names` | Every name you taught, and which ones work now (`friday name "Jarvis" --again` records one afresh) |
| `friday also "Nova"` / `friday not "Nova"` | Add one more wake word, or remove it |
| `friday settings` | The window of the app |
| `friday answers` | Learn your yes and no for small permission questions |
| `friday sarvam-key` | Save a [Sarvam](https://www.sarvam.ai) key for the Telugu voices kavitha, pooja and tarun |
| `friday me` | Learn your voice (20 seconds, alone, in a quiet place) |
| `friday friend "Ravi"` / `friday forget "Ravi"` | Add or remove the voice of a friend. "Me" or "the owner" is no name for a friend, and neither is one without any letter or one that allows something |
| `friday listen me` / `friends` / `everyone` | Whose voice counts |
| `friday group on` / `off` | Several people talk to it together, and Claude is told who said what (downloads 290 MB once, for the words of each) |
| `friday language telugu` | Also english, hindi, tamil, kannada |
| `friday voice ava` / `friday speed slower` | Another voice, another speed. The English voices `luna` and `leo` laugh and sigh, and speak on this computer (downloads 123 MB once) |
| `friday browser-claude on` / `off` | Whether Claude Code may use the browser of the app. It asks you before each website that is not on this computer |
| `friday browser-search google` | With whom the browser of the app looks for words: `google`, `bing` or `duckduckgo` |
| `friday browser-keep on` / `off` | Whether websites in the browser of the app know you again after it was closed |
| `friday private on` / `off` | Your voice never leaves this computer (downloads 290 MB once) |
| `friday local-voice on` / `off` | Speak only with a voice on this computer (luna or leo in English once you have chosen one of them, otherwise a plainer one); nothing the assistant says goes online. Only Telugu and English: in Hindi, Tamil and Kannada the assistant then stays silent, with two low tones |
| `friday movement calm` / `text-size large` / `corner left` | How the window and the widget look. The three looks of before (`friday material`) are gone: the colour now shows what the assistant does |
| `friday protect` | Let no other account on this computer change the assistant's program files, administrators excepted (done by the installer) |
| `friday terminal size 16` | A setting of the terminals in the app. Also `font Consolas`, `gap 1.5`, `cursor bar`, `blink off`, `shell cmd` (or `powershell`, `bash`, `vs-cmd`, `vs-powershell`), `split 200` (the height of the list above the agents, 0 = by itself), `where same` (a new one opens in the folder you are in), `copy on`, `warn off`, `rest off` |
| `friday sensitivity easy` / `normal` / `strict` | Wake up more readily, or avoid false wake-ups |
| `friday silence 5` / `friday smart-end off` | The longest silence before sending; always wait that long |
| `friday follow-up 20` | How many seconds it listens for you after an answer (5 to 30) |
| `friday key on` / `off` / `"Ctrl+Alt+T"` | A key that makes it listen, beside the name |
| `friday commands` | Lists your own short commands. Add them on the Listening page |
| `friday report` | What helps to find a fault, without anything private |
| `friday replies voice` / `always` / `never` | When to speak |
| `friday heard` | Words that speech-to-text gets wrong for you |
| `friday style` | What is known about how you talk and like your answers |
| `friday memory` / `friday memory "login page"` / `yesterday` / `2026-12-20` | What it remembers about you; earlier talks. `--remember`, `--forget` |
| `friday remind 20 "check the tests"` | Say it aloud in 20 minutes; also `18:30` or `"2027-01-05 09:00"`. Alone it lists them, `--forget "the text"` removes the next one with these words, `--forget everything` all. `--every day`, `weekday` or `week` repeats it, `--snooze 10` says the last one again |
| `friday quiet 22:00-07:00` / `on` / `off` | Hours in which the assistant speaks only to answer you, and for reminders |
| `friday update` / `friday update --look` | Get the newest version / only say whether there is one |
| `friday check` | Look for problems, with what to do about each |
| `friday finished today` / `yesterday` / `week` | What the spoken answers reported; `friday finished --forget` deletes it |
| `friday backup D:\` / `friday restore "D:\friday-....backup"` | Your names, voices, notes and settings in one file locked with a password; and back, on this or another computer. The Safety page has a button for the backup |
| `friday alerts`, `updates`, `send-now`, `any-window`, `voice-answers`, `on-it`, `widget`, `on-top`, `conversation`, `learn`, `update-check` + `on` / `off` | Switch single features. `updates` is news during long work, `update-check` looks for a newer version once a day |
| `friday say "హాయ్"` / `friday repeat` / `friday test` | Hear the voice, the last reply, check the wake phrase |
| `friday export D:\` / `friday uninstall` | Make a zip for another computer / disconnect and restore |

## Several people

Say "group mode on" (or `friday group on`, or the switch on the People page) when two people or a whole table want to talk to the assistant together. Then:

- **You** call the assistant. After that everybody can talk, up to nine and a half minutes. It sends the message after the longest pause (3.5 seconds, `friday silence`).
- Claude is told who said what: you, friends by their name (`friday friend "Ravi"`), and everybody else as person 1, person 2 and so on. They keep their number for an hour.
- Afterwards it listens for the next message, as always. That one counts only when somebody talks in it whose voice counts (`friday listen`: only you, or friends, too), or when you call again.
- Before Claude deletes, publishes, pays or changes settings, it asks for your own yes once more. "Turn off" and the like work only when nobody else talked in that message.
  When it is not clear who spoke, nobody's words count as yours. A single short word from somebody else can still be missed.

It works best when one talks after the other. On recordings of Telugu speakers the right person was found for about 9 of 10 seconds with 2 to 5 people and 8 of 10 with 10 or 20; when two talk at once it gets
only one of them, and similar voices or a loud room make it worse. "Group mode off" ends it. While it is on, the assistant does not learn from what it hears.

Without group mode, too, Claude is told when somebody else clearly talked in the middle of your message.

## Whose voice

A message in an unknown voice is thrown away. When a friend speaks, Claude is told who it was and asks for your own word before
it deletes, publishes, pays or changes settings. That is a request to Claude, not a lock. Only you can let more people in by voice.

The assistant keeps learning from messages that are certainly yours, see [above](#it-gets-used-to-you). `friday me` learns your voice afresh.

Limits: a very similar voice can get through, and this is a convenience, not a security lock. Without private mode, words that
others say *while* you speak can end up in your message. Private mode cuts them out, unless you both talk at the same moment.

## Sarvam voices (optional, not free for ever)

The voices kavitha, pooja and tarun come from Sarvam and need an account there. New accounts get ₹100 of credit, about 50,000
letters; after that ₹2 per 1,000 letters (December 2026). Save the key on the window's Speaking page or run `friday sarvam-key` in your own terminal, so that the key stays out
of any chat. You can also save it in the window. It is encrypted for your Windows user. With one of these voices the 🔊 line goes to
Sarvam. When it does not answer or the credit is used up, the free voice speaks.

## Adding a language

Add one entry to `friday/rules/languages.py`; the tests check that it is complete.

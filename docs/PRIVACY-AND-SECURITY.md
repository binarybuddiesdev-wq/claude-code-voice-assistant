# Privacy and security

## Where things are

| What | Where | May it go to GitHub? |
|---|---|---|
| The program | this folder | Yes |
| Voiceprints, wake names, friends, your yes and no, misheard words, your way of talking, which words mean work, notes about your style, your own short commands, what you talked about, reminders, what was finished this week, settings, log | `%USERPROFILE%\.friday-voice` | **Never** |
| Which terminals are open in the app, with their folders, the names of their tabs, when Claude began and finished there and the key to each, and your own background pictures | `terminals` and `wallpapers` in the same folder | **Never** |
| What websites saved in the browser of the app, and your last pages there; both only until the app is closed, unless you stay signed in. While the app is open, the key to its browser for Claude | `browser`, `browsed.json` and `browser.door` in the same folder | **Never** |
| The Sarvam key, encrypted | in the same folder | **Never** |
| Backups of your Claude Code settings: the very first, and the last 20 | `%USERPROFILE%\.friday-voice\backup` | **Never** |

Voiceprints are number patterns, not recordings, but they are still personal. Git writes the name and mail address from your Git settings
into each version that you save, and everybody can read them in a public repository. GitHub has a hidden address for this (Settings → Emails); set it with `git config user.email`.

## What goes online

| | Normal (`friday private off`) | Private mode (`friday private on`) |
|---|---|---|
| Sound of your message | To Anthropic, through Claude Code's own voice input | Nowhere |
| Text of your message | To Anthropic (Claude) | To Anthropic (Claude) |
| A spoken message that is not clearly for your project | Once more to Anthropic, to a small Claude that sorts and answers it, with what fits from the memory. If it needs the internet, a question made from it goes to Anthropic's web search | The same |
| What the assistant says: one line of an answer, reminders, a name while you teach it | To Microsoft as text; to Sarvam with one of its voices | The same |
| Websites in the browser of the app, only those that you open, or Claude with your yes | The website, as in every browser; words that you look for go to Google, or to Bing or DuckDuckGo if you chose them. Microsoft is asked whether an address is known to be dangerous (SmartScreen), as in Edge | The same |
| Looking for a newer version, only when you press the button or switched on "Check once a day" | GitHub is asked for a file; it sees your internet address, as with every page you open | The same |
| Listening for the name, voice check | On this computer | On this computer |

`friday local-voice on` speaks with a voice on this computer, so that no spoken line goes online. There is none for Tamil and Kannada. With luna or leo as your voice, English lines stay here without it.

Private mode was tried in daily use and switched off again: plain Telugu was right, but English words were misspelled, and Claude Code's REC sign is not there.

## Details

- The wake phrase, voice check and end-of-sentence check run on this computer. Audio is never saved, only number patterns.
- After the wake phrase, Claude Code's own voice input sends your speech to Anthropic, as it does when you press Space. In
  private mode only the finished text goes there, Claude Code's own voice input is switched off, and the assistant sends nothing at
  all when its speech model is missing. Its text is plainer: English words in a Telugu sentence are written in
  Telugu letters, and Claude is told to read them by sound.
- Of a reply only the lines marked 🔊 are sent to Microsoft's online speech service. `friday replies never` stops that. The other things that the assistant says go there, too: its own fixed sentences, reminders,
  what you give to `friday say`, and a wake name or a friend's name in the moment in which you teach it. When you first press play beside a voice in the app, a fixed sentence goes there, and the example stays in
  the folder `examples` of your data. `friday local-voice on` stops all of it. Claude is asked to keep private things out of it. As a second net
  the assistant removes addresses, folders, keys and long numbers, and in a line about a password, PIN or OTP every number. A password that is an ordinary word cannot be recognised.
  `edge-tts` is an unofficial client for that service, so it can stop working. Then, or without internet, a plainer voice on
  this computer speaks (Telugu, English and Hindi).

- Paused and off both mean that the microphone is really closed, not only ignored. Both also end a recording that Claude Code had just begun for the assistant.
  Your pause stays until you end it: also when a program crashes and starts again, when you sign in to Windows, and when a recording of a name or a voice is over.
- When another window comes to the front while you speak, the assistant goes back, ends Claude Code's recording and asks you to say it again. It does not do that while you
  are typing there, or with `friday any-window off`: then Claude Code goes on recording until you press Escape in it, for up to ten minutes.
- Off lasts: signing in to Windows does not turn the assistant on again, only you do. While it is off, the hooks in Claude Code do nothing.
- What the assistant learns about your way of speaking stays here as numbers (`your-way.json`, `voiceprint-learned.npy`, `wake-learned.npz`); no sound is kept. About a voice that it does not know, the log gets a few numbers: how much it was like yours, how loud and how long. The log has the name you gave the assistant, but no names of friends since 25 December 2026. This goes to Claude with
  a spoken message: who spoke, when it was not only you, with the names of friends; the list of misheard words (`misheard.json`), the notes about how you talk (`style.json`),
  and a few words such as "faster than usual", "had to say it again", "called from another program" or "it is late".
  Your mood is never written down: Claude judges it anew from each message. `friday learn off` stops new notes and new misheard words, and the comparison with your usual way of talking.
- **Talk beside the project** (folder `small-talk`): your last 12 messages with the answers, up to 300 letters each, for up to three hours, without secrets, also with `friday learn off`, so that a "yes" finds what it belongs to; and each message while it is being answered, for some seconds, as you said it.
  It uses the Claude account that you are signed in with, so it counts towards your plan. The small Claude cannot open files or run anything. For a question to the internet it gets that question and not your memory, and no note is taken
  from such an answer, because a page could have written it. The answer itself is spoken and not kept, only your question is. What else you talked about goes into the memory like everything else.
  To empty the input box, the assistant reads the text of the Claude Code window that you spoke to. It is compared on this computer and not kept.
- **Your key:** Windows tells the assistant only when this one key was pressed. For that it does not see what else you type. (While you talk it asks whether *some* key was pressed, so that it does not write into your text; it does not keep which.)
- **Which projects are open** (folder `open-projects`): for each Claude Code window its folder, the number of its program and when that was started, until the window is closed, at most a week. A message for another project is kept in `handed` for some seconds.
- **Your own commands** (`own-commands.json`): plain text, and Claude gets one when you say it. It is in your locked backup.
- **"How far are you?"** reads the end of Claude Code's file of this conversation on this computer. Spoken are only the kind of work, such as "the tests are running", and the last line that was spoken anyway.
- **Terminals in the app:** what a terminal writes is kept in the memory of its own small program, the last four million bytes, and never on the disk or in the log. It is gone when the terminal ends. The app and the assistant reach it through a pipe of this computer; the key lies in your data folder, so another account on this computer cannot.
  Nothing of it goes online except what Claude Code itself sends. For "What changed" Git reads the project here, and nothing is sent. What a Claude is working on is read from the title of its terminal and not saved; the line about finished work is the one from "What was finished" below, and is gone when you delete it there. When you name another project in a message, the number of its Claude Code program is noted for some seconds (`named`), so that its line lights up. A list of your last 30 project folders is kept for "New terminal", with the names of the folders that Claude Code knows.
  For the menu of shells the app looks whether Git and Visual Studio are on this computer, and reads the small pictures of Windows Terminal and Git. It keeps nothing of that.
  A picture of your own is drawn anew before it is saved, so nothing of the photo's details, such as the place, is left. Neither is in a backup.
- **The browser of the app** (folder `browser`, and `browsed.json` with your last eight pages): what websites save, such as sign-ins, is taken away each time the app is closed. With "Keep me signed in" it stays, and so do the last pages; then every program of your Windows account can read it, as with any browser. **Clear what websites saved** takes all of it away at once. None of it is in a backup or in the log, and your own browser is not touched.
  Websites get no microphone, no camera, no place and no messages in Windows here. The browser does not save passwords.
  Claude has a tab of its own with cookies of its own, which are never written down. So it does not have your sign-ins, unless you sign in within its tab. What it reads or looks at there goes to Anthropic, like a file that it reads. What you fill in there yourself for a password, a code or a card is left out, and it gets no picture of a page on which that could be read. The websites that it may always open are in your settings, and on the Safety page.
  Such a field is known by its name, and the number of a card also by itself, wherever you write it. A password in a field that is not one, or a number split over several fields without a name, cannot be known: do not write such things in Claude's tab.
- **A report of a problem** holds versions, switches, how often each kind of thing happened and the names of errors. Nothing is copied out of the log or your data, and nothing sends it: you copy it.
- **What belongs where** (`sorting.json`): how often each word was in a message for work or for talk, and up to 60 messages that you put right yourself. `friday memory --forget` deletes it, too; `friday learn off` stops it. It is in your locked backup.
- **The memory** (folder `memory`): up to 600 letters of each message of yours, spoken or typed, in every Claude Code project while the assistant is on, up to 400 of the answer, a few words by which you may look for it, the project's folder name and the time, for up to
  three years; and up to 200 facts about you that Claude noted. It is plain text that every program of your Windows account can read, like the conversations that Claude Code itself keeps. It is never uploaded, but with each spoken
  message the few pieces that fit go to Claude, that is to Anthropic, also from other projects. Addresses, folders, keys and long numbers are taken out first, and so is the whole sentence in which a password, PIN, code or key is told;
  a secret said in another way cannot be recognised. Nothing is kept from friends, groups and unknown voices, nor from a program that starts Claude itself (`claude -p`), also when it does so at the moment in which you speak, and nothing from it is given to Claude when they speak.
  When a friend talks in a conversation in which you told something before, Claude still has it there: it is asked not to pass it on, and did not in a trial, but that is no wall.
  `friday memory --forget "<words>"` or `everything` deletes it, also from what was finished this week and from the last answer. Claude Code's own record of the conversation (`%USERPROFILE%\.claude\projects`) is not touched by that.
  `friday learn off` stops new entries. It is in your locked backup.
- What was finished (`days`): only the spoken line of each answer, with the time and the project's folder name, for seven days, without a sentence that tells a password. It goes to Claude when you ask about one of these days ("what did we do yesterday?"), and only when it was certainly you alone, or when Claude looks it up for you.
- Calls that just failed, and messages that were not sent because of their voice (for "Was that you?"), are kept in memory only, as numbers and not as sound: the last five of each, until the assistant is turned off. You can choose them for ten minutes. The files `near.json` and `refused.json` hold only their times.
  Pressing the button teaches it that voice as yours, so do it only for your own messages. With `friday learn off` no messages are kept for this.
- The installer and `friday check` ask Claude Code whether it is signed in (`claude auth status`). The assistant looks only at yes or no and the kind of account; your mail address in that answer is not shown, kept or sent, and no sign-in is changed.
- `friday check` opens the microphone for two seconds and looks only whether any sound arrives. It connects to the voice service to see whether it can be reached, and sends it nothing.
- The text of a reminder is spoken like an answer: it goes to the speech service, unless `friday local-voice` is on. Addresses, paths and long numbers are taken out.
- Claude Code's own voice input (the Space key) is a part of Claude Code. While the assistant is off it works the way you had set it, for example hold Space
  and speak. In private mode it stays closed, because it sends your voice to Anthropic.

## The dangers at a glance

What could go wrong, what stands against it, which test watches over it (in `tests`), and what remains. The details are below.

| Danger | What stands against it | Watched by | What remains |
|---|---|---|---|
| Somebody else gives Claude an order in your room | The voice check on every call and message | `test_friday.YourWay`, `test_short_words.ShortWords` | A very similar voice, or a good recording of yours |
| A friend's word counts as yours | Claude is told who said what. Not known, an error or a late result never counts as you. No tone that is closer to a friend than to you is learned or counts | `test_learning.NobodyElseIsLearned`, `test_group.WhatClaudeHears`, `test_group.OnlyItsOwnMessage`, `test_faults.NobodyBecomesYou`, `test_faults.TwoFriends`, `test_memory.Remembering` | Never tried with several real people. Without group mode, a word or two of somebody else inside your message can go unnoticed, and so can a voice hardly louder than the noise of the room. **Me** pressed for another person's message can teach their voice as yours |
| A spoken yes allows too much | A short list of small things; all else needs the keyboard, also when it is not known where a path leads. Outside the project only what is written to be read | `test_friday.Permissions`, `test_faults.SmallPermissions` | A project's own tests run that project's code. A secret in a file with an ordinary name in the project is not recognised |
| A click in the list answers a question that you have not read, or a risky one | Yes and No are there only for the small questions that a voice could answer, too (`permission.py` decides it, and the page cannot say it itself), only while one question alone is open (after two at the same time not before your next message), and only with the whole question beside them; when its end is hidden, Yes only brings it into view. Just before the key the screen is read once more, and a click in the first 0.7 seconds after a change does nothing | `test_tabs.WhichQuestionIsSmall`, `test_terminals.WhatThePageCanDo`, `test_terminal_page.TheTerminalPage` | A question that changes in the instant between looking and typing |
| A key lands in the wrong place | The assistant looks for the window, an open question and a real recording just before each key | `test_friday.Audit`, `test_faults.WordsInTheBox` | Several tabs in one window look the same to the assistant |
| Your words for one project reach another, or a question there gets an answer | Only a folder's whole name counts, only one open window with it, only your own voice; no question open; first one letter to see that the box is empty; a window counts only while the very program from before runs in it; Enter only when these words stand there, and the hook there refuses them when a letter is missing | `test_parts.AnotherProject`, `test_parts.HandingOver` | A question that opens in the last instant before Enter |
| A stranger's words are sent because they wait in the box | Only after your own call, and only your Enter sends them; without being seen on the screen they are thrown away as before | `test_talk_key.NotCertain`, `test_talk_key.KeptWords` | You press Enter without reading |
| Something that Claude reads adds a command of yours | Only the window can add or remove one, no `friday` command; one that allows something, holds a password or could be an answer is refused, also when the list is read | `test_parts.OwnCommands` | A program under your Windows account can write the file |
| The microphone stays open | Off and paused close it, and end Claude Code's recording, too. Nothing but you ends a pause: no crash, no sign-in, no recording that finishes | `test_friday.OffMeansOff`, `test_teaching.AName` | |
| Your words, name or keys get out | Of an answer only the spoken line goes to the voice service, cleaned; the log holds no words and no names of friends, also when a fault carries them in its text; private mode never falls back, also when its settings are damaged or gone | `test_friday.SpokenLine`, `test_friday.Safe`, `test_faults.SpokenLine`, `test_faults.TheHookItself`, `test_faults.DamagedFiles`, `test_memory.Secrets` | A password that is an ordinary word cannot be recognised |
| Your voice data is put on GitHub | It lies outside this folder; a check before each commit looks for your name, addresses and keys | `test_rules.NothingPrivate` | Other people's names have to be found by reading |
| A project, page or note plants an instruction | Notes, facts and misheard words are cleaned and given as words only; those about permission or with a command are refused, and notes whose words come from something that Claude read, a project's `CLAUDE.md` included, are left out; reminders and names of friends that allow something are not shown to Claude; a folder name that allows something is not passed on; projects cannot run code inside the assistant | `test_friday.Safe`, `test_faults.TheCommand`, `test_faults.WhoseWordsTheyAre`, `test_disguises.Disguises`, `test_memory.Remembering` | Claude itself reads what you let it read. A lie about you in other words than the page has can still be noted, and so can a misheard word that is no usual opposite |
| Somebody else learns what you told the assistant | The memory is given to Claude only when it was certainly you, and beside the project you are answered without it when somebody else is heard | `test_memory.Remembering`, `test_small_talk.SmallTalk` | Whoever uses your Windows account can read it. Typed messages count as yours |
| Your words run as a command in a terminal of the app | Before each key the assistant looks whether Claude Code is still in it, and before words whether its input box is there; a question that comes meanwhile stops the rest | `test_terminals.KeysOfYourVoice`, `test_terminals.WhereYourWordsGo`, `test_terminals.WhatThePageCanDo` | The instant between looking and typing. A program that calls itself `claude.exe` is taken for Claude Code |
| Something that you paste runs by itself | Signs that are keys are taken out, and several lines wait for your Enter or a second paste | `test_terminal_page.TheTerminalPage` | A single pasted line, and what you confirm without reading |
| A project's Git settings start a program when the app looks what changed | Git gets settings of our own, and stores on other computers are refused | `test_terminals.Differences` | Filters that you installed yourself in Git, other than Git LFS |
| Claude is led to a harmful website, or sends something there | Off until you allow it. Pages of this computer are free, each other website asks first, also when a page leads there by itself. An error, a late answer or none means no. What a page says is given to Claude as words of the website | `test_browser.TheBrowser`, `test_browser.Addresses` | A website that you allowed can say anything, and parts of a page can come from others. Claude Code's own tools for the internet have rules of their own |
| Claude uses a password, or spends your money, on a website | It never writes into fields for passwords, codes, cards or files; it does not press what says "Pay" or "Buy", with the mouse or a key; its tab does not have your sign-ins; you see each step, and **Stop** ends it | `test_browser.WhatClaudeReads`, `test_browser.TheBrowser` | The words for paying are known in English only. A field or a button that does not say what it is. What another website shows inside a page is loaded without asking, like its pictures; Claude cannot read it, press Enter in it or see it in a picture |
| A website gets at the app, your terminals or this computer | An engine of its own, which gets nothing of the app; only `http` and `https`, no files; no microphone and no camera; the way for Claude needs a key from your data folder | `test_browser.TheEngine`, `test_browser.TheWayToTheApp` | A hole in Edge's engine; Windows keeps it up to date. As in every browser, a website can ask for addresses of this computer |
| Words become a part of the app's window, or it says something untrue about privacy | Every value is escaped; the page has no way to the internet; after a refused change it shows the real settings again | `test_page.NothingBecomesAPartOfThePage`, `test_terminal_page.TheTerminalPage`, `test_page.TheWindowTellsTheTruth` | The first two of these tests need Node.js. The page can type into a terminal, so this matters more than before |
| A new part opens a new way in | Each place that starts a program, goes online, presses keys or opens the microphone is on a list; another one stops the commit | `test_rules.Doors` | The list says where to look, not that all is right there |
| A library was changed by somebody | Fingerprints for each one, and as few as possible | `test_friday.Safe` for the speech model; `pip` for the libraries | A bad version published by the maker |
| A false new version is put in | Only one with the signature of the makers and a higher number, each file by its fingerprint, and only when you say so. The secret key is not on GitHub | `test_updating.OnlyTheOriginal`, `test_updating.TheExchange` | Whoever has the makers' key and its password. Whoever controls the project's place on GitHub can hide a newer version |
| Somebody passes on a changed setup file, or it says who built it | It is built only from what is committed, Python's own package and libraries with their fingerprints; the tool refuses when a file in it names the computer it was built on. Its fingerprint is published with it | `test_updating.TheSetupFile` | It is not signed, so Windows cannot tell a false one: take it only from the page of this project, or from somebody you trust |
| Your names and voices are lost | Files are written in one step and one after the other, damaged ones are kept, one that is in use is not written over, locked backups | `test_faults.DamagedFiles`, `test_learning.NothingLearnedIsLost`, `test_learning.AtTheSameMoment`, `test_friday.Backup`, `test_saved_data.OldBackups` | A backup is made only when you ask for it |

## Security

- **The window** is a page from this folder without any way to the internet (the websites in the browser run in another engine): name lookup is switched off in its browser part, its
  content policy forbids connections, it cannot open another page, and it opens no network port. It can ask the assistant only for a fixed
  list of things, and every value is checked.
- **Your Sarvam key** is encrypted with Windows' data protection, is sent only to Sarvam, and is never shown again.
- **Libraries and the models** are installed only when they match the fingerprints published by their makers.
- **Newer versions** are signed with a key that only the makers have. The list of files, the number and the text about what is new are covered by it, so the place where they lie need not be trusted. Everything is loaded and checked before anything is changed, and no file outside of the program folder can be reached.
- **Projects you work in** cannot run their own code inside the assistant, even when Claude starts a `friday` command there. Windows' own programs are started by
  their full path, so a `powershell.exe` in a project is never used.
- **Permissions by voice** are asked for looking at a file, for a search or a git command that shows only names of files or short lists, for a change to a source or text file, and for the project's own tests. Lines out of a whole
  folder, what `git diff` and `git show` print, and a search outside the project need the keyboard. So does a change to hidden files and to settings such as `.yml`, `.toml` or `.json`; looking at one of these is
  asked aloud, unless its name or folder sounds like a secret. They also refuse other computers' addresses, disguised file names, links to secrets, files with secrets or the login of another program, environment variables and
  the registry, and files that set up what runs by itself. For a file outside the project, also through a link, the question says so.
  Outside the project only folders and files that are written to be read or looked at (text, source, pictures, documents, logs) are asked about aloud, and nothing in hidden folders or in those where programs keep their own (`AppData`, `ProgramData`): no list of secret names is ever complete.
  In Bash, a path with a `\`, one that begins with `/`, and one that goes back out of a folder with `..` need the keyboard, too: Bash can open another file there than the one that was checked.
  The assistant's own files can be changed only with your yes on the keyboard, so that a spoken yes cannot loosen these rules.
- **No key for a question:** when a permission question appears while you speak, the assistant presses nothing and says that the question comes first.
- **No key without a recording:** The assistant asks Windows whether Claude Code has the microphone open. If not, for example because you had begun to type, it sends nothing. It sees only which
  program records, not the sound.
- **Several people:** voices are told apart on this computer. In group mode Claude also gets the words of each person as text, written here. What people without a name sound like is only kept in
  memory, for an hour. **Tell the others that they are being recorded:** as always without private mode, Claude Code sends the sound to Anthropic. In group mode a message counts when you called,
  also if only others talk in it; Claude is told that their words are not yours. When it is not clear who spoke, Claude is told that, too, and nothing counts as your word. A very similar voice can be taken for yours, so Claude asks once more before anything that cannot be undone.
- **The `friday` command** is a real program. Signs such as `&` or `%` in the words that Claude gives to it are only words, and cannot start anything.
- **The list of misheard words** can be added to by Claude. It is short, cleaned, and given to Claude as words only, never as instructions. A pair with a yes, a no or a "not" in it, or with a word and its opposite, is refused. Look at it with `friday heard`.
- **Reminders** can be set by anybody who is heard. They are spoken as they are, but one whose words allow something or ask to send or delete is not shown to Claude, only that there is one.
- **The notes about how you talk** work the same way. Notes with addresses, commands, or words about permission, deleting or sending are refused. See and delete them on
  the Memory page or with `friday style`.
- **What it remembers about you** works the same way, and Claude is asked to note only what you said yourself. In trials it refused such lines in a file that it read; if it does not, the assistant compares each note with what
  you said and what Claude read in this conversation, and leaves it out when it came only from there (`left out a note` in the log). See and delete the facts on the Memory page or with `friday memory`.
- **A backup** is encrypted with AES-256-GCM, with a key made from your password by scrypt, so guessing is slow. It asks for the password only in your own terminal, never in the chat or the app, which only lets you choose the folder and opens that terminal.
  A damaged file is left out, and its name is shown. Restoring checks everything in the file before it writes anything, and accepts only the assistant's own kinds of files.
- **"Turn off" and "go to sleep" right after your own call** are obeyed even when the voice check is not certain who said them. They only end listening. Nothing else has this exception.
- **Your key** does what the name does and no more: the voice check, an open question and the right window count as always. Keys that answer a question or that you type with cannot be chosen.
- **What this cannot stop:** a harmful program that already runs under your Windows account can do what you can do, and a very good
  imitation or recording of your voice may pass the voice check. So only small things can be allowed by voice. The largest is running a
  project's own tests, lint or build, which runs that project's code: say yes only in projects you trust.
- **Several tabs in one window:** The assistant sees which window has Claude Code in it, not which tab or pane. Keep Claude Code's tab in front when you call. This matters
  most in private mode, where the assistant types your words and presses Enter.

# Privacy and security

## Where things are

| What | Where | May it go to GitHub? |
|---|---|---|
| The program | this folder | Yes |
| Voiceprints, wake names, friends, your yes and no, misheard words, your way of talking, notes about your style, reminders, what was finished this week, settings, log | `%USERPROFILE%\.friday-voice` | **Never** |
| The Sarvam key, encrypted | in the same folder | **Never** |
| Backups of your Claude Code settings | `%USERPROFILE%\.friday-voice\backup` | **Never** |

Voiceprints are number patterns, not recordings, but they are still personal. Git writes the name and mail address from your Git settings
into each version that you save, and everybody can read them in a public repository. GitHub has a hidden address for this (Settings → Emails); set it with `git config user.email`.

## What goes online

| | Normal (`friday private off`) | Private mode (`friday private on`) |
|---|---|---|
| Sound of your message | To Anthropic, through Claude Code's own voice input | Nowhere |
| Text of your message | To Anthropic (Claude) | To Anthropic (Claude) |
| What the assistant says: one line of an answer, reminders, a name while you teach it | To Microsoft as text; to Sarvam with one of its voices | The same |
| Listening for the name, voice check | On this computer | On this computer |

`friday local-voice on` speaks with a plainer voice on this computer, so that no spoken line goes online. There is none for Tamil and Kannada.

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
- When another window comes to the front while you speak, the assistant goes back, ends Claude Code's recording and asks you to say it again. It does not do that while you
  are typing there, or with `friday any-window off`: then Claude Code goes on recording until you press Escape in it, for up to ten minutes.
- Off lasts: signing in to Windows does not turn the assistant on again, only you do. While it is off, the hooks in Claude Code do nothing.
- What the assistant learns about your way of speaking stays here as numbers (`your-way.json`, `voiceprint-learned.npy`, `wake-learned.npz`); no sound is kept. This goes to Claude with
  a spoken message: who spoke, when it was not only you, with the names of friends; the list of misheard words (`misheard.json`), the notes about how you talk (`style.json`),
  and a few words such as "faster than usual", "had to say it again", "called from another program" or "it is late".
  Your mood is never written down: Claude judges it anew from each message. `friday learn off` stops new notes and new misheard words, and the comparison with your usual way of talking.
- What was finished (`days`): only the spoken line of each answer, with the time and the project's folder name, for seven days. It goes to Claude only when Claude looks it up for you.
- Calls that just failed (for "That was me") are kept for some minutes in memory only, as numbers and not as sound. The file `near.json` holds only their times.
- `friday check` opens the microphone for two seconds and looks only whether any sound arrives. It connects to the voice service to see whether it can be reached, and sends it nothing.
- The text of a reminder is spoken like an answer: it goes to the speech service, unless `friday local-voice` is on. Addresses, paths and long numbers are taken out.
- Claude Code's own voice input (the Space key) is a part of Claude Code. While the assistant is off it works the way you had set it, for example hold Space
  and speak. In private mode it stays closed, because it sends your voice to Anthropic.

## The dangers at a glance

What could go wrong, what stands against it, which test watches over it (in `tests`), and what remains. The details are below.

| Danger | What stands against it | Watched by | What remains |
|---|---|---|---|
| Somebody else gives Claude an order in your room | The voice check on every call and message | `test_friday.YourWay`, `test_short_words.ShortWords` | A very similar voice, or a good recording of yours |
| A friend's word counts as yours | Claude is told who said what. Not known, an error or a late result never counts as you | `test_group.WhatClaudeHears`, `test_group.OnlyItsOwnMessage` | Never tried with several real people. Without group mode, a word or two of somebody else inside your message can go unnoticed |
| A spoken yes allows too much | A short list of small things; all else needs the keyboard, also when it is not known where a path leads | `test_friday.Permissions`, `test_faults.SmallPermissions` | A project's own tests run that project's code. A secret in a file with an ordinary name is not recognised |
| A key lands in the wrong place | The assistant looks for the window, an open question and a real recording just before each key | `test_friday.Audit`, `test_faults.WordsInTheBox` | Several tabs in one window look the same to the assistant |
| The microphone stays open | Off and paused close it, and end Claude Code's recording, too | `test_friday.OffMeansOff` | |
| Your words, name or keys get out | Of an answer only the spoken line goes to the voice service, cleaned; the log holds no words; private mode never falls back | `test_friday.SpokenLine`, `test_friday.Safe`, `test_faults.SpokenLine` | A password that is an ordinary word cannot be recognised |
| Your voice data is put on GitHub | It lies outside this folder; a check before each commit looks for your name, addresses and keys | `test_rules.NothingPrivate` | Other people's names have to be found by reading |
| A project, page or note plants an instruction | Notes and misheard words are cleaned and given as words only; projects cannot run code inside the assistant | `test_friday.Safe`, `test_faults.TheCommand` | Claude itself reads what you let it read |
| A library was changed by somebody | Fingerprints for each one, and as few as possible | `test_friday.Safe` for the speech model; `pip` for the libraries | A bad version published by the maker |
| Your names and voices are lost | Files are written in one step, damaged ones are kept, locked backups | `test_faults.DamagedFiles`, `test_friday.Backup`, `test_saved_data.OldBackups` | A backup is made only when you ask for it |

## Security

- **The window** is a page from this folder without any way to the internet: name lookup is switched off in its browser part, its
  content policy forbids connections, it cannot open another page, and it opens no network port. It can ask the assistant only for a fixed
  list of things, and every value is checked.
- **Your Sarvam key** is encrypted with Windows' data protection, is sent only to Sarvam, and is never shown again.
- **Libraries and the speech model** are installed only when they match the fingerprints published by their makers.
- **Projects you work in** cannot run their own code inside the assistant, even when Claude starts a `friday` command there. Windows' own programs are started by
  their full path, so a `powershell.exe` in a project is never used.
- **Permissions by voice** are asked for looking at a file, for a search or a git command that shows only names of files or short lists, for a change to a source or text file, and for the project's own tests. Lines out of a whole
  folder, what `git diff` and `git show` print, and a search outside the project need the keyboard. So does a change to hidden files and to settings such as `.yml`, `.toml` or `.json`; looking at one of these is
  asked aloud, unless its name or folder sounds like a secret. They also refuse other computers' addresses, disguised file names, links to secrets, files with secrets, environment variables and
  the registry, and files that set up what runs by itself. For a file outside the project, also through a link, the question says so.
  The assistant's own files can be changed only with your yes on the keyboard, so that a spoken yes cannot loosen these rules.
- **No key for a question:** when a permission question appears while you speak, the assistant presses nothing and says that the question comes first.
- **No key without a recording:** The assistant asks Windows whether Claude Code has the microphone open. If not, for example because you had begun to type, it sends nothing. It sees only which
  program records, not the sound.
- **Several people:** voices are told apart on this computer. In group mode Claude also gets the words of each person as text, written here. What people without a name sound like is only kept in
  memory, for an hour. **Tell the others that they are being recorded:** as always without private mode, Claude Code sends the sound to Anthropic. In group mode a message counts when you called,
  also if only others talk in it; Claude is told that their words are not yours. When it is not clear who spoke, Claude is told that, too, and nothing counts as your word. A very similar voice can be taken for yours, so Claude asks once more before anything that cannot be undone.
- **The `friday` command** is a real program. Signs such as `&` or `%` in the words that Claude gives to it are only words, and cannot start anything.
- **The list of misheard words** can be added to by Claude. It is short, cleaned, and given to Claude as words only, never as instructions. Look at it with `friday heard`.
- **The notes about how you talk** work the same way. Notes with addresses, commands, or words about permission, deleting or sending are refused. See and delete them on
  the People page or with `friday style`.
- **A backup** is encrypted with AES-256-GCM, with a key made from your password by scrypt, so guessing is slow. It asks for the password only in your own terminal, never in the chat or the app, which only lets you choose the folder and opens that terminal.
  Restoring checks everything in the file before it writes anything, and accepts only the assistant's own kinds of files.
- **"Turn off" and "go to sleep" right after your own call** are obeyed even when the voice check is not certain who said them. They only end listening. Nothing else has this exception.
- **What this cannot stop:** a harmful program that already runs under your Windows account can do what you can do, and a very good
  imitation or recording of your voice may pass the voice check. So only small things can be allowed by voice. The largest is running a
  project's own tests, lint or build, which runs that project's code: say yes only in projects you trust.
- **Several tabs in one window:** The assistant sees which window has Claude Code in it, not which tab or pane. Keep Claude Code's tab in front when you call. This matters
  most in private mode, where the assistant types your words and presses Enter.

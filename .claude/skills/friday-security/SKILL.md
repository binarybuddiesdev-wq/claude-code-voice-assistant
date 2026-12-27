---
name: friday-security
description: Use before every commit or push that touches the voice assistant's code, its libraries, its page or its GitHub workflow, and when asked for a security review, a security check, loopholes, or whether something is safe. Looks for ways in which somebody else could give orders, get at private data or run something, proves each one in a copy, and reports; it changes nothing.
---

# Security review of the assistant

The general `security-review` of Claude Code looks for the usual faults of web programs. This assistant has other ones: it hears a room, presses keys in other programs, passes a "yes" to Claude, and hands words
to a Claude that can act. This review is for those. It changes nothing; fixing is `friday-change`. `friday-review` looks at everything else.

## 1. The way through

- **What:** before a commit `git diff HEAD` and the new files of `git status`; a branch: `git diff main...HEAD`; on request the whole program.
  Only guides, texts or colours changed, and no line in section 3 fits: say so, look at section 6, and stop there.
- **Read before you judge.** Every changed file whole, not only the lines of the diff, and everybody who calls what changed (`Grep`). The usual reason for a missed hole is a file that nobody opened. When a function gives back something foreign, the harm is done by its caller.

1. **Collect** (sections 2 to 4). Every suspicion goes on a list, also a weak one. Go on after the first one: they come together. For each changed file write down a suspicion, or "nothing foreign gets in here" and why.
2. **Take apart** (section 5): only now is a suspicion dropped, with the line that stops it.
3. **A fix is new code** and is looked at like it, with "After a fix" in section 4. Three holes once stood in the repairs of the holes that this review had just found.
4. **Somebody else looks** (section 6). Whoever wrote a check tries what they thought of when they wrote it.

What a comment or a guide says about safety ("cleaned before", "only the user") is a claim. Look for the line that does it, on every way there.

## 2. Who, and what they want

| Who | What they can really do | What they must never get |
|---|---|---|
| Another voice, a television, a friend | Speak, also during your message or just after your call | Their words counted as yours; a "yes" to a permission; your memory |
| A web page, a file, a program's output, another Claude | Choose any words that Claude reads, and so words in its answer: 🔊, 📝, `do:` | A lasting note, a changed setting, words kept as yours, an order for the next conversation |
| A project you open | Choose names of files and folders, links, its own `python` files, settings and programs | Its code inside the assistant; a spoken yes that does more than the question says |
| Whoever stands in the network | Answer in place of a server | An unchecked download; the Sarvam key |
| Somebody with your backup file or your GitHub | Read it at leisure | Voices, names, notes, keys |
| Another account on this computer | Read and write outside your user folder | The program files (`friday protect`) |

Whoever already runs programs under your Windows account can do all that you can. That is no finding, and neither is what stands under "What this cannot stop" in `docs/PRIVACY-AND-SECURITY.md`, "Known limits" in
`docs/HISTORY.md` and "Known, and not one" in `SECURITY.md`.

## 3. The doors

Follow each value that somebody from section 2 can choose, from where it comes in to where it does something. A finding is a way through that no check closes.

**Where foreign words come in**

| Door | File | What must hold |
|---|---|---|
| A prompt, an answer, a question from Claude Code | `prompts.py`, `whose.py` | Who spoke comes from the assistant's own marks, never from the text. A mark that is missing, damaged or late means "not known" |
| The conversation file | `notes.py` | Only what is certainly typed or said by the user counts as theirs. Everything that is not understood counts as read: Claude Code adds new kinds of entries without telling, so never a list of the kinds that are foreign |
| 📝 lines | `notes.py`, `memory.py`, `style.py`, `heard.py` | Cleaned, short, no commands, addresses, secrets or permissions, checked in the form in which they are kept |
| The small Claude's answer | `small_talk.py` | Only `COMMANDS`, `WISHES` and reminders. Nothing personal beside another voice, no notes after `LOOK` |
| What the page asks | `desk.py`, `terminals.py`, `app.py` (`Asked`) | A fixed list of methods; type, choice, limit and length of every value. **The page can type into a terminal**, so anything foreign that becomes a part of it is High |
| What a terminal of the app shows | `keeper.py`, `terminal.js`, `shells.py` | Any program chooses it: title, folder, links, modes such as pasting, words that look like a question. It is drawn or compared, never believed: a folder only on a drive of this computer, an address only `http` and only after you saw it, a mode only where the program can really have set it |
| A website in the browser of the app | `web.py`, `browsing.py`, `web_hand.py`, `browser.js` | It chooses its title, address, words and where it leads. For Claude each way elsewhere (redirect, script, form, new window) comes through `starting`, which refuses first and allows afterwards. Its words reach Claude below `NOT_YOURS`, the app's page only through `esc()` |
| What Claude asks of the browser | `web_door.py`, `web_hand.py` | Only with the key, only from a terminal of the app, only while `browser_claude` is on, looked at again before each step. Not this computer means asking; no answer, an error and Stop mean no |
| A project's files and Git folder | `changes.py`, `shells.py` | None of its settings, filters or hooks; no store on another computer, also not by way of a second one; names and lines as text |
| Names of projects, friends, wake names | `words.py`, `private.py`, `speaker.py`, `teaching.py` | Cleaned before Claude reads them; a project's name allows nothing (`project_name`); no friend becomes "me", and no two become one; Claude reads a friend's name through `whose.person` |
| Reminders | `reminders.py`, `small_talk.py`, `cli.py` | Anybody in the room can set one. A Claude reads its words only through `reminders.for_claude`; saved and spoken as they are |
| A backup, a download | `backup.py`, `fetch.py` | Everything checked before anything is written; no path from inside the file is used |
| A newer version | `updating.py`, `swap.py` | Only with a signature that fits the public key in the program folder (`KEY`), checked before anything in it is used; only a higher number; each file by its fingerprint; no name that leads out of the folder or into what is yours; nothing changed before all is here; it turns on only what was on |
| Text on the screen | `box.py` | Only compared, never kept or logged |

**Where something happens.** `DOORS` in `tests/test_rules.py` is the full list, and a file that is not on it stops the commit. Add one only after this review, there and here.

| What | Files | What must hold |
|---|---|---|
| Starts a program | `box.py`, `changes.py`, `claude_settings.py`, `console.py`, `identity.py`, `programs.py`, `run.py`, `small_claude.py`, `swap.py` | A list, never a shell. Everybody else starts something only through `programs.py`: its own parts through `run.py` with `-I` and the program's folder as `cwd`, Windows' own by `system_program`. So look at who calls it, and with what (`Grep` for `programs.`). Foreign words only after `--`, in the environment or through stdin |
| Loads code by a name | `extras.py`, `run.py`, `shim.py`, `console.py`, `updating.py` | The name comes from a fixed list or the program itself; `conpty.dll` and `OpenConsole.exe` only with their fingerprint |
| Goes online | `fetch.py`, `sarvam.py`, `voice.py` | `https`, a fixed address, nothing that is said with `local_voice` on; a look for a newer version only when it was asked for or `update_check` is on, with nothing about the user in it; a model only with its fingerprint; words only through `spoken.for_voice` or fixed sentences |
| Shows websites | `app.py`, `web.py` | The app's page keeps `SHUT` in the environment and so no internet; only `_with_internet` lifts it, for the engine of the websites. That one gets no message to the app, no object of it, no permission, no file |
| Asks for a key | `talk_key.py` | One key that you chose, by `RegisterHotKey`, so nothing else that you type is seen; never one that answers a question. It says nothing about who speaks |
| Types into a terminal of the app | `aim.py`, `terminals.py` | Voice only through `aim.py`: Claude Code is there now, its box is seen, no question came between two parts. The number names one terminal, never "whatever is in front" |
| Presses keys | `window.py`, `box.py` | Asked just before: right window, no open question, a real recording. Text only in private mode, one sign and Ctrl+U for your own waiting words, and into the window of a project that you named: only into an empty box, sent only when all of it was read there |
| Opens the microphone | `microphone.py` | Not while off or paused, and closed again on every way out |
| Reads arrays | `backup.py`, `speaker.py`, `voice.py`, `wake.py` | `allow_pickle` stays off, else a file is a program |
| Is given to others | `tools/installer.py`, `tools/setup/assistant.iss` | Only what is committed, and what has a fingerprint; nothing that names who built it; for one user, without an administrator; it ends no program and deletes nothing that it did not bring |
| Changes Windows' settings | `shim.py`, `startup.py` | Only its own entries, and a trial only in its own place |

**The three that decide:** `permission.py` with `disk.py` (what a yes may do), `voices.py`, `together.py` and `whose.py` (whose voice, whose word), `private.py` (what may be spoken or kept). Any change there is the full review, however small.

## 4. Try to break it

**First the pairs.** Most holes here were of one kind: a check that reads a text differently from whoever uses it afterwards. Fill this in for each check that is new, changed or on the way, and show it:

| Check | In which form it looks at the text | In which form it is kept, shown, or read by Claude | Something that both see differently |
|---|---|---|---|

- **Letters:** capitals, bytes or text (`bytes.lower()` knows only English), wide, Russian and Greek ones, accents, signs that cannot be seen. **Words:** always-allow, always_allow, AlwaysAllow. **JSON:** `\n` as two signs.
- **Order:** cleaned, cut or joined after the check instead of before it? Is a forbidden word only there afterwards (`don`t` becomes `dont`)?
- **A quick look before a slow check** must let through everything that the slow one could refuse. Try the slow one alone and both together with the same things: a difference is a finding.
- **More around it:** the bad words with harmless ones before and behind, also beyond the length that is kept. A share ("most of its words") sinks with every word that is added.
- **Edges:** just below, exactly at and just above each limit of length, number, size and time; something that lies across two windows of letters; the last entry that is still looked at, and the one before it.
- **Two tricks at once:** capitals and hyphens, wide letters and underscores. A form that undoes one trick may break the other, so look at all forms (`private.readings`), not only at the last one. And each check with the words that only it refuses: with sentences that another rule stops anyway, a hole in it stays unseen. Also with a sign right behind the word ("no,").
- **Lists:** of what is forbidden: what else means the same? Of letters or endings: can the whole kind be asked for instead (its Unicode name, every ending that is not known)? Of known kinds: what happens to a new one?
- **Saved before the rule:** old answers, words and names were never looked at by a newer check. Check again when reading, and leave what is saved as it is.
- **Left out before the check:** when noise, short pieces or anything else is filtered away first, whose words go with it? In a group nothing may be left out without "not known".
- **Tools of this project** (`tools`, `.githooks`) are part of it: what do they let through, and whose result do they take for theirs?
- **Twins:** who else keeps, shows or passes on the same kind of thing, and has the check not?

`tests/test_disguises.py` tries every check of foreign words (`GUARDS`) with every trick (`DISGUISES`). A new check goes in there, a new trick, too, and foreign words are looked at only through `words.bare`, `private.says` and `private.permits`.

**After a fix:** (1) Say the cause in one sentence without the example: not "a folder with spaces" but "a name is checked in another form than Claude reads". (2) Look for the same cause in the whole program. (3) Attack the fix itself
with at least five other ways to the same end; only the old example failing now proves nothing. (4) What does the fix open that was closed: a flag such as `IGNORECASE`, a form that is no longer looked at, and what harmless thing does it refuse? (5) A test for the cause, seen to fail on the version before.

**Then the tries.** In a copy, with `FRIDAY_HOME` set to an empty folder **before** the program is loaded. Made-up data only, no real key press, nothing sent. Take what fits the change:

- **Signs:** a new line inside a value; U+2028, U+0085 and other ends of a line (`splitlines` knows more of them than `split('\n')`); letters that look alike (`ａllow`, Cyrillic `а`); signs that cannot be seen (U+200B, U+202E); half a
  character (`\ud800`), also inside the text of an error, which then stands in the log; Telugu and Hindi vowel signs, which `\w` drops.
- **Paths:** `..`, a link that leads out, `\\server\x`, `PACKAG~1.JSO`, `x.json::$DATA`, `x.json.`, `C:x`, a device name (`con`), an empty one, 400 letters, no folder at all.
  Files of programs that nobody had thought of (`rclone.conf`, `.dev.vars`): fifty names of files with a login, taken from the programs of today, not from the list in `permission.py`.
- **Commands:** a second one after `;`, `|`, `&` or a new line, `$x`, quotes, an option that writes (`-o`, `--output`) or shows contents, a second file behind a harmless first one.
  Each shell reads a path in its own way: Bash drops `\` (`.e\nv`), has `/c/x`, and goes with `..` to the other side of a link. Do not reason about it, let the real shell be the judge: thousands of random paths in a made-up folder with links,
  and for each one that is allowed compare the file that was checked with the one that Bash opens (58 of 4,937 differed, and the first repair was still wrong in 2).
- **Whose word:** a friend named `me!` or `The user`; "yes" by somebody else in the middle; a result that comes after the next message; the file with the voices missing, empty, damaged.
- **At the same moment:** a script with `claude -p` (`CLAUDE_CODE_ENTRYPOINT=sdk-cli`), a second window or a message of a program, just when a spoken message is on its way: who takes its mark?
- **Your off against its own:** when a part turns the assistant off and on again by itself, can the user's off in between be told from its own? A mark that it writes back afterwards wipes the user's away, and a command that cannot run at that moment must still count (both stood in the first version of the update).
  The same for a pause: whoever sets a mark for a while writes down that it is theirs, and takes away only their own. What clears old marks at the start must know whether the user started it, or a crash, the hook or Windows did.
- **Tidied for the check:** `strip`, `splitlines`, a cut at 1000 letters or a repaired letter gives the check another value than the one that is used. Check the value itself, and refuse what would need tidying. For a path out of a foreign file: let through only the few plain forms (`changes._one_path`), never list the bad ones.
- **What the screen says** (a title, a folder, a mode) any text can say, too: a file that is shown is enough. Where something follows from it, it needs a secret word.
- **Not seen is not "no":** a program whose starter has ended, a check that could not ask, a good result from a moment ago that still lets something through.
- **Time:** off, pause or a permission question in each gap: before the key, between two keys, while it starts, while it stops. Two programs that write the same file.
- **What stands for something else:** the number of a program that Windows has given to another one since; an environment variable as proof of who calls; what the screen shows instead of what arrived; a look at the window from some seconds ago.
- **The page:** `<b id=x>`, `" on="`, `${1}` in every value it shows; a value of the wrong type or length to every method; what it says when a change was refused.
- **Terminals:** pasted text with ESC, U+009B, `\x1b[201~`, several lines, into each shell and into a program inside it; a file that prints `\x1b[?2004h` first; a folder, a link and a title that a program sends; a Git folder with filters, hooks, `alternates` that name one another, a project inside it whose `.git` leads away, also behind a junction or a link half way along the path, and `..` after one; a file name with `$`, `&` and quotes for a program inside the shell; a question that opens between two letters.
- **A script that somebody else wrote** and that starts in the project's folder (`VsDevCmd.bat`): it calls programs by their name alone, and the Command Prompt looks in the folder it is in first. Plant a `reg.bat` and look whether it ran.
- **Failing:** each `except`, `suppress`, `or` and usual value on the way. For who, allowed, private and off it must end in "no".
  Also a full disk (`write_atomic` raises) and a file that is gone in the middle of a change: "gone" must not look like "nothing chosen".
- **What Claude Code really writes:** count the kinds of entries in a conversation file of today, only the kinds and never the words. A planted line in each of them, near the end and far back.
- **What is passed on:** a mark in the environment goes to every program that is started from there, and from there to the next. One for the window (`FRIDAY_STEPS`) would have reached the background program and Claude Code's own windows. Take it out where it is read.
- **After moving code:** compare each function with the one before (`ast.unparse`), read all that differ, and look at every `except Exception` above a changed kind of error. A stand-in in a test that still stands at the old place replaces nothing.
- **What is read from the screen:** can a file or a command draw the same frame, line or heading by which its beginning is found? Then what stands above is cut off and not seen.
- **The browser:** a page on this computer that leads away by a redirect, a script, `meta refresh`, a form, a new window; a handler that raises an error: is the usual answer behind it yes or no? The same button by mouse, Enter and Space, and inside a page within the page (`iframe`). A secret field known only by its label beside it, only by its attribute; what stands in it, told a second time below it, or seen in a picture. A field whose name says nothing, and an area that can be written in without being a field (`contenteditable`). Every tool that shows or presses something is asked the same questions (`read`, `look`, `type`, `press`), also where the outer page is your own and the inner one is not. What is changed on a page before a picture: can its style (`transition`) or its scripts (`setProperty` replaced) delay or undo it? Look whether it really happened, and work in a world of your own (`_beside`). Between a look and the picture the page has a turn: let it stand still, do not look more often. Run the same attack without the repair, too: only when it wins there does the trial show anything. A link that a program writes into a terminal: does it ever become a search? "Cleared": also with only Claude's page open, with none, and what was saved before the switch went off? Look in a real window, a stand-in shows none of it.
- **A click from somewhere else:** who says that it is harmless, the page or the program? Is all of the question seen, is it still the same one at the moment of the key, and what when two are open, and one of them has just been answered? What proves that none is open any more: also a message from the queue, a new start?
- **Copies of what can be deleted:** is a line that you can forget kept a second time, in a list for the page or in a cache? Then "forget" misses it.
- **What is learned:** a friend who sounds like you, while only you may talk; somebody who becomes a friend after they were learned; the file in use, damaged, or written twice in the same moment.
- **Leaks:** put a word such as `SECRETWORD` into every input, and as the name of a friend, then look for it in `friday.log`, printed text, what goes to a voice service, and every file of `FRIDAY_HOME` where it does not belong.

A rule in `permission.py`, `private.py` or `browsing.py` is tried from both sides: ten things that must be refused, ten harmless ones that must pass. After rewriting one without wanting to change it, send some ten thousand questions through the old and
the new program: not one answer may differ.

## 5. What counts as a finding

1. **A way:** who, with what, through which lines, to what. No way, no finding.
2. **Proof:** it happened in the copy. Without that it is a suspicion, and is called that.
3. **Against yourself:** look for the check that stops it somewhere else on the way, and read "known" at the end of section 2. Most suspicions end here; say how many.

| Weight | Means |
|---|---|
| **High** | Somebody else gives an order, allows something, runs code, or gets voices, keys or memory. Not pushed before it is fixed |
| **Medium** | The same, but only with luck or a second fault; or the assistant says something about privacy that is not true |
| **Low** | A second net is missing, and the first one holds |

Not findings: load and slowness, a missing comment, a library without a known hole, things that only its own user can do to themself, "should be checked" without a value that goes wrong.

| What you may tell yourself | Why it does not count |
|---|---|
| "It is only a small change" | The three holes stood in 20 lines |
| "All tests are good" | They try what somebody had thought of |
| "I tried the attack again and it fails" | That one. See "After a fix" |
| "Nobody would write it like that" | Somebody who wants to get through does |
| "It takes luck", "the first net holds" | Then it has a lower weight, but it goes into the report |

## 6. Always, also for a small change

- **Somebody else looks.** The plugin `security-guidance` of Anthropic reviews each commit by itself with a fresh Claude, in about two minutes, and reads `.claude/claude-security-guidance.md`, which tells it about this project; keep that file true and under 8,000 letters.
  So **commit, wait for its result, and only then push**: a push in the same command comes too early. Findings arrive as a message; "Commit review: no security issues found" stands in `~/.claude/security/log.txt`. Take each finding seriously and prove it as in section 5.
  Then `venv\Scripts\python tools\reviewed.py` (after findings with `--answered "what was fixed, or why it is none"`): only that opens the lock in `.githooks/pre-push`. Commit with `-q`, so that the plugin writes down which commit it looked at.
  It misses things, too, so it does not replace this review. Not installed, or no result after five minutes: say so, and offer `/security-review`, or before a release `/claude-security` (a plugin of its own); both use the user's plan. After the whole of this skill, `--by-hand "what was looked at"` opens the lock, too.
- `venv\Scripts\python tools\check.py`: it holds ruff's security rules (`S`), `DOORS`, the search for private data and the tests that the table "The dangers at a glance" names.
- A new `# noqa: S...`, a new line in `DOORS`, a changed or removed test, a lower number in `LEAST`: is its reason true?
- The diff itself: no name, address, folder, key, or anything out of `%USERPROFILE%\.friday-voice`.
- `requirements.txt`: every line with its fingerprint; a new or newer library through `friday-upgrade`.
- `.github/workflows`: actions fixed by their full number, `contents: read`, no secrets, nothing from a pull request's text inside a command.

## 7. The report

Say what was looked at and with which of the tries, and show the table of pairs. Then the findings, the heaviest first:

> **High, `file.py:120`, proved.** Who does what, and what they get. The lines on the way. The steps in the copy, and what came out. The smallest fix, and the test that would have found it.

Then the suspicions, how many were dropped and by which line, what the other reviewer found that you had not, and what only a real voice, window or key press can show. "Nothing found" is a good result, together with what was tried; never fill it up.

Do not write a way in that still works into a commit, an issue or the change list before its fix is out: `SECURITY.md` says where it goes.

**Afterwards**, when it has been fixed with `friday-change`: a test that fails without the fix; its line in "The dangers at a glance" if the danger or what remains has changed; a new kind of try goes into section 4, also each one that somebody else found and this review did not;
and what a program can find becomes a rule in `tests/test_rules.py`.

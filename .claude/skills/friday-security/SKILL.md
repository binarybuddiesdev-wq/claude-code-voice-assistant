---
name: friday-security
description: Use before every commit or push that touches the voice assistant's code, its libraries, its page or its GitHub workflow, and when asked for a security review, a security check, loopholes, or whether something is safe. Looks for ways in which somebody else could give orders, get at private data or run something, proves each one in a copy, and reports; it changes nothing.
---

# Security review of the assistant

The general `security-review` of Claude Code looks for the usual faults of web programs. This assistant has other ones: it hears a room, presses keys in other programs, passes a "yes" to Claude, and hands words
to a Claude that can act. This review is for those. It changes nothing; fixing is `friday-change`. `friday-review` looks at everything else.

## 1. What is looked at

- Before a commit: `git diff HEAD` and the new files of `git status`. A branch: `git diff main...HEAD`. On request the whole program.
- Read each changed function whole, and everybody who calls it (`Grep`). A diff does not show the check that is missing.
- Only guides, texts or colours changed, and no line in section 3 fits: say so, look at section 6, and stop there.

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
| A prompt, an answer, a question from Claude Code | `hook.py` | Who spoke comes from the assistant's own marks, never from the text. A mark that is missing, damaged or late means "not known" |
| The conversation file | `notes.py` | Only what is certainly typed or said by the user counts as theirs. Everything that is not understood counts as read: Claude Code adds new kinds of entries without telling, so never a list of the kinds that are foreign |
| 📝 lines | `notes.py`, `memory.py`, `style.py`, `heard.py` | Cleaned, short, no commands, addresses, secrets or permissions, checked in the form in which they are kept |
| The small Claude's answer | `small_talk.py` | Only `COMMANDS`, `WISHES` and reminders. Nothing personal beside another voice, no notes after `LOOK` |
| What the page asks | `app.py` (`Asked`) | A fixed list of methods; type, choice, limit and length of every value |
| Names of projects, friends, wake names | `words.py`, `private.py`, `speaker.py`, `teaching.py` | Cleaned before Claude reads them; a project's name allows nothing (`project_name`); no friend becomes "me", and no two become one |
| A backup, a download | `backup.py`, `fetch.py` | Everything checked before anything is written; no path from inside the file is used |
| Text on the screen | `box.py` | Only compared, never kept or logged |

**Where something happens.** `DOORS` in `tests/test_rules.py` is the full list, and a file that is not on it stops the commit. Add one only after this review, there and here.

| What | Files | What must hold |
|---|---|---|
| Starts a program | `app.py`, `box.py`, `claude_settings.py`, `cli.py`, `hook.py`, `identity.py`, `listener.py`, `small_talk.py`, `speaking.py`, `upkeep.py` | A list, never a shell. Its own parts through `state.python` (`run.py`, `-I`, `cwd` is the program's folder), Windows' own by `system_program`. Foreign words only after `--`, in the environment or through stdin |
| Loads code by a name | `extras.py`, `run.py`, `shim.py` | The name comes from a fixed list or the program itself |
| Goes online | `voice.py`, `sarvam.py`, `fetch.py`, `checkup.py` | `https`, a fixed address, nothing with `local_voice` on; a model only with its fingerprint; words only through `telling.for_voice` or fixed sentences |
| Presses keys | `window.py`, `box.py` | Asked just before: right window, no open question, a real recording. Text only in private mode |
| Opens the microphone | `listener.py` | Not while off or paused, and closed again on every way out |
| Reads arrays | `backup.py`, `speaker.py`, `voice.py`, `wake.py` | `allow_pickle` stays off, else a file is a program |
| Changes Windows' settings | `shim.py`, `startup.py` | Only its own entries, and a trial only in its own place |

**The three that decide:** `permission.py` (what a yes may do), `speaker.py` with `group.py` (whose voice), `private.py` (what may be spoken or kept). Any change there is the full review, however small.

## 4. Try to break it

In a copy, with `FRIDAY_HOME` set to an empty folder **before** the program is loaded. Made-up data only, no real key press, nothing sent. Take what fits the change:

- **Signs:** a new line inside a value; U+2028, U+0085 and other ends of a line (`splitlines` knows more of them than `split('\n')`); letters that look alike (`ａllow`, Cyrillic `а`); signs that cannot be seen (U+200B, U+202E); half a
  character (`\ud800`), also inside the text of an error, which then stands in the log; Telugu and Hindi vowel signs, which `\w` drops.
- **Paths:** `..`, a link that leads out, `\\server\x`, `PACKAG~1.JSO`, `x.json::$DATA`, `x.json.`, `C:x`, a device name (`con`), an empty one, 400 letters, no folder at all.
- **Commands:** a second one after `;`, `|`, `&` or a new line, `$x`, quotes, an option that writes (`-o`, `--output`) or shows contents, a second file behind a harmless first one.
- **Whose word:** a friend named `me!` or `The user`; "yes" by somebody else in the middle; a result that comes after the next message; the file with the voices missing, empty, damaged.
- **At the same moment:** a script with `claude -p` (`CLAUDE_CODE_ENTRYPOINT=sdk-cli`), a second window or a message of a program, just when a spoken message is on its way: who takes its mark?
- **Time:** off, pause or a permission question in each gap: before the key, between two keys, while it starts, while it stops. Two programs that write the same file.
- **The page:** `<b id=x>`, `" on="`, `${1}` in every value it shows; a value of the wrong type or length to every method; what it says when a change was refused.
- **Failing:** each `except`, `suppress`, `or` and usual value on the way. For who, allowed, private and off it must end in "no".
  Also a full disk (`write_atomic` raises) and a file that is gone in the middle of a change: "gone" must not look like "nothing chosen".
- **What Claude Code really writes:** count the kinds of entries in a conversation file of today, only the kinds and never the words. A planted line in each of them, near the end and far back.
- **Leaks:** put a word such as `SECRETWORD` into every input, and as the name of a friend, then look for it in `friday.log`, printed text, what goes to a voice service, and every file of `FRIDAY_HOME` where it does not belong.

A rule in `permission.py` or `private.py` is tried from both sides: ten things that must be refused, ten harmless ones that must pass. After rewriting one without wanting to change it, send some ten thousand questions through the old and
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

## 6. Always, also for a small change

- `venv\Scripts\python tools\check.py`: it holds ruff's security rules (`S`), `DOORS`, the search for private data and the tests that the table "The dangers at a glance" names.
- A new `# noqa: S...`, a new line in `DOORS`, a changed or removed test, a lower number in `LEAST`: is its reason true?
- The diff itself: no name, address, folder, key, or anything out of `%USERPROFILE%\.friday-voice`.
- `requirements.txt`: every line with its fingerprint; a new or newer library through `friday-upgrade`.
- `.github/workflows`: actions fixed by their full number, `contents: read`, no secrets, nothing from a pull request's text inside a command.

## 7. The report

Say what was looked at and with which of the tries. Then the findings, the heaviest first:

> **High, `file.py:120`, proved.** Who does what, and what they get. The lines on the way. The steps in the copy, and what came out. The smallest fix, and the test that would have found it.

Then the suspicions, how many were dropped and why, and what only a real voice, window or key press can show. "Nothing found" is a good result, together with what was tried; never fill it up.

Do not write a way in that still works into a commit, an issue or the change list before its fix is out: `SECURITY.md` says where it goes.

**Afterwards**, when it has been fixed with `friday-change`: a test that fails without the fix; its line in "The dangers at a glance" if the danger or what remains has changed; a new kind of try goes into section 4;
and what a program can find becomes a rule in `tests/test_rules.py`.

---
name: friday-review
description: Use when asked to review, audit or double-check the voice assistant's code, a branch, a pull request or a change before it is pushed, or to look for bugs, security holes or things to improve. Reads and reports only; it changes nothing.
---

# Reviewing the program

Change nothing while reviewing. The user decides what gets fixed; then use `friday-change`.

1. **What is looked at?** Say it first. A branch: `git diff main...HEAD`. On `main`: `git diff HEAD` and new files. Or the whole program.
2. **`venv\Scripts\python tools\check.py`.** What it finds needs no judgement. Do not repeat its work by eye.
   For safety alone, and before each commit, there is `friday-security`: who could misuse it, and the places where that would do harm.
3. **Fill in the list below**, every line, also for a change of one line, and show it.
4. **How deep?** The number of files says little; something new says a lot.
   - *Small:* a text, a colour, the same safe edit in many places. The list and the checks are enough. Say so.
   - *Everything else*, and always when it touches keys, voices, permission, private mode, on and off, or saved files: read the change and all that uses it, with the questions below.
5. **Prove each finding** in a copy (`FRIDAY_HOME` set to an empty folder, before the assistant's code is loaded). What you could not reproduce is a suspicion: call it that.
6. **What was there before** the change goes into a part of its own, so that it is clear what the change itself did. Look at "Known limits" and "Tried and dropped" in `docs/HISTORY.md`
   first: what stands there is known.
7. **Report**, the worst first: file and line, what happens to the user and when, how sure, the smallest fix. Then what you did not look at, and what only a real microphone
   or window can show. Nothing found is a good answer; do not fill it up with matters of taste.

## The list

Answer each with ✅ looked at and good, ❌ with file and line, or ➖ does not apply, and why. Leave none out.

| Check |
|---|
| Every new or changed `except`, `suppress` and usual value: what does it mean for the user when it happens? For safety it means no ("When something goes wrong" in `friday-change`) |
| A result that comes late, twice or never: which message does it land on? |
| Is there a test that failed without this change? Also one for the bad way, not only for the good one? |
| A check: does it look at the text in the form in which it is used afterwards? (the table of pairs in `friday-security`) |
| Limits: measured on both sides, with the numbers beside them? |
| Saved files and settings: does what people have still open? |
| New words for Claude, the log or an online service: nothing private, nothing taken as an instruction? |
| Is a rule made weaker anywhere: `LEAST`, `ruff.toml`, `test_rules.py`, `permission.py`, a test that was changed or removed? |
| Names and comments: would somebody new understand them? Does a comment say why, not what? |
| Do the guides, the skills and the app still say the truth? |

## Questions that found real faults here

| Part | Ask |
|---|---|
| Keys and windows | Can a key land in another window, or in a permission question that opened meanwhile? |
| Terminals in the app | Can words of the voice reach the shell instead of Claude Code? Does closing or updating the app end one, or a trial leave one behind? Does pasted text run by itself? |
| Browser of the app | Can Claude get to a website, a password field or a payment without the user's yes, by another way than the one that is checked? Does a website cover a question or a menu of the app? Is anything left when it is closed? |
| Off and pause | Can anything turn it on, or go on recording, after the user stopped it? Also in the half second while it starts or stops? |
| Whose voice | Does an error, a missing file or an empty list ever mean "everybody may"? It must mean "nobody", except where the user set it so. A late or damaged result, too, and also without group mode |
| Two conversations | Can an instruction for the project get lost: answered as talk, dropped by a fault, answered by nobody? Can talk stop the work? Does anything personal come up while somebody else is heard? |
| Plug board | Does a file lean on a part that can be taken out? |
| Several people | Can words of somebody else count as the user's: a short "yes" in between, a model that fails, a result that comes late and lands on the next message? |
| Permission by voice | Does a new kind of question get through `permission.py` without being on its list? Links, other computers' addresses, disguised names? Does a command show more than the spoken question says, as `git diff` did? |
| Switches | Does "off" stop all that the guide and the app list under it, also what Claude is asked to do? |
| Guides | Before a larger release: is each sentence about safety, privacy and "only" or "never" still true in every mode? Look at the code, not at the other guides |
| Words from outside | Transcripts, notes, project names, the page: cleaned, short, escaped, never taken as instructions? Does something that a program, another Claude or a summary wrote count as said by the user? A list of forbidden words fails both ways: try harmless sentences, too, and other scripts, letters that look alike, the same thing in another order, and with a letter that cannot be seen or a new line inside: check the text in the form in which it is kept. Is a file with one entry for each line split at `\n` only? `splitlines` also splits at U+2028, which a page can hold |
| Privacy | Do the log, an error text or an online service get words, names or keys that they did not get before? Does `docs/PRIVACY-AND-SECURITY.md` still say the truth? Is a secret taken out where it is saved, not only by some of the callers? `repr` of an error about letters (`UnicodeDecodeError`) holds the whole text |
| Files | Two programs write at the same moment, or the computer stops halfway: is `state.write_atomic` or `one_at_a_time` used? |
| Silence | Can it fail without a tone, a word or a log line? The user cannot see what went wrong |
| Waiting | Does it make the hook, or the time between the last word and sending, slower? Measure it |

A fault of a kind that a program could find gets a test in `tests/test_rules.py` or a rule in `ruff.toml`, too. Suggest it with the finding.

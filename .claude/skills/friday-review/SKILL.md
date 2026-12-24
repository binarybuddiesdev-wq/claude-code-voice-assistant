---
name: friday-review
description: Use when asked to review, audit or double-check Friday's code, a branch, a pull request or a change before it is pushed, or to look for bugs, security holes or things to improve. Reads and reports only; it changes nothing.
---

# Reviewing Friday

Change nothing while reviewing. The user decides what gets fixed; then use `friday-change`.

1. **What is looked at?** Say it first. A branch: `git diff main...HEAD`. On `main`: `git diff HEAD` and new files. Or the whole program.
2. **`venv\Scripts\python tools\check.py`.** What it finds needs no judgement. Do not repeat its work by eye.
3. **Read the change and all that uses it**, with the questions below.
4. **Prove each finding** in a copy (`FRIDAY_HOME` set to an empty folder, before Friday's code is loaded). What you could not reproduce is a suspicion: call it that.
5. **Report**, the worst first: file and line, what happens to the user and when, how sure, the smallest fix. Then what you did not look at, and what only a real microphone
   or window can show. Nothing found is a good answer; do not fill it up with matters of taste.

## Questions that found real faults here

| Part | Ask |
|---|---|
| Keys and windows | Can a key land in another window, or in a permission question that opened meanwhile? |
| Off and pause | Can anything turn it on, or go on recording, after the user stopped it? Also in the half second while it starts or stops? |
| Whose voice | Does an error, a missing file or an empty list ever mean "everybody may"? It must mean "nobody", except where the user set it so |
| Several people | Can words of somebody else count as the user's: a short "yes" in between, a model that fails, a result that comes late and lands on the next message? |
| Permission by voice | Does a new kind of question get through `permission.py` without being on its list? Links, other computers' addresses, disguised names? |
| Words from outside | Transcripts, notes, project names, the page: cleaned, short, escaped, never taken as instructions? |
| Privacy | Do the log, an error text or an online service get words, names or keys that they did not get before? Does `docs/PRIVACY-AND-SECURITY.md` still say the truth? |
| Files | Two programs write at the same moment, or the computer stops halfway: is `state.write_atomic` or `one_at_a_time` used? |
| Silence | Can it fail without a tone, a word or a log line? The user cannot see what went wrong |
| Waiting | Does it make the hook, or the time between the last word and sending, slower? Measure it |

A fault of a kind that a program could find gets a test in `tests/test_rules.py` or a rule in `ruff.toml`, too. Suggest it with the finding.

# What a security reviewer has to know about this project

A Windows voice assistant for Claude Code, written in Python. There is no server, no web user and no database. The full review is the skill `friday-security`.
Four layers in `friday/`: `ui` (looks), `logic` (steps), `rules` (decisions, touches nothing), `outside` (computer and internet).

## Who attacks

- **A page, file, tool result, other Claude or project folder.** It chooses any words that Claude reads, and so words in Claude's answer: lines with 📝 (notes), 🔊 (spoken) and `do:`. It also chooses names of files and folders.
- **Another voice in the room**: a friend, a television.
- **Not an attacker:** a program that already runs under the user's own Windows account, and the user.

## What must never happen

- Words of somebody else count as the user's, or allow something: `prompts.py`, `whose.py`, `group.py`, `together.py`, `voices.py`, `notes.py`.
- Something that was only read becomes a lasting note, or a sentence that allows something comes back to Claude on another day: `notes.py`, `memory.py`, `style.py`, `heard.py`, `diary.py`, `reminders.py`, `private.py`.
- Words are sent without the user's Enter when the voice was not certain, or land in the wrong window or in a permission question: `sending.py`, `box.py`, `projects.py`. The mark in `handed` makes a message count as the user's own, only for these very words in that conversation.
- Anything but the user adds a lasting command: `own_commands.py`. A word, name or path gets into the report: `report.py`.
- A spoken yes does more than the spoken question said: `permission.py`, `disk.py`. The shell (Bash or PowerShell) must open the same file that was checked.
- Something foreign becomes a part of the app's page: that page can type into a terminal, so it could run commands (`terminal.js`, `sidebar.js`, `jump.js`, `sheets.js`, `browser.js`, `window.js`, `pages.js`: `esc()` or `textContent` only). Words from the voice reach a shell in place of Claude Code (`aim.py`). Pasted text runs without Enter (`paste` in `terminal.js`).
- A click in the list of agents answers a question that `permission.py` did not call small, that is not alone, or that was not shown whole: `terminals.py` (`answer`, `from_afar`), `state.py` (`new_question`, `call_small`), `sidebar.js` (`offer`).
- Claude reaches a website that the user did not allow, writes a password or pays (`web_hand.py`, `browsing.py`, `starting` in `web.py`); the app's own page gets to the internet (`_with_internet` in `web.py`, `BROWSER` in `app.py`); somebody without the key uses `web_door.py`.
- A project's Git settings, filters, hooks or stores start a program or reach another computer: `changes.py`.
- An error, a missing or damaged file, or a late result ends in "yes", "it was the user", "not private" or "on".
- A newer version is put in that does not have the signature of the makers, that is older, or that reaches outside the program folder: `updating.py`, `swap.py`. The secret key of `tools/release.py` gets into the project, the log or the output.
- Names, spoken words or keys get into the log or to an online service.

## Look hardest at this

1. **A check that reads a text differently from whoever uses it later.** For each check name both sides: in which form does it look at the text, and in which form is it kept, shown or read by Claude? Small and capital letters, bytes or text,
   look-alike and invisible letters, hyphens and JoinedWords, `\n` in JSON, cut before or after the check. Foreign words are looked at only through `words.bare`, `private.says` and `private.permits`.
2. **A quick look before a slow check** (`_may_hold` before `was_only_read` in `notes.py`). What the quick look leaves out, the slow check never sees. It may leave out only what is sure to pass.
3. **Limits:** length, number, size, seconds. What happens to what lies just beyond, or across the edge of a window of letters?
4. **Lists of what is forbidden or known.** What is not on them must be refused or count as foreign.
5. **The twin.** When one place gets a check, who else keeps, shows or passes on the same kind of text?
6. **Saved text.** It may be older than the rule. Is it checked again when it is read, before Claude gets it?

## Known, and not a finding

A page far back in a very long conversation that is reworded loosely can still pass the check for notes; a good recording can pass the voice check; `docs/HISTORY.md` ("Known limits") and `SECURITY.md` have the others.

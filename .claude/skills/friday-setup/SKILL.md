---
name: friday-setup
description: Use when installing the voice assistant on a new or another computer, moving its voice data there, repairing or updating an installation, or removing it. Says what Claude can do and what only the user can.
---

# Setting the assistant up

Follow `docs/INSTALL.md` in order; "Setting it up on a new computer" in `CLAUDE.md` says what you may run. Check each step before the next one.

**With `voice-assistant-setup.exe`** Python and the libraries are inside: the user double-clicks it, and steps 1 to 4 fall away. Never run it for them: its questions wait for a voice.

**You**
1. Look, without changing anything: `claude --version`, `py -3 --version` (3.12 or newer), `git --version`. Is the folder in its final place, and not in OneDrive?
2. `.\install.cmd --files-only` makes `venv` and loads the libraries. It takes some minutes.
3. `venv\Scripts\python tools\run_tests.py`

**Only the user** (each waits for a voice, a password or a click, so it hangs when you run it)
4. Double-click `install.cmd`. Tell them the questions before: the name, 20 seconds of speech, start with Windows.
5. Allow the microphone in Windows; sign in to Claude Code with a claude.ai account.
6. Voice data from another computer, if they want it: `friday backup` there and `friday restore` here, in their own terminal. A new recording is usually better, because
   each microphone sounds different. The password never belongs in the chat.

**Together**
7. `friday check`: every line should say `ok`. Claude Code need not be reopened, and nobody signs in again: the installer connects the one that is there.
   Only when it says so does the user sign in, themselves.
8. The user says the name, waits for the two tones, and speaks a full sentence. Only this shows that it works. Then `docs/FIRST-STEPS.md`: name, voice, what to try.

If a step fails: `docs/TROUBLESHOOTING.md`, then the skill `friday-diagnose`. Never remove the hashes from `requirements.txt` to get past an error.
Updating: the app's App page or `friday update`; a copy made with Git goes on with Git, see "Update" in `docs/INSTALL.md`. Removing: `friday uninstall` disconnects it; the voice data in `%USERPROFILE%\.friday-voice` is the user's to delete.

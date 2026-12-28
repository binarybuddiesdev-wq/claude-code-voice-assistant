---
name: friday-upgrade
description: Use when updating, adding or removing one of the voice assistant's Python libraries, when GitHub's Dependabot opened a pull request for the assistant, or when a library has a known security hole. Covers what to read, the fingerprints, and what the tests cannot show.
---

# Newer libraries

The assistant works without them. A reason is a security hole, a fault that hurts the user, or a new Python version. "There is a newer one" is not enough by itself.

1. **Start clean:** nothing uncommitted, `venv\Scripts\python tools\check.py` good. Note `git rev-parse --short HEAD` as the way back.
2. **Read what changed** between the two versions, at the library's own page. No notes found means "unknown", not "safe". Ask the user before a new first number, and
   for every one of these, because the tests use stand-ins for them:

| Library | What only the user can try |
|---|---|
| `sounddevice` | Calling, talking, plugging in a headset, after sleep |
| `onnxruntime`, `numpy` | Wake name and voice check: distances and likeness in the log must stay as they were |
| `edge-tts`, `miniaudio`, `piper-tts` | Hearing an answer, also without internet |
| `pywebview`, `pythonnet` | The window opens, and its buttons work. A file pulled onto a terminal is named there: that uses `_dnd_state`, a name inside pywebview that can change. The browser uses the WebView2 files that pywebview brings along: try it as `friday-test` says for `web.py`, and look at the command lines of both engines, since only that of the app's page may have `NOTFOUND` |
| `conpty.dll`, `OpenConsole.exe` in `friday/conpty` (not from pip) | Both of one version, signed by Microsoft (`Get-AuthenticodeSignature`), their fingerprints in `FILES` of `console.py`. Then a real Claude Code that answers in Telugu with emoji: whole words, nothing on top of anything |
| `xterm.js`, `xterm-fit.js`, `xterm-webgl.js`, `xterm.css` in `friday/ui` (not from pip) | All four from the npm packages of the same day, without the source map line; the version in `README.md` and `docs/HOW-IT-WORKS.md`. Then a real PowerShell and a real Claude Code in the page, see `friday-test` |
| `cryptography` | Restoring an **older** backup |
| `sherpa-onnx`, `onnxruntime` | Private mode, group mode, a short "turn off", the voices luna and leo |

3. **Try it apart:** a new `venv` in a temporary folder, never the user's own first.
4. **`requirements.txt`:** the exact version, and the SHA-256 fingerprints of the Windows files from `https://pypi.org/pypi/<name>/<version>/json`, never of a file you only
   downloaded. Every library that it brings along needs its line, too. `--require-hashes` refuses the rest. Never leave out a fingerprint to get through.
5. **`tools\check.py`** in the new `venv`.
6. **Hand it over:** `friday off`, `install.cmd --files-only`, and `friday on` only if it was on before. Tell the user what to try from the table, and how to go back.

Adding a library: first look whether Python itself or one that is already there can do it. Each one is more to trust. `hook.py` and all that it loads may use none.
A pull request of Dependabot is a suggestion: the same steps, and the user decides.

## GitHub's own tools

The actions in `.github/workflows` (`tests.yml`, and `build-installer.yml`, which also fixes Inno Setup and Python by their fingerprints) run only on GitHub, never on the user's computer, so there is nothing to try by hand. Instead:

1. The fingerprint must be the one of the official release: `git ls-remote --tags https://github.com/actions/checkout`. The version stands behind it only as a comment, which anybody can write.
2. Read the releases in between for what was removed or is no longer allowed, and compare it with what the workflows use.
3. Nothing but these lines may be different: `git diff main...<branch>`. "tests" has to be green on the pull request, and once more on `main` afterwards. "build installer" does not run on a pull request: after a change there, start it by hand.

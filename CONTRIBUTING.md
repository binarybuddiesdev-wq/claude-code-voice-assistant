# Contributing

Thank you for wanting to help. Reports of faults, ideas, better words in the five languages and code are all welcome.

## Report a fault or an idea

Open an issue; the form asks for what is needed. A security problem goes another way: see [SECURITY.md](SECURITY.md).

**Never attach** your voice, the folder `%USERPROFILE%\.friday-voice`, or a whole log. Copy only the lines that matter, and read them first.

## Change something

1. Fork the repository and set it up as in [docs/INSTALL.md](docs/INSTALL.md). `install.cmd --files-only` is enough for the tests.
2. Get the code checker: `venv\Scripts\python -m pip install --require-hashes -r tools\requirements.txt`
3. Switch on the checks before each commit and push: `git config core.hooksPath .githooks`. A push of code needs a security review; `venv\Scripts\python tools\reviewed.py --help` says how to note it. After each push look how the run "tests" on GitHub ended, and note that in the same way: the next push is refused until then. In a new copy that is the last run on `main`.
4. Set `FRIDAY_HOME` to an empty temporary folder while you try things, so that your own voice data is not touched.
5. Make the change on a new branch. For a fault, first write a test that fails because of it.
6. `venv\Scripts\python tools\check.py` must be good: the code checker and all tests, in about half a minute.
7. Bring the guides and `CHANGELOG.md` up to date, and open a pull request. The same check then runs on GitHub with Python 3.12, 3.13 and 3.14.

[docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) explains the parts. [CLAUDE.md](CLAUDE.md) has the rules; they hold for people as well as for an AI assistant. The most important ones:

- For everything about safety, an error means "no" or "not known", never "yes".
- The voice check and `friday/rules/permission.py` are never made weaker to get something to work.
- The four layers load one way only, see "Four layers" in that guide. A test checks it.
- Off means off: only the user turns it on again.
- What people have saved must still open after every change.
- No real voices, names, addresses or keys, also not in tests.
- Everyone gives the assistant a name of their own. Write "the assistant" in texts, and use a made-up name such as "Nova" in examples.

Tests cannot show that a microphone, a window or a key press really works. Say in the pull request what you tried by hand and what you did not.

## Licence

What you contribute comes under the licence of the project, the [GNU General Public License 3](LICENSE) or later. Bring in code, sounds or models of others only when their licence allows it, and add them to the table in `README.md`.

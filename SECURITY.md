# Security policy

This assistant listens to a microphone, presses keys and can pass a spoken "yes" to Claude Code. So a security problem matters, also a small one.

## Report a problem

**Please do not open a public issue for it.** On GitHub, open this repository's **Security** tab and press **Report a vulnerability**. Only the maintainers can read that.
If the button is not there, open an issue that says only that you want to report a security problem, without any details, and wait for an answer.

Say, as far as you know it:

- what somebody could do with it, and what they need for that (a program on the computer, a web page that Claude reads, a voice in the room)
- the steps to see it, with made-up data
- your version of Windows and Claude Code, `friday --version`, and the first line of `git log --oneline -1`

**Never send** anything from `%USERPROFILE%\.friday-voice`, a recording of a voice, a key or a password. If a line of the log is needed, copy only that line and read it first.

This is a project of volunteers: there is no fixed time for an answer and no reward, but each report is read.

## Which version

Only the newest finished version and the newest state of the branch `main` get fixes. Update as [docs/INSTALL.md](docs/INSTALL.md#update) says before you report.

## What counts

| A security problem | Known, and not one |
|---|---|
| Something is allowed by voice that should need the keyboard | A very similar voice, or a good recording of yours, passes the voice check: it is a convenience, not a lock |
| Somebody else's words count as yours without a sign of it | With `friday listen everyone` everybody is listened to |
| A project, a page or a note makes it do something | Claude itself does what a page says |
| Voice data, names of people or keys leave the computer, or get into the log | What [docs/PRIVACY-AND-SECURITY.md](docs/PRIVACY-AND-SECURITY.md) says goes online |
| Claude opens a website in the browser of the app that you did not allow, or fills in a password or a payment there; a website reaches the app or your terminals | What a website that you allowed says to Claude |
| A new version is put in that the makers did not sign, or that nobody asked for | Whoever controls the project's place on GitHub can hide a newer version |
| It records, or turns itself on, after you switched it off | Claude Code's own voice input |

All known dangers, and what stands against each, are in the table in [docs/PRIVACY-AND-SECURITY.md](docs/PRIVACY-AND-SECURITY.md).

# Set up the assistant on a computer, step by step

For a new computer, or the same one after Windows was reinstalled. Plan about 20 minutes, and a quiet room for steps 5 and 6.
You can also open Claude Code in this folder and say: *"Read CLAUDE.md and help me set up the assistant on this computer."*

## 1. What you need

| Needed | How to get it | How to check |
|---|---|---|
| Windows 11 (64-bit). Windows 10 was not tested | | Windows key, type `winver` |
| A working microphone and speakers | | Settings → System → Sound: the bar moves when you talk |
| Internet | | |
| A paid claude.ai account for Claude Code | https://claude.ai | |
| Claude Code | step 2 | `claude --version` (the assistant was tested with 2.1.357 and 2.1.358) |
| Git, to download the code. Not needed with a zip | https://git-scm.com/download/win | `git --version` |
| Python 3.12, 3.13 or 3.14 | `install.cmd` offers to install it | `py -3 --version` |
| Microsoft Edge WebView2, which shows the app | Part of Windows 11. Otherwise https://developer.microsoft.com/microsoft-edge/webview2 | The app opens |
| About 700 MB of free disk space, 1 GB with private mode or group mode | | |

You do **not** need Node.js, a graphics card, an API key, or any paid voice service.

## 2. Install Claude Code

Open PowerShell (Windows key, type `PowerShell`) and run:

```powershell
irm https://claude.ai/install.ps1 | iex
```

Open a new PowerShell window, type `claude`, and sign in **with your claude.ai account**. An API key is not enough: Claude Code's own voice input, which
turns your speech into text, needs the account. The current instructions are at https://code.claude.com/docs.

**Check:** `claude` opens and answers when you type "hello".

## 3. Get the assistant

**With the setup file, the shortest way:** do step 4 first, then double-click `voice-assistant-setup.exe`. Python and all libraries are inside, it asks for no administrator, and it goes into `%LOCALAPPDATA%\Programs\friday-voice`. It is not signed: Windows may say "Windows protected your PC".
Go on with "More info" and "Run anyway" only when it comes from the page of this project; `Get-FileHash voice-assistant-setup.exe` shows its fingerprint, to compare with the one published there. At the end it asks the questions 6 to 9 of step 5. Then go on with step 6. No setup file on that page yet? Then take one of the other ways.

Choose a folder that will stay where it is, such as `C:\friday-voice`. Not OneDrive, and not a USB stick.

**Without Git:** on the [page of the project](https://github.com/binarybuddiesdev-wq/claude-code-voice-assistant/releases/latest) press "Source code (zip)" under the newest version, and unzip it to `C:\friday-voice`, so that `install.cmd` lies directly in it.
Newer versions then come with a button in the app. No such page yet? Then there is no finished version, and one of the other two ways is right.

**With Git,** to work on it yourself, or to have each change at once:

```powershell
git clone https://github.com/binarybuddiesdev-wq/claude-code-voice-assistant.git C:\friday-voice
```

If Git opens a browser window to sign in to GitHub, do that once.

**From another computer of yours:** there run `friday export D:\` (any folder). Copy `friday-voice.zip` over and unzip it to `C:\friday-voice`.
The zip contains the program and none of your voice data.

**Check:** `C:\friday-voice\install.cmd` exists.

## 4. Allow the microphone

Settings → Privacy & security → Microphone: switch on **Microphone access** and **Let desktop apps access your microphone**.
Then Settings → System → Sound → Input: choose the microphone you will use, and set its volume to about 80.

## 5. Run the installer

Double-click `install.cmd`. If Windows warns about an unknown program, choose "More info" and "Run anyway": the file is not signed.

It does this, in this order:

1. **Python:** if it is missing, it asks to install it. Press `Y`.
2. **Libraries:** about a minute. Each one is checked against its maker's fingerprint. They go into the `venv` folder here, nowhere else.
3. **Protection:** from now on only your Windows account, administrators and Windows itself can change these files.
4. **The `friday` command** is added.
5. **Claude Code is connected** for every project, before anything is asked. A backup of its settings is made first. The installer says whether Claude Code is there and signed in; your sign-in is used as it is.
6. **`What do you want to call me?`** type any name, in any language, such as `Hey Nova`, and press Enter. Then say it once after each tone,
   three times, the way you will normally call it. The guiding voice speaks the language of Windows when that is Telugu, Hindi, Tamil or Kannada, otherwise English; the same instructions are on the screen.
   The Start menu entry and the icon get this name.
7. **`Learn your voice now`:** `Y`. After the tone talk normally for 20 seconds, alone, about anything. This is why other people are ignored.
8. **`Start ... by itself when you sign in`:** `Y` if you want that. It then starts with Windows, except when you turned it off yourself.
9. **`Look once a day whether there is a newer version`:** `Y` if you want that. It asks GitHub and sends nothing about you. Not asked in a copy that was made with Git.

If something fails, the window says why. Fix it and double-click `install.cmd` again: it continues, and nothing is lost.

## 6. Try it

1. Go to a Claude Code window. One that was open already works, too; you need not sign in again.
2. Say the name. Two rising tones play, and a red **REC** appears in Claude Code's input box.
3. Say a full sentence of about five seconds, such as "Tell me in one sentence what this folder is for".
4. Stop talking. Your words are sent, and the assistant speaks the answer.
5. Open the app (Windows key, type the name you gave), press **Turn off** on the Now page, then **Turn on**. You control the microphone from here.

How it gets to know you, and what to say on the first day: [FIRST-STEPS.md](FIRST-STEPS.md).

If not, look at `friday status` in a new PowerShell window and at [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

## 7. The same settings as the first computer

Settings are personal and are not copied. These commands give the ones that worked well (December 2026). The app has them too.

```powershell
friday sensitivity easy      # wakes up more readily
friday language telugu       # spoken answers in Telugu mixed with English words
friday voice shruti
friday listen me             # only your voice
friday private off           # Claude Code's own voice input: the red REC, and the best spelling
friday widget off            # only the app window, no small window in the corner
friday startup on
```

Optional: `friday answers` teaches it your spoken "yes" and "no" for small permission questions, and `friday friend "Name"` adds another person.

## Moving your voice data (optional)

Recording again on the new computer is better, because each microphone sounds different. If you still want to move it: run `friday off` on both,
then, in your own terminal, because you type a password:

```powershell
friday backup D:\                        # on the old computer; D: is a USB stick
friday restore "D:\friday-....backup"    # on the new one, then: friday on
```

The file is locked. Without the password nobody can open it, not even you. Restoring first copies what was there to `before-restore` in the assistant's own folder, and names
taught on the new computer stay in the list. Not in the file: the Sarvam key (enter it again), the log, the terminals of the app and their background pictures, what websites saved in its browser, reminders, the notes of what was finished, and files that are damaged; `friday backup` names those.
Even locked, do not put the file in Git or a chat.

## Update

The app's App page (in the settings), **Check for updates**, or `friday update`. That is all; more in [USAGE.md](USAGE.md#newer-versions).

**A copy that was made with Git:**

```powershell
friday off
git -C C:\friday-voice pull
C:\friday-voice\install.cmd --files-only     # new libraries and a new friday command, no questions
friday on
```

**You moved the folder?** Double-click `install.cmd` in the new place, because the
connection, the Start menu entry and the start with Windows point to the old one. If Claude may use the browser of the app, switch that off and on again (Safety page), for the same reason.

**Go back to a version that worked:** `git tag -n` lists the saved ones. Then `friday off`, `git switch --detach v0.9-beta`, `friday on`.
`git switch main` returns to the newest.

**With the setup file:** a newer one goes over it. Close the app and the windows of Claude Code first; terminals in the app go on. Your voice, names and settings stay. The assistant is off afterwards.

## Remove

**It came with the setup file:** Windows' Settings → Apps → Installed apps → Voice Assistant for Claude Code → Uninstall. That does all of the following, except for your voice data.

`friday uninstall` stops the assistant, takes it out of Claude Code, the Start menu and the start with Windows, and puts Claude Code's earlier voice setting back.
Terminals that are open in the app go on: end them there first, with the × beside each name.
Then delete `C:\friday-voice`, and `%USERPROFILE%\.friday-voice` if you also want your voice data gone.

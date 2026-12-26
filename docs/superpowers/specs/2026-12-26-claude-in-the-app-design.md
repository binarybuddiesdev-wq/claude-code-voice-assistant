# A terminal inside the app

Status: approved by the user on 2026-12-26 with the clickable design, and built the same day. Built differently from this text: `/bg` conversations are not taken over; the page asks `logic/terminals.py` and not `desk.py`; keys go through `logic/aiming.py`; addresses open with a click, but only `http` ones and through a check; paste works, and copying is asked for by the page. What counts is `docs/HOW-IT-WORKS.md`. The plan is in `docs/superpowers/plans/2026-12-26-terminal-in-the-app.md`.

## What and why

The user wants full control from the app: talk, type, watch, answer questions, without going back to a Claude Code window. Closing the app must not stop Claude.

**Goals:** a real terminal (PowerShell) on a page of the app, in which `claude` opens Claude Code with the sign-in that is already there, and every other command works, too; the real Claude Code on that page, by voice and by keyboard; it goes on while the app is closed; the page is there again as it was.
**Not now:** a chat design of our own, Claude Code on another computer, several conversations side by side.
**It has failed when** closing the app loses work, words land in the wrong conversation, or something can be allowed that needs the keyboard today.

## Ways that were looked at

| Way | For | Against |
|---|---|---|
| **A real terminal on the page (the user's idea, chosen)** | Claude Code with everything it can do, and `git`, `npm` and the rest. After Claude Code you are back in the terminal | The page can start any command, so what may type into it is strictly limited |
| Only Claude Code on the page | A little safer | No other commands; empty when Claude Code ends |
| Our own chat screen, Claude Code hidden | Fully our look | Permissions, commands and voice would be built again, and something would always be missing |
| Only a live view of the window | Quick | No control |

Who keeps Claude alive while the app is closed: a small keeper program of our own (chosen), or Claude Code's own background sessions. The keeper was tried and we decide when it ends. Claude Code's own way is used to bring in a conversation from another window.

## What you see

![The finished page](../../images/terminal.jpg)
![What changed, beside a terminal](../../images/changes.jpg)

A new place "Terminal" beside "Now" (the user: it is a terminal in which everything works, so it is not called Claude). Left: your terminals with their state, "New terminal", and the ring, smaller. Right: the terminal. Below: what the assistant does, with Send now, Cancel and Stop.

The terminal can fill the whole screen (button or F11); only the line below stays. The sidebar folds away to the first letters of the terminals, each with a dot: works, asks, finished.

Added on 2026-12-26 in the clickable design, and agreed on:

- A new terminal asks for its folder first: recent projects, a search, or Windows' own folder window.
- When Claude asks something, Yes and No stand below the terminal. When another terminal asks, "Look" leads there.
- Scrolling back with "Back to the newest", and a search (Ctrl+F).
- Text size (Ctrl and +, -, 0), copy everything, links that can be clicked. Several pasted lines never run before Enter is pressed.
- Rename (F2 or a double click), Alt+1 to Alt+9 to switch, Alt+N for a new one. To check: whether these keys are free in PowerShell and Claude Code.
- The ring almost stands still while you type, and is drawn less often.
- Two terminals side by side with a line that can be pulled. Voice and keys go only into the one with the bright border, and the line below names it.
- "What changed": the files that Claude changed, beside the terminal. A click on a line puts "In <file> line <n>: " into Claude's box and sends nothing. The changes come from Git; a folder without Git says so.
- A background for each terminal (asked for by the user): that of the app, none, or a picture of one's own, with a picture icon at the top of each terminal. A picture is darkened by itself according to how bright it is, and there is a slider.
  In the real app: only picture files, checked by opening them and saved anew in a smaller size (which also takes out the place where a photo was made), kept in the user's folder, never sent. The page may load them only from the program itself.
- Settings for all terminals behind one icon (asked for by the user), also Ctrl and comma: text, cursor, program and folder of new ones, behaviour, keys. The background stays outside, as it belongs to one terminal. Copy, paste and rename are in the menu of the right click.
- A file pulled onto a terminal is named there, as in other terminals; it becomes the background only on "Your picture".
- Decided with the user afterwards: only "files changed", side by side and full screen stay on the terminal itself. Settings and background stand side by side at the top of the sidebar, and the background is always that of the terminal in use; both also in the menu of the right click, for full screen and the folded sidebar. The search has no icon, only Ctrl+F and the right click.
- "App" as background shows the one ring, large and darkened, behind the terminal; behind both when two of them show it. With a picture or none it goes back to the sidebar. There is never a second ring. Measured in the design: white text at least 7 to 1 against the brightest hundredth of the ground in all states, grey text at least 3 to 1; about 60 pictures a second, also with two terminals. Not measured on a weak laptop.
- Both open as a window in the middle (asked for by the user). Background: a large preview with the real lines of the terminal and the moving ring, the choices as pictures below, a slider for the darkness (also for the ring), "Use on all terminals", and a word when the text would be hard to read. Settings: the tabs Look, New terminals, Behaviour and Keys; fonts, spaces and cursors are shown, not described. Every choice counts at once.
- A new switch for the whole app, not only here: the button is the ring, hollow when off, lit in the colour of the present state when on.

## How it behaves

- **New terminal:** choose a project folder. It is a plain PowerShell; `claude` is typed like every other command.
- **Your voice goes in only while Claude Code runs in that terminal and its box is there.** Otherwise a spoken sentence could run as a command. When it is not known, it counts as no.
- **Calling the name:** with the Terminal page open the words go into the conversation that is shown, and you stay in the app. With another Claude Code window in front it is as today. Otherwise they go to the conversation you talked to last, and the spoken answer comes without a window opening. When it is not clear which one is meant, nothing is sent and the assistant asks.
- **Closing the app:** everything goes on. Answers and small permission questions are spoken as today.
- **Turning the assistant off:** it stops listening; the conversations go on. Only "End" ends one, and it asks first while Claude is working.
- **Shutting Windows down** ends them. The list then offers to continue them.
- **A conversation in another window:** type `/bg` there and choose it in the list.
- **Permissions:** the same rules as today. The page adds no new way to a spoken yes.

## Inside

- `outside/keeper.py`: one small program for each conversation. It holds the terminal in a console of Windows' own (ConPTY, no new Python library), remembers what was last shown, and lets the app come and go through a pipe that only this Windows user can open, with a key.
- `logic/desk.py`: start, list, show, type, resize, end. `ui` only draws. The four layers stay as they are.
- `ui`: the page and xterm.js 6 (MIT, its text goes into `licenses`), the terminal of VS Code. Tried beside ghostty-web 0.4: that one is younger, and Telugu typed into it did not arrive in the trial.
- Voice: the assistant gives the talk key to the keeper instead of to the window in front. It still checks that Claude Code really records.
- Safety: what Claude Code prints is drawn as text, never as a part of the page; it cannot open links, use the clipboard or call the program. New lines in `DOORS` and in the skill `friday-security`.

## What was tried, and what is not known

Tried on 2026-12-26 with Claude Code 2.1.358: the same Claude Code went on after the pretend app had closed, and a new one showed it again, with the text that was typed before. Typed text was there after 23 ms. With xterm.js in a hidden browser, on a real PowerShell: `git log`, `claude` (signed in, without asking), and after closing the page and opening it again all 32 lines were the same.

Not known:

1. **Whether Claude Code's voice input works in there.** It needs the real microphone, so the user tries it. It is the first step. If it does not work we stop and choose: speech to text on this computer, or typing only.
2. **Telugu letters in Claude Code's box.** The terminal passes Telugu on whole, in and out. Claude Code itself leaves out some vowel signs and spaces when it draws its box, and the letters stand too close. The program gets the letters whole; whether Claude reads the sent message whole is still to be tried.
3. How quick the ring and the terminal are together on a weak laptop.

## Order

1. The keeper and a bare page with the terminal; the user tries the voice. Go on or stop.
2. The page as in the pictures, the list, new and continue.
3. Voice, spoken answers and permissions for conversations in the app.
4. Security review, guides, tests, pictures.

## Later version: files and a code editor (looked into, not decided)

The user would like to see files and folders and edit code in the app, as in VS Code. Not part of this version; this version only leaves room for it.

| Way | What it gives | What stands against it |
|---|---|---|
| **Monaco**, the editing part of VS Code (MIT) | The same typing, colours, search, several cursors, comparing two versions; suggestions for JavaScript, TypeScript, CSS, HTML and JSON | No VS Code extensions. File list, tabs, search in all files and Git view are ours to build; suggestions for Python and others need a language server each |
| VS Code's own parts put together (`monaco-vscode-api`, MIT) | Much closer to the whole of VS Code, with some extensions | Large; built only on Linux, macOS or WSL; Microsoft's Marketplace is not open to other products, only Open VSX |
| Microsoft's own server for the browser (`code serve-web`) | The real VS Code | Its licence forbids combining it with an application for others to use. Not tried |
| code-server | VS Code in the browser, MIT | No Windows releases; Open VSX only |
| "Open in VS Code" | Everything, with the user's own extensions and settings | A window of its own |

Proposed: Monaco for looking, comparing and quick edits, and "Open in VS Code" for the rest.

Tried on 2026-12-26 with Monaco 0.52.2 in the glass page, on the user's computer, headless: 60,000 lines open; 61 pictures a second at rest and 60 while scrolling, as without it (longest gap 52 ms while scrolling); a typed letter in 17 ms (worst 29); ready in 0.5 s, from the internet. Memory was not measured in a way that counts, and weak laptops not at all.

Room to leave now: the right side holds tabs, of which a terminal is one kind; each terminal knows its folder; the editor is loaded only when a file is first opened. An editor reads and writes files, so it needs `friday-security` first: only inside the opened folder, no links out of it, and a change by Claude to an open file is shown, never overwritten.

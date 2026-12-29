# The design of the app, to click through

This is the design that the app was built from, as it was on 27 December 2026. It is a drawing that you can click, not the app: it hears nothing, runs nothing in its terminals, and every name and project in it is made up.
The app has gone on since then, so where the two differ, the app is right.

## See it

1. On the [first page of the project](https://github.com/binarybuddiesdev-wq/claude-code-voice-assistant) choose **Code**, then **Download ZIP**.
2. **Unpack the ZIP first.** Opened inside the ZIP, the page does not find its other files.
3. Double-click `index.html` in `docs/design`. It opens in your browser.

GitHub itself shows only the text of `index.html`, not the page. You need internet: the glass ring (three.js, from jsdelivr.net) and the fonts (from Google) are loaded when the page opens. Without it the ring is missing.

Try the places at the top, **What is new** and **Next** at the bottom, and **Try a state** for what the ring does while it listens, works and speaks.

## The files

| File | What it is |
|---|---|
| `index.html` | The page, the ring and the first place, Now |
| `terminal.js`, `terminal.css` | Terminals and the list beside them |
| `browser.js`, `browser.css` | The browser |
| `pages.js`, `pages.css` | Today, People & memory, Settings |
| `walls.js` | The pictures behind a terminal |
| `xterm.js`, `fit.js`, `xterm.css` | [xterm.js](https://xtermjs.org), the files that the app had on that day; MIT, [licenses/xterm-MIT.txt](../../licenses/xterm-MIT.txt) |

Nothing in the app loads anything from this folder.

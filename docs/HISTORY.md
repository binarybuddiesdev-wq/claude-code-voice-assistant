# What was built, and why

23 to 28 December 2026. Every step is also in `git log`; `git tag -n` lists the versions to go back to.

1. **First version.** Goal: talk to Claude Code hands-free, in Telugu mixed with English, for free, and hear short natural answers. Wake word,
   voice check, Claude Code's own voice input for speech to text, Microsoft's voices for speaking. (tag `before-ten`)
2. **Ten improvements.** Steadier voice check, calling from any window, news during long work, yes and no by voice for small permissions, optional
   Sarvam voices, a settings window, an installer.
3. **Names.** Any wake name in any language. Every name stays saved, so going back needs no recording. (tag `before-app`)
4. **The app.** Three designs were made; the wall of 3D pins was chosen. One window with every setting, and an optional widget.
5. **Security review.** Files protected from other accounts, projects cannot run code inside the assistant, fingerprints for all downloads, encrypted
   Sarvam key, stricter permissions by voice, a page without internet. See [PRIVACY-AND-SECURITY.md](PRIVACY-AND-SECURITY.md).
6. **After the first night.** The laptop had slept, and calls ended in a beep without a reason. Now the assistant opens the microphone again after sleep, starts
   again after a crash, notices a new or dead microphone, says why a message was lost, and lets you say it again.
7. **Back to Claude Code's own voice input.** See below. (tag `working-2026-12-24`)
8. **Off means off.** "Turn off" on the Home page and by voice; it stays off after a restart; and switching off or pausing in the middle of a message also
   ends Claude Code's own recording.
9. **Turning on shows at once.** It took 2.5 seconds without any sign, so people pressed again and hit Pause, which appears in the same place.
10. **Its own name everywhere.** A new wake name also changes the title, the icon, the task bar, the Start menu and the messages.
11. **Space is yours again while it is off.** The assistant needs Claude Code's voice key in "tap" mode. Turning it off now gives you your own setting back.
12. **No waiting without a word.** Messages spoken while Claude worked sat in its queue for minutes, in silence. They now go in at once, and a long
    silence is explained.
13. **It gets used to you.** It used to remember only the last way you sounded. Now it keeps several of your tones, learns how your calls sound, remembers
    misheard words, and notices when you talk differently from usual. Sentences during long work no longer repeat.
14. **Short sentences get through.** Messages of 2 to 5 seconds in your own voice were often written but not sent. They are now also judged as a whole.
    About 1 % of strangers pass, instead of about 0.1 %.
15. **Second security review.** The whole program was read again and each fault reproduced before it was fixed: keys that could land in a permission question of
    another window, a recording that went on behind other windows, ways around the rules for permissions by voice, Windows programs taken from a project's
    folder, and small file clashes that could stop a part of the assistant for good.
16. **It fits itself to you.** Notes about your slang and how you like answers, your mood from words and voice together, and the moment (busy, late).
    The filter for calls in other voices never came on in daily use, because one weak call was enough to block it; now one in eight does not count.
17. **Fewer wrong wake-ups, quicker sending, four new things.** In the log only 48 of 105 wake-ups led to a message. On 15 minutes of other people's Telugu a sound like the name came
    10 times and the voice check stopped 7. Two of the others passed because a second call within ten seconds always counts, which stays, so that you are
    never locked out. Very clear calls no longer pass in any voice. The wait after your last word went from about 1.6 to 1.2 seconds, and
    grows by itself when it cuts you off. New: "cancel that", reminders, what was finished today, and a locked backup.
18. **Help, Today, skills.** The log showed 305 "almost woke up" in two days, but only 21 of them within ten seconds before a real call, so most were noise and
    a looser wake word would have been wrong. Instead you can say "that was me". The voice check was looked at in the same way and left alone: of 37 messages refused, the five close to your
    voice were all from before the noon change of 24 December. The two refused after it had 0.36 and 0.22, and your own usually have 0.67 or more.
19. **Rules that check themselves.** The rules for changing the assistant stood only in the guides, so keeping them depended on whoever read them. The ones that a program can check
    are now tests, together with a code checker, and one command runs the same check here, before each commit and on GitHub. Not taken over: layout rules (they find no faults),
    a fixed share of tested lines (the microphone and window parts can only be imitated there), and a separate file per decision (this page does that).
20. **A review of everything, with the real programs.** 14 faults, each reproduced first and now with a test in `tests/test_faults.py`. The three that mattered: with words already in Claude
    Code's box, the assistant's Enter could send them; signs such as `&` in a `friday` command could start another program, because it was a `.cmd` file; one damaged file kept the assistant from
    starting. The assistant now asks Windows' sound system who records. The list of microphone use in Windows' settings (registry) was tried first and is no good: Claude Code is not in it.
21. **Several people.** Claude Code's speech-to-text gives the words but not who said them, so the assistant adds that: it describes every second and a half of the sound with the model that also checks your
    voice, sorts these into people, and gives each moment to the most likely one. Tried and dropped: judging each piece of speech by itself (50 to 70 % right in a room, when nobody pauses between two
    people), and taking the average voice off first (no better with other people than those it was made from).
22. **Ideas from another project.** Its skills were compared with these. Taken over: kinds of errors with a rule for each, a list to fill in for every review, a table of what each change needs, rules for
    saved data, a table of dangers. The first two found a fault at once: a hook that stopped told Claude nothing. The share of tested lines, turned down in step 19, came back in another form: a floor that may not
    sink, highest for the parts about safety, not a goal for everything. Python counts the lines itself: the usual library (`coverage`) adds itself to every start of Python in `venv`, so also to
    the assistant's hook. Not taken over: helpers for each role, a fixed form for commit messages, and what belongs to web servers and databases.
23. **The guides against the program.** Every sentence of the guides was compared with the code, with the drift report of Google's Elephant-Goldfish plugin. 17 differences, two of them faults in the program:
    a spoken yes could show `git diff`, and a switch that was off did not stop everything. Reading the guides by themselves had not shown them. Worth it before a larger release, too slow for every push.
24. **A memory, a character, a livelier voice.** On a day with 17 spoken messages Claude was asked each time to note how the user talks, by running a command. It noted nothing. A line in its answer costs it
    nothing, and in 33 trial messages with the real Claude it noted what mattered. The memory is a text file for each month, searched by words and by their consonants, because speech-to-text writes "login" on one
    day and "లాగిన్" on the next. With one file for each day a year of talks took 7.5 seconds to read, now 0.1. The voices were measured with speech-to-text: Supertonic 3 needs 0.34 seconds for a second of speech on two
    threads, and laughs. Claude only writes a sign such as 😄, and every voice makes of it what it can.
25. **A second look at the memory.** Somebody who had not written it went through it with trials of their own. With other words than those of the talk ("when is the wedding" for "my sister is getting married") it found 1 of 20.
    Now Claude writes a few related words beside each talk that matters, and it finds 14 to 16 of 20, in Telugu mixed with English 18 or 19 instead of 11, and all 20 with the same words. No second model on the computer was needed for that. It also turned out that
    "forget art" deleted "started a bakery", that a damaged list was replaced by one new fact, that a password told in another order was kept, that an error in the memory took the spoken answer away, and that
    after 30 talks without a note Claude was asked again with every message. With 18,500 long talks the hook needed 1.4 seconds, now 0.3: it opens only the lines that can fit.
26. **Two conversations.** A joke in the middle of the work went into the project's conversation, cost its attention and waited behind it. Now a small Claude looks at each spoken message that is not clearly work, and answers what is just talk itself.
    Tried with 70 labelled messages in English, Telugu and Hindi: Haiku sent 2 to the wrong place, Sonnet none, both in about 1.5 seconds; Sonnet is also better company, so it was chosen although it uses more of the plan.
    Sorting by words alone was not good enough to decide "just talk", so it may only say "clearly work". Claude Code puts a dropped message back into its input box; nothing in its hooks prevents that, so `box.py` empties it.
27. **A plug board.** Memory, notes, style and the others called each other by name, so none could be taken out. Now they answer to events in `extras.py`, and a test deletes each one in turn.
28. **Somebody near you.** On the first morning "2 people spoke" stood beside about a quarter of the messages, and each of these skipped the small talk. Whether somebody was really there is not known, because no sound is kept, and in
    a trial with made-up voices fading into noise it did not happen. So the check stays as strict as it was; such a message is answered without anything personal, and the log now has numbers to find the cause.
    Teaching it that such a voice is yours was not done: another person would then slowly count as you.
29. **A number.** 0.9 beta: complete, but not yet tried on a second computer, with other voices, or with several real people in group mode. 1.0 comes after that. (tag `v0.9-beta`)
30. **A third review of everything.** Each suspicion was tried in a copy before anything was changed, and the new tests were run against the old program, too: they fail there. The worst was one sign. Python's `splitlines` also ends a line at
    signs that a web page can hold (U+2028), so a page could cut its own words out of the conversation that the check for planted notes looks at. Left as they are: Python needs 0.04 of the 0.14 seconds that the hook takes, and loading its own files
    the rest; the check for speech (2 milliseconds for 100 of sound) is the model's own work.
31. **Tidier inside.** Measured first: 706 functions, half of them no longer than 6 lines, no copied code and no circles, but a few that decided a dozen things at once. Those were split, and proved by running the old and the new
    program through the same 33,984 situations. Looked at and left alone: making the sound of the online voice (25 milliseconds in a whole sentence; most of the 0.65 seconds until its first sound is the service), and `permission.py`, whose one long
    function is easier to check when all its rules stand together.
32. **What had been left.** The listening program has a fourth part, `learning.py`, and `permission.py` one function for each kind of tool after all, once 31,458 questions had the same answer before and after. No function is over 9 now. The app's
    page was read for the first time and tried in a browser without a window, in every look and with hostile words in every value: none came through, but after a refused change it went on showing the new value, "private" included.
    The worst fault was found by looking at names: Python counts Telugu and Hindi vowel signs as no letters, so రాము and రమా were saved as the same friend. New: the skill `friday-security`, with a list of all places that can do harm which a test keeps complete.
33. **That skill on the whole program.** Five faults. The three that mattered needed something from outside: a disk that is full, a script that runs at the same moment, and new kinds of entries in the conversation file of Claude Code.
    A list of known kinds had gone out of date without anybody noticing, so now the unknown counts as foreign. Looking through the whole of a long conversation refused true notes by chance (17 of 20 kept instead of 19), because in 69 million letters a few usual words always meet somewhere;
    far back all words of a note must now stand together (18 of 20).
34. **Why the skill had missed three.** Minutes after the push Anthropic's own reviewer found three holes in these repairs. All were of one kind: a check reads a text in another form than whoever uses it. Its instructions name that kind, ours did not, and whoever writes a
    repair is the worst one to judge it. The idea to look for such pairs is from that plugin; to attack a repair with other ways to the same end and to look for its cause elsewhere, from the public skills of Trail of Bits, in our own words. A test now tries every
    check with 32 disguises, and at once found holes that neither review had seen. That reviewer then found that a check forgot capitals when it had learned hyphens, so the test tries two disguises at once, too.
    In the lock for the push it found that a list of what needs no review must name each file: "every .txt" had let the list of libraries through. Anthropic has no security skill in its public collection, but two plugins: `security-guidance`, which is used here, and `claude-security`, which looks through a whole program with
    several Claudes and uses more of the plan.
35. **The stricter skill on the whole program.** Six faults that the first round had passed over. The check for misheard words compared words together with their signs, so "no," was not "no": 378 of 462 tries came through. The test had tried every check with the same sentences, which another
    rule stopped anyway, and so never saw this one work alone. Now each check is also tried with words that only it refuses. The second lesson: text that was saved before a rule was made has never been checked by it, so it is checked again when it is read. Reminders that sound like an
    order are not refused, because usual ones do ("don't forget to send the letter"): they are spoken, but a Claude does not read them.
36. **What the log said about daily use.** One message in four was refused, "still working" came more often than answers, and "2 people spoke" stood beside messages of one person. The last one could now be repeated with public recordings (OpenSLR 66, Telugu): the detector holds on to speech for a moment too long, and in a noisy
    room the pause behind it became a person of its own. The loudness of the room itself, taken from moments without speech, tells them apart. The first try took the quietest tenth of the whole message for the room; a test with people who never pause showed that the softest one then vanished.
    Looked at and left alone: a lower limit for whole messages (0.60 lets in 5 more of 100 own messages, but nearly twice as many strangers), and Claude Code's own way to run a hook in the background, because the end of one answer could then clear away the marks of your next message. Only the slow search for where a note is from runs apart.
37. **Check for updates.** Four commands and Git were too much for everybody who only wants to use it. Looked at: `git pull` behind a button (needs Git, and trusts whoever can write to the project), a `setup.exe` (Windows warns about it without a certificate that costs money), and updates without asking
    (a program that hears a room and presses keys must not change by itself). Chosen: signed versions on GitHub and a button. It was tried with a real Python, real libraries and a small server: changed downloads, a version that does not start, and a cut after each single file that is moved. The old one came back each time.
    That it listens again after an update was only tried with a stand-in.
38. **Seven things for every day.** A key to talk, refused messages that wait for your Enter, "how far are you?", your own commands, "good morning", another project by its name, and a report. The first is a switch and off: the name stays the usual way. Windows is asked for this one key (`RegisterHotKey`); a program that listens
    to all keys would have been simpler to write and could read passwords. For the refused messages Claude Code's guide helped: writing one sign ends its recording and leaves the words. Escape comes only when the recording is seen to go on, because without one it would stop Claude's work.
    For another project the wrong window was the danger, so nothing is guessed. A real Claude Code in a hidden window showed two things no stand-in had: its empty box shows grey words that look like written ones, hence one letter first; and the text window of Windows loses Telugu letters where two scripts meet,
    which had left Telugu messages in the box after small talk, too. The microphone together with a real key press was not tried.
    GitHub's run had been red for nine pushes, unseen: a test took the short name of a folder there for a real one, and a mark that one test left upset another. Both now fail or cannot happen on the own computer, too. The third was first explained by a guess (a window that draws late), and the run stayed red. Measured, it was another: the test's window never emptied, so the helper pressed 60 keys in 5.1 seconds, and the listener gives up after 6. Now it ends after 3 and says so. With 32 busy programs beside them the tests with a real window showed two more weak places, a fixed second of waiting and the program's own short limits; both are repaired, and a rule refuses the first.
    Red runs had stayed unseen twice, for eleven and for nine pushes, though a guide asked to look. So now git refuses a push until the end of the last run is noted (`tools/reviewed.py`). A red run is repeated here first, with the same message, before it is repaired.
39. **Four layers.** The window knew files, limits and other parts, so a new look would have meant changes everywhere. Now `ui`, `logic`, `rules` and `outside` are folders that load one way only, and a test refuses every line that goes back.
    The rules can be tried without a file or a microphone. 1,216 functions stayed word for word the same, the other 259 were read one by one. 66,320 permission questions got the same answer from the old and the new program, and the hook is as fast as before. Two faults came up on the way. "Listen only to me" by voice was answered
    with "okay" also before a voice had been learned, while everybody still counted. And a stand-in at a function's old place replaced nothing, so one test opened the real microphone (nothing was kept); now no test can.
40. **The voice engine.** The wall of pins was replaced: the user wished for something of today, in 3D and moving. Several designs were refused, among them one from folk art; the one with glass blades was chosen at first sight. 168 blades show the last eight seconds of the real sound and stand differently in each of the four places,
    and the sky says what is happening. The eleven pages became four places with their pages below them, and no setting was lost. The light through the glass is worked out for red, green and blue alone, without drawing the scene twice, so the graphics chip of a usual laptop manages 60 pictures a second at 1920 x 1080. It draws nothing while the assistant is off or paused.
    How well each word can be read was measured on the finished picture in every colour. The three looks went, because the colour has a meaning now; the setting stays in the file, so that nothing saved is lost.

41. **Terminals in the app.** The user wanted to see in the app what Claude does, and to work there. First idea: show Claude's answers in our own way. Dropped, because each new thing in Claude Code would have been missing; a real terminal shows all of it, with the sign-in that is there.
    Several open-source ones were tried in a throw-away folder; xterm.js, which VS Code uses, too, was the lightest that runs in the window we have. The look was agreed on in a clickable design before a line was built.
    A terminal must outlive the app, so each lives in a small program of its own; Windows has the console for it since version 10. One key needs 4 milliseconds to the screen, 20,000 lines 2.7 seconds, with 61 pictures a second beside it.
    Its page can type commands, which no page of the app could before, so the review looked for ways into it. Five things were repaired: lines pasted into a program inside PowerShell would have run at once; text on the screen could switch on a way of pasting that PowerShell does not know; a Git store could lead to another computer by way of a second one;
    Git LFS could be started by a project; and a question that opened while words were written could have got a digit out of them as its answer. Anthropic's reviewer then found four more of the same kinds: a project inside the project whose Git folder lies on another computer, a file name quoted for PowerShell while another program was reading, "Yes" buttons for answers that allow more than once, and
    the way of pasting still believed of unknown programs. What the screen says is believed now only of Claude Code and Git Bash, and a Yes only of the exact words. A second look at those repairs found five weak places in them: junctions, a link half way along a path, a good look that counted for later ones, programs whose starter had ended, and letters that turn into other signs. Now Windows counts
    the programs of a terminal, and each step of a path is checked before it is touched. Then the first real use showed Telugu letters on top of each other: the console inside Windows and Claude Code count
    vowel signs differently, so letters were lost before they reached the page. Microsoft's newer console counts as Claude Code does. A code editor in the app is an idea for later.
42. **Every Claude at a glance.** With several projects open nobody knew which Claude waited. The idea of a list by urgency came from herdr, a tool for terminals. 22 improvements were agreed on in a clickable design first, then all of them were built at once.
    Tabs came last: one line for each project at the left, its terminals as tabs above, because a list of all terminals grew too long. The names of before became the names of the tabs.
    A Yes from the list was the delicate part, because you do not look at that terminal. The page may not say itself that a question is harmless: the hook marks it, with the same rules as for a spoken yes, and takes the mark away as soon as a second question is open. Anthropic's reviewer found two ways around that: a line of a file that looked like the frame of the question hid what stood above it, and after one of two questions was answered the next one counted as alone. The first repair took each message of yours for a sign that no question was open; one that had waited in the queue is none, and neither is a new start of the assistant. The whole question has to be seen, and the screen is read once more before the key.
    The line about finished work was first saved in the list of terminals; then "forget" would have missed it there. It is read anew from where it is deleted. The helpers that a Claude starts are left out, because nothing tells reliably which ones still work.
    The eleven pages of settings had said everything at once. Now each thing has one line. A test compares the settings with what the pages show, so that none gets lost when they are moved again.
43. **A clearer, finer look.** First drawn as a page to click ([docs/design](design/README.md)), then built. The menu of shells was read from the real Windows Terminal; those of Visual Studio load its tools with its module, not its script, because Windows can forbid scripts.
    The height of the list above the agents is a setting, because the window forgets what a page keeps by itself. "Not me" is remembered by the page only and teaches nothing: a wrong press must not make the voice check worse.
    Claude Code looked different here than in Windows Terminal: xterm.js was used without its part for the graphics card, and built the picture of Claude out of letters; and nothing told Claude Code that all signs can be shown. Both were found by putting the same bytes into both. Drawing that picture ourselves was tried first and thrown away: it treats one sign, not the cause.
44. **A review of what it learns by itself.** Each fault was shown in a copy first; the tests are in `tests/test_learning.py`. The faults were of three kinds. *Learning from its own choice:* the limit for calls was made only from the calls that had passed it, so it rose. An ignored call now counts, too,
    when your message follows within ten seconds. *Learning the wrong thing:* what comes close on the way to waking up is the same call without its end, and looking for the name in your message left traces of that message. *Losing what is known:* "cannot be read just now" was taken for "nothing there yet", and two lessons
    at the same moment wrote over each other. Looked at and left as it is: another voice inside your message. The check that it is one person already refuses most of these, and leaving out the parts in a clearly different voice changed nothing (6 speakers, 2 to 9 seconds in 12).

45. **A browser in the app.** For trying out what Claude built, one had to leave the app, and Claude could not see the page at all. Looked at: driving the user's own Chrome (it holds all sign-ins, and stands outside of the app), a browser of its own to download (some 150 MB, and to be kept up to date by us), and showing websites inside the app's page (many refuse that, and that page may never get to the internet). Taken: Edge's engine, which Windows has and renews, as a second view in the window.
    The one hard part was the internet: the app's page must have none, the websites need it. A switch for only one of the two views did not work, so it is set for all and lifted for the moment in which the second engine begins; both command lines were read to see it. Claude gets no login, asks for each new website, and a mistake means no.
    The review before the first commit found, among others: an error while it was decided whether Claude may go somewhere would have let it go; "clear" missed the user's sign-ins when only Claude's page was open; a link in a terminal that is no address became a search and so went to Google.
46. **Less memory, the same look.** The app without terminals took about 600 MB, 450 of it for drawing. Measured by leaving out one part at a time: smooth edges for the whole window took about 110 MB, and a single blurred button about as much, because the browser then copies the whole window for each picture.
    So the edges are smoothed in four strips, the engine draws the frosted glass, and all is given back while nothing moves. Of 1.3 million points about 1,000 differ from before, five of them by more than 3 %. Eight strips saved more, but took longer for each picture; four are quicker than it was.
    Dropped: a smaller helper for each terminal (13 MB, 8 of them Python itself; the rest would have meant writing its locked connection anew), and Electron, which brings a whole browser along.
47. **A setup file.** To use the assistant one had to install Python and let `install.cmd` load the libraries. Now one file brings all of it. Installed over itself with a terminal open, the first try stopped half way and left a broken copy: one file of Python has no number, so it was to be replaced while it ran. So the old version is moved aside as a whole and comes back after a fault.
    It would also have failed on a new Windows, which lacks a runtime of Microsoft that is on every computer of a programmer; found by reading what each library asks for, not by a trial here. Not taken: one single `.exe` that unpacks itself at each start (slow, and virus scanners dislike it), and an MSI, which nobody here needs.
48. **Voices without a ban on commercial use, and the way to a signature.** SignPath Foundation signs open source for free. The Hindi voice without internet forbade commercial use, so it was taken out. GitHub can now build the setup file, so that anyone can see where it comes from.
49. **A ring for every graphics chip.** On a laptop with 16 GB and an Intel UHD 620 the ring made 11 pictures a second and then stood still. The app had a way to help itself, but it looked only while something moved quickly, began with a wrong average and gave up after one try. And it lowered only the sharpness, which hardly helped:
    the blades were worked out four times for each picture, once for each strip. Now six steps take away first what nobody misses, and a measured jump goes to the right one within two seconds, see [RING-PERFORMANCE.md](RING-PERFORMANCE.md). Not taken: a list of graphics chips alone (wrong for new ones, and for a laptop that is hot or busy), and a switch (nobody should have to know what their chip can do).
    The other fault, a ring that shrank in the sidebar, was never seen with sample data: it needed the line between the two lists to have been pulled once.

## Tried and dropped

| Idea | Why it was dropped |
|---|---|
| Private mode as the normal way | English words inside Telugu came out misspelled, and Claude Code's REC sign was missing. It is still there as a switch |
| A REC strip of the assistant's own, with a button "It was me, send" | Claude Code's own REC in the input box is clearer. Commit `be7cb2e`, taken back in `5cbcbd6` |
| A widget that is always there | One window is enough. It is still there as a switch, off by default |
| A looser voice check for messages under 2 seconds | Strangers score in the same range as very short messages of your own, so it would let them in |
| Judging a message together with the call before it | When you call and somebody else speaks, your call carries their message through (5 %). What is done for a word or two is different: both are compared, and the average has a limit of its own (under 2 % of the strangers after your call, as without it) |
| Kokoro as the voice on this computer | Sounds natural, but needs about a second for each second of speech on a fast laptop, has no laugh, and speaks only English |
| Parakeet for English in private mode | Much better there: 1.5 % wrong words instead of 10.7 % with Indian voices, 2 % instead of 22 % in noise. But 460 MB more to download and 770 MB more memory, for a mode that is not the normal way. Worth another look if private mode is used |
| A model that turns sentences into numbers, for the memory | Would find other words for the same thing, but must be downloaded and loaded with every prompt. The related words that Claude writes anyway do it without |
| A model that hears the mood in your voice | One more download, trained on actors and mostly on English. Claude judges the words, together with how you differ from your own usual way |
| Mango-leaf and liquid-metal designs | The pin wall was liked better |
| The wall of 3D pins, and its looks Carbon, Paper and Ultramarine | Liked for two days; then it looked old beside the glass. In git up to `ac31fef` |

## Known limits

- One or two words are hard to recognise as your voice: about half of those of half a second pass. A full sentence works better.
- A page far back in a very long conversation that is reworded loosely can get past the check for planted notes. Nearer than two million letters it cannot do that so easily. Stricter would refuse more true notes.
- Words written together without any sign between them ("alwaysallowpush"), or spelled with a sign after each letter, are not recognised as something that allows.
- The list of misheard words refuses yes, no, "not" and the usual opposites. A pair of other words that changes the sense of a sentence can still be saved; `friday heard` shows them all.
- Without group mode, somebody who speaks hardly louder than the noise of the room is not noticed in your message, and their words then count as yours.
- A very similar voice, or a good recording of yours, can pass the voice check. It is a convenience, not a lock.
- With several tabs or panes in one window, the assistant cannot tell which one is in front. In the terminals of the app it can.
- A terminal of the app ends when you sign out of Windows, and what stood on its screen is not kept.
- In the browser of the app Claude reads only the page itself, not what is shown inside it from elsewhere (frames; its pictures leave them out, too), and it has one tab. The words for paying that it does not press are English.
- The app sees that Claude Code works or asks by its title and its marks. A large change there can need a change here.
- Whether a message is for the project is a judgement, so now and then one goes to the wrong place. Each doubtful message uses a little of your Claude plan and about 1.5 seconds.
- The memory finds other words for the same thing only in talks for which Claude noted some, so not in typed ones.
- Another project gets your message only in a text window (Windows Terminal, PowerShell), not in the panel of an editor, and only after you used that window once.
- "What is still open" on a good morning is Claude's judgement from short notes.
- Sometimes a second voice is reported and it is not certain that there was one. Then nothing of that message is remembered.
- The makers of the lively voice may have ended their support for it; that is not confirmed. A copy that you have goes on working, its fingerprint is fixed, and without it the assistant speaks with the other voices.
- `edge-tts` is an unofficial way to Microsoft's voices and can stop working. The voice on this computer then takes over, in Telugu and English; in Hindi, Tamil and Kannada the assistant stays silent, with two low tones.
- When the power goes between the two moves of the folder with the libraries, or before the new version has been tried, an update does not put itself right: then unzip the program again. Names, voices and settings are elsewhere and stay.
- In the second in which an update exchanges the files, a prompt in Claude Code may show an error of the hook; the prompt itself is not lost.
- The assistant depends on Claude Code's voice input and hooks, so a large change there can need a change here.

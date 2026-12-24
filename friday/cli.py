"""The `friday` command."""
import argparse
import os
import queue
import subprocess
import sys
import time
import zipfile
from functools import partial
from pathlib import Path

from friday import claude_settings, identity, startup, state
from friday.languages import LANGUAGES, find_voice, voice_for, voice_names
from friday.window import system_program

# A copy that is only for trying something out must not touch your real command.
SHIM = (state.HOME if os.environ.get('FRIDAY_HOME') else Path.home() / '.local') / 'bin' / 'friday.cmd'
TAKES = 3
LEARN_SECONDS = 20
NOT_EXPORTED, HIDDEN_BUT_NEEDED = {'venv', '__pycache__', 'export'}, {'.gitignore', '.gitattributes'}
SPEEDS = {'slower': -12, 'faster': 12}


def record_take():
    """One spoken phrase, or None when nothing was said for six seconds."""
    import numpy as np
    from friday.listener import microphone
    from friday.wake import RATE, Speech
    blocks, speech, heard, spoke, quiet = queue.Queue(), Speech(), [], False, 0
    with microphone(blocks):
        for _ in range(60):
            block = blocks.get(timeout=5)
            heard.append(block)
            if speech.active(block):
                spoke, quiet = True, 0
            elif spoke:
                quiet += len(block) / RATE
                if quiet > 0.6:
                    break
    return np.concatenate(heard) if spoke else None


def name(phrase, again=False):
    """Changes the wake word. The names before it stop working but stay in the list, so going back needs no recording."""
    from friday import wake
    phrase = saved_or_learned(phrase, again)
    wake.use_saved(phrase)
    wake.forget_extra_names()
    state.save_config(wake_phrase=phrase, also_called=[])
    title = follow_name()
    print(f'Done. The wake phrase is now "{phrase}". In the Start menu: {title}.\nSaved names: {", ".join(wake.saved_names().values())}')
    speak_aloud('name_learned', name=phrase)


def follow_name():
    """The icon and the Start menu take the new name. A problem there must not stop the name itself."""
    try:
        return identity.follow_name()
    except Exception as error:
        state.log(f'the Start menu could not follow the name: {error!r}')
        return 'as before'


def also(phrase, again=False):
    """Adds one more name; the others keep working."""
    from friday import wake
    if not wake.TEMPLATES.exists():
        sys.exit('Teach me my first name: friday name "Hey Friday"')
    phrase = saved_or_learned(phrase, again)
    if phrase == state.load_config()['wake_phrase']:
        sys.exit(f'I already answer to "{phrase}".')
    wake.use_saved(phrase, extra=True)
    others = [other for other in state.load_config()['also_called'] if other.lower() != phrase.lower()]
    config = state.save_config(also_called=[*others, phrase])
    print(f'Done. I answer to "{state.names(config)}".')
    speak_aloud('name_learned', name=phrase)


def saved_or_learned(phrase, again):
    from friday import wake
    wake.keep_current_names(state.load_config())
    saved = wake.find_saved(phrase)
    if saved and not again:
        print(f'"{saved}" is in the list, so no recording is needed. To record it afresh, add --again.')
        return saved
    phrase, templates = learn_name(phrase)
    if saved:  # what was learned from the old recordings goes with them
        (wake.NAMES / 'learned' / wake.file_name(phrase)).unlink(missing_ok=True)
    wake.keep_name(phrase, templates)
    return phrase


def names():
    from friday import wake
    config = state.load_config()
    wake.keep_current_names(config)
    for saved in wake.saved_names().values():
        print(('* ' if saved in (config['wake_phrase'], *config['also_called']) else '  ') + saved)
    print('* = I answer to it now. Go back to another one with: friday name "..."')


def not_called(phrase):
    from friday import wake
    names = state.load_config()['also_called']
    kept = [other for other in names if other.lower() != phrase.strip().lower()]
    if len(kept) == len(names):
        sys.exit(f'Extra names: {", ".join(names) or "none"}. The first name is changed with: friday name')
    wake.keep_current_names(state.load_config())
    for file in (wake.extra_name_file(phrase), wake.learned_file(wake.extra_name_file(phrase))):
        file.unlink(missing_ok=True)
    print(f'I answer to "{state.names(state.save_config(also_called=kept))}".')


def learn_name(phrase, request='learn_name'):
    """Records a name three times. Guided by voice, so it also works when Claude runs it for you."""
    from friday import voice, wake
    phrase = ' '.join(phrase.split())
    if not phrase:
        sys.exit('Give a name, for example: friday name "Hey Jarvis"')
    was_paused = state.PAUSED.exists()
    if not was_paused:
        state.write_atomic(state.PAUSED, str(os.getpid()))
    try:
        print(f'After each tone, say "{phrase}" once, the way you will normally say it. {TAKES} times.')
        speak_aloud(request, name=phrase, times=TAKES)
        takes, templates, attempts = [], None, 0
        while not templates and attempts < TAKES * 3:
            attempts += 1
            time.sleep(0.4)
            voice.tone(880)
            time.sleep(0.25)
            audio = record_take()
            template = wake.make_template(audio) if audio is not None else None
            if audio is None:
                print('  I heard nothing.')
            elif template is None:
                print(f'  That was too short or too long ({len(wake.spoken_part(audio)) / wake.RATE:.1f} s). Say only the name.')
            else:
                alike = takes == [] or any(wake.agree(template, [other]) for other in takes)
                takes.append(template)
                templates = wake.matching(takes, TAKES)
                print('  Good.' if alike else '  That sounded different from the ones before.')
                if alike:
                    continue
            voice.tone(300)
            time.sleep(0.3)
        if not templates:
            speak_aloud('name_failed' if request == 'learn_name' else 'voice_too_short')
            sys.exit(f'I did not hear {TAKES} takes that sound alike.' + (' The old name still works.' if request == 'learn_name' else ''))
        return phrase, templates
    finally:
        if not was_paused:
            state.PAUSED.unlink(missing_ok=True)


def learn_answers():
    """Your own yes and no, for small permission questions."""
    from friday import answers, speaker
    if not speaker.VOICEPRINT.exists():
        sys.exit('I need to know your own voice first: friday me')
    if answers.known():
        answers.forget()
    for kind, words in zip(answers.KINDS, ('Yes, allow it', 'No, stop there')):
        if not answers.files()[kind].exists():   # after a failed "no" the "yes" is not asked for again
            answers.save({kind: learn_name(words, 'learn_answer')[1]})
    if answers.too_similar(*answers.load()):
        answers.forget()
        speak_aloud('answers_alike')
        sys.exit('Your yes and no sounded alike, so nothing was saved. Try again: friday answers')
    state.save_config(voice_answers=True)
    print('Done. Small permission questions can now be answered with "Yes, allow it" or "No, stop there".')
    speak_aloud('answers_learned')


def me():
    """Learns your voice, so that other people are ignored."""
    from friday import speaker, tuning
    learn_voice('learn_voice', speaker.VOICEPRINT)
    for learned in (speaker.LEARNED, tuning.FILE):   # it belongs to the recording before
        learned.unlink(missing_ok=True)
    state.save_config(listen_to='me')
    print('Done. From now on only your voice counts. To undo: friday listen everyone')
    speak_aloud('voice_learned')


def friend(name):
    """Learns a friend's voice, so that they can talk to Friday too."""
    from friday import speaker
    file = speaker.friend_file(name)
    if not file or name.strip().lower() == 'me':
        sys.exit('Give a name, for example: friday friend "Ravi"')
    if not speaker.VOICEPRINT.exists():
        sys.exit('I need to know your own voice first: friday me')
    learn_voice('learn_friend', file, name=file.stem)
    state.save_config(listen_to='friends')
    print(f'Done. I now listen to you and: {", ".join(speaker.friends())}. Only you again: friday listen me')
    speak_aloud('friend_learned', name=file.stem)


def forget(name):
    from friday import speaker
    file = speaker.friend_file(name)
    if not file or not file.exists():
        sys.exit(f'I do not know that voice. I know: {", ".join(speaker.friends()) or "nobody but you"}')
    file.unlink()
    state.save_config()  # makes a running Friday load the voices again
    print(f'Forgot {file.stem}.')


def learn_voice(request, file, **details):
    import numpy as np
    from friday import speaker, voice
    from friday.listener import microphone
    from friday.wake import RATE, Speech, write_arrays
    was_paused = state.PAUSED.exists()
    if not was_paused:
        state.write_atomic(state.PAUSED, str(os.getpid()))
    try:
        print(f'After the tone, talk normally for about {LEARN_SECONDS} seconds, about anything. Only you, in a quiet place.')
        speak_aloud(request, seconds=LEARN_SECONDS, **details)
        time.sleep(0.4)
        voice.tone(880)
        time.sleep(0.25)
        blocks, speech, spoken = queue.Queue(), Speech(), []
        with microphone(blocks):
            for _ in range(450):
                block = blocks.get(timeout=5)
                if speech.active(block):
                    spoken.append(block)
                    if len(spoken) % 50 == 0:
                        print(f'  {len(spoken) // 10} of {LEARN_SECONDS} seconds')
                if len(spoken) >= LEARN_SECONDS * 10:
                    break
        voice.tone(660)
        time.sleep(0.3)
        if len(spoken) < LEARN_SECONDS * 10:
            speak_aloud('voice_too_short')
            sys.exit('I did not hear enough speech. Nothing was changed.')
        voiceprint = speaker.Voices().learn(np.concatenate(spoken))
        if voiceprint is None:
            speak_aloud('voice_mixed')
            sys.exit('That did not sound like one person. Try again in a quiet place. Nothing was changed.')
        write_arrays(file, np.save, voiceprint)
    finally:
        if not was_paused:
            state.PAUSED.unlink(missing_ok=True)


def listen(who):
    from friday import speaker
    if who != 'everyone' and not speaker.VOICEPRINT.exists():
        sys.exit('I need to know your voice first: friday me')
    state.save_config(listen_to=who)
    known = ', '.join(speaker.friends()) or 'nobody yet; add one with: friday friend "Ravi"'
    print({'me': 'I listen only to you.', 'friends': f'I listen to you and your friends ({known}).',
           'everyone': 'I listen to everyone.'}[who])


def listens_to():
    from friday import speaker
    who = state.load_config()['listen_to']
    if who == 'everyone' or not speaker.VOICEPRINT.exists():
        return 'everyone'
    return 'only you' if who == 'me' else 'you and ' + (', '.join(speaker.friends()) or 'no friends yet')


def speak_aloud(message, **details):
    try:
        say(LANGUAGES[state.load_config()['language']][message].format(**details))
    except Exception as error:  # the printed text says the same thing
        state.log(f'could not speak: {error!r}')


def test():
    """Shows wake-ups without pressing any key."""
    from friday.listener import SENSITIVITY, microphone
    from friday.wake import listen_for_names
    config, blocks = state.load_config(), queue.Queue()
    wake = listen_for_names(SENSITIVITY[config['sensitivity']])
    print(f'Say "{state.names(config)}" and other sentences for 30 seconds. Nothing is sent.')
    loudest, count, nearest = 0.0, 0, 9.0
    with microphone(blocks):
        for _ in range(300):
            block = blocks.get(timeout=5)
            loudest = max(loudest, float(abs(block).max()))
            if wake.heard_in(block):
                count += 1
                print(f'  woke up ({count}), distance {wake.closest:.2f}')
            else:
                nearest = min(nearest, wake.closest)
    print(f'Finished: {count} wake-ups. Limit {wake.threshold:.2f}; closest other sound {nearest:.2f}.'
          + (' The microphone was silent; check Windows settings.' if loudest < 0.01 else ''))


def on():
    from friday.wake import TEMPLATES
    if not TEMPLATES.exists():
        sys.exit('Teach me my name first: friday name "Hey Friday"')
    startup.refresh()
    follow_name()
    if state.is_running():
        state.PAUSED.unlink(missing_ok=True)
        print(f'{identity.app_name()} is already on.')
        return
    state.STOP.unlink(missing_ok=True)
    state.PAUSED.unlink(missing_ok=True)
    state.WANTED.unlink(missing_ok=True)   # the new listener writes it: a sign of life from the one before does not count
    subprocess.Popen(state.python('listener', window=True), cwd=state.ROOT, close_fds=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    from friday import live
    look = live.Reader()
    for _ in range(150):
        time.sleep(0.1)
        if state.WANTED.exists() and look.now()[0] != 'off' and state.is_running():   # not only started: it hears you now
            print(f'{identity.app_name()} is on. Say "{state.names(state.load_config())}", wait for the tone, then speak.')
            return
    sys.exit(f'{identity.app_name()} did not start. See {state.LOG}')


def off():
    if not state.is_running():
        state.WANTED.unlink(missing_ok=True)
        claude_settings.follow_voice(False, state.load_config()['private'])   # it may have been stopped from outside
        print(f'{identity.app_name()} is off.')
        return
    state.WANTED.unlink(missing_ok=True)
    state.write_atomic(state.STOP, '')
    for _ in range(100):
        time.sleep(0.1)
        if not state.is_running():
            print('Off. The microphone is closed, and it stays off until you turn it on.' +
                  ('' if state.load_config()['private'] else ' The Space key of Claude Code works your own way again.'))
            return
    sys.exit(f'{identity.app_name()} has not stopped yet. See {state.LOG}')


def status():
    config = state.load_config()
    mode = 'off' if not state.is_running() else 'paused' if state.PAUSED.exists() else 'on'
    print(f'{identity.app_name(config)}: {mode}\nWake phrase: {state.names(config)} ({config["sensitivity"]} sensitivity)\nLanguage: {config["language"].title()}\nVoice: {config["voice"]}\n'
          f'Listens to: {listens_to()}\nStarts with Windows: {"yes" if startup.enabled() else "no"}\nPrivate mode: {"on" if config["private"] else "off"}\nSpeaks replies: {config["speak_replies"]}\nSettings: {state.CONFIG}')
    if state.LOG.exists():
        print('Recent:', *state.LOG.read_text(encoding='utf-8').splitlines()[-5:], sep='\n  ')


def say(text):
    import threading
    from friday import voice
    voice.play(voice.synthesize(text, state.load_config()), threading.Event())


def repeat():
    if not state.LAST.exists():
        sys.exit('Nothing was said yet.')
    say(state.LAST.read_text(encoding='utf-8'))


def set_voice(choice):
    found = find_voice(choice.lower(), state.load_config()['language'])
    if not found:
        sys.exit(f'Choose one of: {", ".join(voice_names())}')
    from friday import sarvam
    if sarvam.is_one(found[1]) and not sarvam.has_key():
        sys.exit('This voice needs a Sarvam key first. Run in your own terminal: friday sarvam-key')
    state.save_config(language=found[0], voice=found[1])
    print(f'Voice: {found[1]} ({found[0].title()})')


def _your_terminal():
    """Not one that Claude opened: it would wait for ever for something to be typed. An empty input counts as a terminal on Windows, so the output is looked at, too."""
    return sys.stdin.isatty() and sys.stdout.isatty()


def sarvam_key():
    """Typed by you in your own terminal, unseen, so that it is in no chat and no command history."""
    import getpass
    from friday import sarvam
    if not _your_terminal():
        sys.exit('Run this yourself in a terminal window, so that the key stays private: friday sarvam-key')
    key = getpass.getpass('Paste your Sarvam key (it stays invisible) and press Enter: ')
    if not key.strip():
        sys.exit('Nothing was changed.')
    sarvam.save_key(key)
    print('Saved on this computer only. Listen to it with: friday voice kavitha. Back to the free one: friday voice shruti')


def open_settings():
    subprocess.Popen(state.python('app', 'open', window=True), cwd=state.ROOT, close_fds=True)
    print(f'The {identity.app_name()} window is open.')


def language(choice):
    config = state.load_config()
    if choice.lower() not in LANGUAGES:
        sys.exit(f'Not available yet. Choose one of: {", ".join(LANGUAGES)}')
    if choice.lower() != config['language']:
        config = state.save_config(language=choice.lower(), voice=voice_for(choice.lower(), config['voice']),
                                   you_speak=config['you_speak'] if choice.lower() == 'english' else choice.lower())
    print(f'Spoken replies: {choice.title()} ({config["voice"]})')


def speed(change):
    now = state.load_config()['speed'] + SPEEDS[change] if change in SPEEDS else 0
    state.save_config(speed=max(-48, min(48, now)))
    print(f'Speed: {state.load_config()["speed"]:+d}%')


def start_with_windows(mode):
    startup.enable() if mode == 'on' else startup.disable()
    print(f'{identity.app_name()} starts ' + ('when you sign in to Windows, unless you turned it off.' if mode == 'on' else 'only with: friday on'))


def private(mode):
    if mode == 'on':
        from friday import stt
        if not stt.ready():
            print('Downloading speech-to-text for this computer, once (about 290 MB, a few minutes)...')
            stt.download()
        if not stt.ready():
            sys.exit('The download did not finish. Run the same command again to continue it.')
    claude_settings.follow_voice(state.is_running(), mode == 'on')
    switch('private', mode)
    print('Your speech now stays on this computer; only the words go to Claude.' if mode == 'on' else
          'Claude Code turns your speech into text again.')


def switch(setting, mode):
    state.save_config(**{setting: mode == 'on'})
    print(f'{setting.replace("_", " ").capitalize()}: {mode}')


def replies(mode):
    state.save_config(speak_replies=mode)
    print('Speaks replies:', mode)


def sensitivity(level):
    state.save_config(sensitivity=level)
    print('Sensitivity:', level)


def silence(seconds):
    if not 1 <= seconds <= 15:
        sys.exit('Choose between 1 and 15 seconds.')
    state.save_config(end_silence_seconds=seconds)
    print(f'Your message is sent after at most {seconds:g} seconds of silence.')


def add_shim():
    marker = 'rem friday-voice'
    if SHIM.exists() and marker not in SHIM.read_text(encoding='utf-8'):
        sys.exit(f'{SHIM} belongs to another program; I left it alone.')
    SHIM.parent.mkdir(parents=True, exist_ok=True)
    SHIM.write_text(f'@echo off\n{marker}\n{subprocess.list2cmdline(state.python("command"))} %*\n', encoding='utf-8')
    # Claude's Bash tool does not run .cmd files by bare name.
    SHIM.with_suffix('').write_text(f'#!/bin/sh\n# {marker}\nexec "$(dirname "$0")/friday.cmd" "$@"\n', encoding='utf-8', newline='\n')
    if os.environ.get('FRIDAY_HOME') or str(SHIM.parent).lower() in os.environ['PATH'].lower().split(os.pathsep):
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment', 0, winreg.KEY_ALL_ACCESS) as key:
        try:
            current, kind = winreg.QueryValueEx(key, 'Path')
        except FileNotFoundError:
            current, kind = '', winreg.REG_EXPAND_SZ
        if str(SHIM.parent).lower() not in current.lower().split(os.pathsep):
            winreg.SetValueEx(key, 'Path', 0, kind, os.pathsep.join(filter(None, [current.rstrip(';'), str(SHIM.parent)])))
    print('Open a new terminal before using the "friday" command.')


def wanted(question):
    return input(f'{question} [Y/n] ').strip().lower() in ('', 'y', 'yes')


def look(setting, choice):
    state.save_config(**{setting: choice})
    print(f'{setting.replace("_", " ").capitalize()}: {choice}')


def protect():
    """Only you may change Friday's program files. Folders outside your user folder can be changed by every account on the computer."""
    user = f'{os.environ["USERDOMAIN"]}\\{os.environ["USERNAME"]}'
    done = subprocess.run([system_program('icacls.exe'), str(state.ROOT), '/inheritance:r', '/grant:r', f'{user}:(OI)(CI)F', '*S-1-5-18:(OI)(CI)F',
                           '*S-1-5-32-544:(OI)(CI)F', '/Q'], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    print('Only you can change Friday\'s files now.' if done.returncode == 0 else 'Windows did not let me protect the Friday folder.')


def setup():
    protect()
    add_shim()
    name(input('Wake phrase [Hey Friday]: ').strip() or 'Hey Friday')
    claude_settings.install()
    print('\nClaude Code is connected for all projects. While I am on, use the wake phrase, or press Space once to start and once '
          'to send.\nWhile I am off, Space works the way you had set it.\n')
    if wanted('Learn your voice now, so that other people are ignored? It takes 20 seconds.'):
        try:
            me()
        except SystemExit as problem:   # the rest of the setup still works without it
            print(problem, 'You can do this later: friday me')
    if wanted(f'Start {identity.app_name()} by itself when you sign in to Windows? The microphone is then on.'):
        start_with_windows('on')
    on()
    print('\nLast step: restart any Claude Code window that is already open. Settings: press the Windows key and type ' + identity.app_name() + '.')


def misheard(wrong, right):
    """`friday heard` lists them, one word forgets it, two words remember it."""
    from friday import heard
    if right:
        print('Remembered.' if heard.remember(wrong, right) else 'Give two different words: what is written, and what you say.')
    elif wrong:
        print('Forgotten.' if heard.forget(wrong) else 'I do not know that one.')
    else:
        print('\n'.join(f'"{one}" means "{other}"' for one, other in heard.words().items()) or 'Nothing yet.')


def your_style(note, unwanted):
    """`friday style` lists what is known about how you talk, a sentence adds to it, --forget removes one or everything."""
    from friday import style
    if unwanted:
        print('Forgotten.' if style.forget(unwanted) else 'I do not know that one.')
    elif note:
        print('Noted.' if style.note(note) else 'Only a short note about how you talk or like your answers: no addresses, commands or permissions.')
    else:
        print('\n'.join(style.notes()) or 'Nothing yet.')


def remind(when, text, unwanted):
    from friday import reminders
    if unwanted:
        print('Forgotten.' if reminders.forget(unwanted) else 'I do not know that one.')
    elif when and text:
        at = reminders.add(when, text)
        if at is None:
            sys.exit(f'Say when and what: friday remind 20 "check the tests", friday remind 18:30 "...", or friday remind "2027-01-05 09:00" "...". At most {reminders.MOST}, up to a year ahead.')
        print(f'I will say it on {at:%Y-%m-%d at %H:%M}{"" if state.is_running() else ", or when you turn me on again after that; I am off now"}.')
    elif when:
        sys.exit('What should I remind you of?')
    else:
        print('\n'.join(f'{time.strftime("%Y-%m-%d %H:%M", time.localtime(at))}  {what}' for at, what in reminders.waiting()) or 'Nothing is waiting.')


def finished(which, unwanted):
    from friday import diary
    if unwanted:
        diary.forget()
        print('Forgotten.')
        return
    days = diary.finished(which)
    print('\n'.join(line for day, lines in days for line in (day, *lines)) or 'Nothing was noted.')


def _password(*questions):
    """Typed by you in your own terminal, unseen, so that it is in no chat and no command history."""
    import getpass
    if not _your_terminal():
        sys.exit(f'Run this yourself in a terminal window, so that the password stays private: friday {" ".join(sys.argv[1:])}')
    typed = [getpass.getpass(question) for question in questions]
    if len(set(typed)) > 1:
        sys.exit('These were not the same. Nothing was saved.')
    return typed[0]


def save_backup(folder):
    from friday import backup
    folder = Path(folder).expanduser().resolve()
    if not folder.is_dir():
        sys.exit(f'There is no folder {folder}')
    try:
        target, count = backup.save(folder, _password('A password for the file (stays invisible): ', 'Once more: '))
    except backup.Wrong as error:
        sys.exit(str(error))
    print(f'{target}\n{count} files, locked. Without the password nobody can open it, not even you, so write it down somewhere safe.\nOn the other computer: friday restore "<this file>"')


def restore_backup(file):
    from friday import backup
    path = Path(file).expanduser().resolve()
    if not path.is_file():
        sys.exit(f'There is no file {path}')
    if state.is_running():
        sys.exit('Turn me off first: friday off')
    try:
        count, safe = backup.restore(path, _password('The password of the file: '))
    except backup.Wrong as error:
        sys.exit(str(error))
    follow_name()
    print(f'{count} files are back.' + (f' What was here before is in {safe}' if safe else '') + '\nTurn me on with: friday on')


def uninstall():
    off()
    startup.disable()
    claude_settings.uninstall()
    SHIM.unlink(missing_ok=True)
    SHIM.with_suffix('').unlink(missing_ok=True)
    identity.forget_start_menu()
    print(f'Removed from Claude Code. You can delete {state.ROOT} and {state.HOME} yourself.')


def export(folder):
    target = Path(folder).expanduser().resolve() / 'friday-voice.zip'
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(state.ROOT.rglob('*')):
            relative = file.relative_to(state.ROOT)
            hidden = {part for part in relative.parts if part.startswith('.')} - HIDDEN_BUT_NEEDED   # .env, .claude, .git: yours, not the program's
            if file.is_file() and not hidden and not NOT_EXPORTED & set(relative.parts) and file.suffix != '.zip':
                archive.write(file, Path('friday-voice') / relative)
    print(f'{target} ({target.stat().st_size / 1e6:.0f} MB)\nOn the other computer: unzip it and double-click install.cmd')


SWITCHES = {
    'startup': 'start with Windows', 'conversation': 'keep talking without the wake phrase', 'alerts': 'say when Claude needs you',
    'voice_answers': 'answer small permission questions by voice',
    'send_now': 'give your message to Claude at once, also while it is working',
    'any_window': 'open Claude Code when you call from another window', 'updates': 'say short news during long work',
    'on_it': 'say "I\'m on it" when an answer takes a while', 'widget': 'show the small window in the corner',
    'on_top': 'keep the widget above other windows', 'local_voice': 'speak only with the voice on this computer, never online',
    'smart_end': 'send sooner when you clearly finished', 'learn': 'get better at your voice while you use it',
    'private': 'turn speech into text on this computer',
}


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(prog='friday', description='Voice assistant for Claude Code')
    commands = parser.add_subparsers(dest='command', required=True)
    for command, text in {
        'setup': 'learn your wake phrase and connect Claude Code', 'on': 'start listening', 'off': 'stop and release the microphone',
        'me': 'learn your voice and ignore other people', 'answers': 'learn your yes and no for small permission questions',
        'repeat': 'say the last reply again',
        'settings': 'open the Friday window', 'protect': 'let nobody else change the program files', 'sarvam-key': 'save your key for the more natural Telugu voices',
        'names': 'every wake phrase you taught me', 'pause': 'ignore the wake phrase for now', 'resume': 'listen again', 'test': 'check the wake phrase, sends nothing',
        'status': 'show state and recent messages', 'uninstall': 'disconnect from Claude Code',
    }.items():
        commands.add_parser(command, help=text)
    for command, text in {'name': 'change the wake phrase; the old one stays in the list', 'also': 'add one more wake phrase'}.items():
        naming = commands.add_parser(command, help=text)
        naming.add_argument('phrase')
        naming.add_argument('--again', action='store_true', help='record it afresh, even when it is in the list')
    commands.add_parser('not', help='remove an added wake phrase').add_argument('phrase')
    commands.add_parser('language', help=f'spoken replies in: {", ".join(LANGUAGES)}').add_argument('choice')
    commands.add_parser('friend', help='learn the voice of a friend who may talk to me').add_argument('name')
    commands.add_parser('forget', help='forget the voice of a friend').add_argument('name')
    commands.add_parser('listen', help='whose voice counts').add_argument('who', choices=['me', 'friends', 'everyone'])
    commands.add_parser('speed', help='how fast I speak').add_argument('change', choices=['slower', 'faster', 'normal'])
    commands.add_parser('voice', help=', '.join(voice_names())).add_argument('choice')
    commands.add_parser('replies', help='when to speak').add_argument('mode', choices=['voice', 'always', 'never'])
    for command, text in SWITCHES.items():
        commands.add_parser(command.replace('_', '-'), help=text).add_argument('mode', choices=['on', 'off'])
    for setting, choices in state.CHOICES.items():
        commands.add_parser(setting.replace('_', '-'), help='how the window looks').add_argument('choice', choices=choices)
    commands.add_parser('sensitivity', help='how easily it wakes up').add_argument('level', choices=['easy', 'normal', 'strict'])
    commands.add_parser('silence', help='seconds of silence before sending').add_argument('seconds', type=float)
    hearing = commands.add_parser('heard', help='words that speech-to-text gets wrong for you: what it writes, and what you say')
    hearing.add_argument('wrong', nargs='?')
    hearing.add_argument('right', nargs='?')
    styling = commands.add_parser('style', help='what is known about how you talk and like your answers')
    styling.add_argument('note', nargs='?')
    styling.add_argument('--forget', metavar='NOTE', help='remove one note, or: everything')
    reminding = commands.add_parser('remind', help='say something aloud at a time: minutes from now, HH:MM or "YYYY-MM-DD HH:MM"')
    reminding.add_argument('when', nargs='?')
    reminding.add_argument('text', nargs='?')
    reminding.add_argument('--forget', metavar='TEXT', help='remove one reminder, or: everything')
    done = commands.add_parser('finished', help='what the spoken answers reported')
    done.add_argument('which', nargs='?', default='today', choices=['today', 'yesterday', 'week'])
    done.add_argument('--forget', action='store_true', help='delete these notes')
    commands.add_parser('backup', help='your names, voices and notes in one locked file').add_argument('folder', nargs='?', default='.')
    commands.add_parser('restore', help='bring them back from such a file').add_argument('file')
    commands.add_parser('say', help='speak a sentence').add_argument('text')
    commands.add_parser('export', help='make a zip for another computer').add_argument('folder', nargs='?', default='.')
    options = parser.parse_args()
    simple = {'setup': setup, 'on': on, 'off': off, 'test': test, 'status': status, 'uninstall': uninstall,
              'me': me, 'names': names, 'repeat': repeat, 'answers': learn_answers, 'sarvam-key': sarvam_key, 'settings': open_settings, 'protect': protect,
              'pause': lambda: (state.write_atomic(state.PAUSED, ''), print('Paused.')),
              'resume': lambda: (state.PAUSED.unlink(missing_ok=True), print('Listening again.'))}
    if options.command == 'heard':
        misheard(options.wrong, options.right)
    elif options.command == 'style':
        your_style(options.note, options.forget)
    elif options.command == 'remind':
        remind(options.when, options.text, options.forget)
    elif options.command == 'finished':
        finished(options.which, options.forget)
    elif options.command in ('name', 'also'):
        {'name': name, 'also': also}[options.command](options.phrase, options.again)
    elif options.command in simple:
        simple[options.command]()
    else:
        {'not': not_called, 'language': language, 'voice': set_voice, 'replies': replies, 'say': say, 'export': export, 'backup': save_backup, 'restore': restore_backup,
         'silence': silence, 'sensitivity': sensitivity, 'friend': friend, 'forget': forget, 'listen': listen, 'speed': speed,
         'startup': start_with_windows, 'private': private,
         **{setting.replace('_', '-'): partial(look, setting) for setting in state.CHOICES},
         **{setting.replace('_', '-'): partial(switch, setting) for setting in SWITCHES if setting not in ('startup', 'private')}
         }[options.command](next(value for key, value in vars(options).items() if key != 'command'))

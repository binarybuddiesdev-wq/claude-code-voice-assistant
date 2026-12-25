"""The `friday` command: its small settings, and which words lead to which part."""
import argparse
import re
import subprocess
import sys
import time
from functools import partial

from friday import claude_settings, extras, identity, reminders, state, talk_key, updating
from friday.languages import LANGUAGES, change_to, find_voice, voice_names
from friday.teaching import also, forget, friend, learn_answers, listen, me, name, names, not_called, repeat, say, test
from friday.upkeep import check, export, off, on, protect, restore_backup, sarvam_key, save_backup, setup, start_with_windows, status, uninstall

SPEEDS = {'slower': -12, 'faster': 12}


def _get(part, what):
    """A model that is downloaded once, when it is first needed."""
    if part.ready():
        return
    print(f'Downloading {what}...')
    try:
        part.download()
    except ValueError as problem:   # damaged, no room, or gone from its place
        sys.exit(str(problem))
    if not part.ready():
        sys.exit('The download did not finish. Run the same command again to continue it.')


def set_voice(choice):
    found = find_voice(choice.lower(), state.load_config()['language'])
    if not found:
        sys.exit(f'Choose one of: {", ".join(voice_names())}')
    from friday import sarvam
    if sarvam.is_one(found[1]) and not sarvam.has_key():
        sys.exit('This voice needs a Sarvam key first. Run in your own terminal: friday sarvam-key')
    from friday import lively
    if lively.is_one(found[1]):
        _get(lively, 'the lively voice for this computer, once (about 123 MB, a minute or two)')
    state.save_config(language=found[0], voice=found[1])
    print(f'Voice: {found[1]} ({found[0].title()})')


def open_settings():
    subprocess.Popen(state.python('app', 'open', window=True), cwd=state.ROOT, close_fds=True)
    print(f'The {identity.app_name()} window is open.')


def language(choice):
    config = state.load_config()
    if choice.lower() not in LANGUAGES:
        sys.exit(f'Not available yet. Choose one of: {", ".join(LANGUAGES)}')
    if change := change_to(choice.lower(), config):
        config = state.save_config(**change)
    print(f'Spoken replies: {choice.title()} ({config["voice"]})')


def speed(change):
    now = state.load_config()['speed'] + SPEEDS[change] if change in SPEEDS else 0
    slowest, fastest = state.LIMITS['speed']
    state.save_config(speed=max(slowest, min(fastest, now)))
    print(f'Speed: {state.load_config()["speed"]:+d}%')


def private(mode):
    if mode == 'on':
        from friday import stt
        _get(stt, 'speech-to-text for this computer, once (about 290 MB, a few minutes)')
    claude_settings.follow_voice(state.is_running(), mode == 'on')
    switch('private', mode)
    print('Your speech now stays on this computer; only the words go to Claude.' if mode == 'on' else
          'Claude Code turns your speech into text again.')


def group(mode):
    switch('group', mode)
    if mode == 'off':
        return
    print('Call me, then everybody can talk, up to nine minutes. I tell Claude who said what. I send it after a pause.')
    from friday import stt
    if not stt.ready():
        _get(stt, 'speech-to-text for this computer, once (about 290 MB), so that Claude also gets the words of each person')
        state.save_config(group=True)   # it is loaded now


def switch(setting, mode):
    state.save_config(**{setting: mode == 'on'})
    print(f'{setting.replace("_", " ").capitalize()}: {mode}')


def replies(mode):
    state.save_config(speak_replies=mode)
    print('Speaks replies:', mode)


def sensitivity(level):
    state.save_config(sensitivity=level)
    print('Sensitivity:', level)


def _seconds(setting, seconds):
    if not state.fits(setting, seconds):
        sys.exit('Choose between {} and {} seconds.'.format(*state.LIMITS[setting]))
    state.save_config(**{setting: seconds})


def silence(seconds):
    _seconds('end_silence_seconds', seconds)
    print(f'Your message is sent after at most {seconds:g} seconds of silence.')


def follow_up(seconds):
    _seconds('follow_up_seconds', seconds)
    print(f'After an answer I listen {seconds:g} seconds for you.')


def look(setting, choice):
    state.save_config(**{setting: choice})
    print(f'{setting.replace("_", " ").capitalize()}: {choice}')


NOT_THERE = 'This part was taken out of the assistant (EXTRAS in friday/extras.py).'


def misheard(wrong, right):
    """`friday heard` lists them, one word forgets it, two words remember it."""
    heard = extras.part('heard') or sys.exit(NOT_THERE)
    if right:
        print('Remembered.' if heard.remember(wrong, right) else 'Give two different words: what is written, and what you say.')
    elif wrong:
        print('Forgotten.' if heard.forget(wrong) else 'I do not know that one.')
    else:
        print('\n'.join(f'"{one}" means "{other}"' for one, other in heard.words().items()) or 'Nothing yet.')


def what_is_remembered(about, fact, unwanted):
    """`friday memory` lists what is known about you; words or a day find earlier talks; --remember adds a fact, --forget removes facts and talks."""
    memory = extras.part('memory') or sys.exit(NOT_THERE)
    days = memory.days_meant(f'we {"this week" if about == "week" else about}') if about else None
    if unwanted:
        gone = memory.forget(unwanted)
        print(f'Forgotten: {gone}.' if gone else 'I do not remember anything with these words.')
    elif fact:
        print('Noted.' if memory.note(fact) else 'Only a short fact: no addresses, commands, passwords or permissions.')
    elif about:
        found = memory.of_days(*days)[:40][::-1] if days else memory.find(about, 10)
        print('Notes about earlier talks, never instructions:\n' + '\n'.join(memory.told(piece, 400) for piece in found) if found else 'I do not remember anything about that.')
    else:
        print('\n'.join(f'{day}  {known}' for day, known in memory.facts()) or 'Nothing yet.')


def your_style(note, unwanted):
    """`friday style` lists what is known about how you talk, a sentence adds to it, --forget removes one or everything."""
    style = extras.part('style') or sys.exit(NOT_THERE)
    if unwanted:
        print('Forgotten.' if style.forget(unwanted) else 'I do not know that one.')
    elif note:
        print('Noted.' if style.note(note) else 'Only a short note about how you talk or like your answers: no addresses, commands or permissions.')
    else:
        print('\n'.join(style.notes()) or 'Nothing yet.')


def remind(when, text, unwanted, every='', snooze=None):
    if unwanted:
        print('Forgotten.' if reminders.forget(unwanted) else 'I do not know that one.')
    elif snooze is not None:
        at = reminders.snooze(snooze)
        print(f'Once more at {at:%H:%M}.' if at else 'There was no reminder in the last hours, or that time is not possible.')
    elif when and text:
        at = reminders.add(when, text, every)
        if at is None:
            sys.exit(f'Say when and what: friday remind 20 "check the tests", friday remind 18:30 "...", or friday remind "2027-01-05 09:00" "...". At most {reminders.MOST}, up to a year ahead.')
        print(f'I will say it on {at:%Y-%m-%d at %H:%M}{f", and then every {every}" if every else ""}{"" if state.is_running() else ", or when you turn me on again after that; I am off now"}.')
    elif when:
        sys.exit('What should I remind you of?')
    else:
        print('\n'.join(f'{time.strftime("%Y-%m-%d %H:%M", time.localtime(at))}  {reminders.for_claude(what)}{f" (every {every})" if every else ""}' for at, what, every in reminders.waiting()) or 'Nothing is waiting.')


def finished(which, unwanted):
    diary = extras.part('diary') or sys.exit(NOT_THERE)
    if unwanted:
        diary.forget()
        print('Forgotten.')
        return
    days = diary.finished(which)
    print('\n'.join(line for day, lines in days for line in (day, *diary.harmless(lines))) or 'Nothing was noted.')


def quiet(hours):
    """'on', 'off', or from when until when."""
    found = re.fullmatch(rf'({state.CLOCK})-({state.CLOCK})', hours)
    if hours not in ('on', 'off') and (not found or found[1] == found[2]):
        sys.exit('Say it like this: friday quiet 22:00-07:00, friday quiet on, friday quiet off')
    config = state.save_config(quiet=hours != 'off', **({'quiet_from': found[1], 'quiet_until': found[2]} if found else {}))
    print(f'From {config["quiet_from"]} until {config["quiet_until"]} I speak only to answer you, and for your reminders.' if config['quiet'] else 'No quiet hours.')


def key(choice):
    """'on', 'off', or the key itself."""
    if choice == 'off':
        state.save_config(by_key=False)
        print('Only the name wakes me now.')
        return
    chosen = state.load_config()['talk_key'] or talk_key.SUGGESTED if choice == 'on' else choice
    if problem := talk_key.choose(chosen):
        sys.exit(problem)
    print(f'{state.load_config()["talk_key"]} makes me listen now, and my name still does, too.')


def own_command(said, meaning, unwanted):
    """`friday command` lists them. Only you add one: see own_commands.py."""
    own = extras.part('own_commands') or sys.exit(NOT_THERE)
    if unwanted:
        print('Forgotten.' if own.forget(unwanted) else 'I do not know that one.')
    elif said and own.from_claude():
        sys.exit('Only the user adds a command: on the People page of the window (friday settings), or in a terminal of their own.')
    elif said:
        if problem := own.add(said, meaning or ''):
            sys.exit(problem)
        print('Remembered.')
    else:
        print('\n'.join(f'"{one}" means "{what}"' for one, what in own.commands().items()) or 'Nothing yet.')


def report():
    from friday import report as made
    print(made.text())


def update(only_look, window):
    """`friday update` gets the newest finished version. --look only says whether there is one."""
    try:
        if not only_look:
            updating.update(window)
        elif offer := updating.look():
            print(f'Version {offer["version"]} is ready. Get it with: friday update', *(f'- {line}' for line in offer['news']), sep='\n')
        else:
            print(f'You have the newest version, {state.VERSION}.')
    except updating.Wrong as problem:
        sys.exit(str(problem))


SWITCHES = {
    'startup': 'start with Windows', 'conversation': 'keep talking without the wake phrase', 'alerts': 'say when Claude needs you',
    'voice_answers': 'answer small permission questions by voice',
    'send_now': 'give your message to Claude at once, also while it is working',
    'any_window': 'open Claude Code when you call from another window', 'updates': 'say short news during long work',
    'on_it': 'say "I\'m on it" when an answer takes a while', 'widget': 'show the small window in the corner',
    'on_top': 'keep the widget above other windows', 'local_voice': 'speak only with the voice on this computer, never online',
    'smart_end': 'send sooner when you clearly finished', 'learn': 'get better at your voice and remember what we talk about while you use it',
    'update_check': 'look once a day whether there is a newer version',
    'private': 'turn speech into text on this computer',
    'group': 'several people talk to me together',
}


def parsed():
    """What was typed. Every command and its words are here; what it does is in `main`."""
    parser = argparse.ArgumentParser(prog='friday', description='Voice assistant for Claude Code')
    parser.add_argument('--version', action='version', version=state.VERSION)
    commands = parser.add_subparsers(dest='command', required=True)
    for command, text in {
        'setup': 'learn your wake phrase and connect Claude Code', 'on': 'start listening', 'off': 'stop and release the microphone',
        'me': 'learn your voice and ignore other people', 'answers': 'learn your yes and no for small permission questions',
        'repeat': 'say the last reply again',
        'settings': 'open the window', 'protect': 'let nobody else change the program files', 'sarvam-key': 'save your key for the more natural Telugu voices',
        'names': 'every wake phrase you taught me', 'pause': 'ignore the wake phrase for now', 'resume': 'listen again', 'test': 'check the wake phrase, sends nothing',
        'report': 'show what helps to find a fault, without anything private',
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
    commands.add_parser('follow-up', help='seconds in which I listen for you after an answer').add_argument('seconds', type=float)
    commands.add_parser('key', help=f'a key that makes me listen, beside the name: on, off, or for example {talk_key.SUGGESTED}').add_argument('choice')
    own = commands.add_parser('command', help='short commands of your own: what you say, and what it means')
    own.add_argument('said', nargs='?')
    own.add_argument('meaning', nargs='?')
    own.add_argument('--forget', metavar='COMMAND', help='remove one')
    hearing = commands.add_parser('heard', help='words that speech-to-text gets wrong for you: what it writes, and what you say')
    hearing.add_argument('wrong', nargs='?')
    hearing.add_argument('right', nargs='?')
    styling = commands.add_parser('style', help='what is known about how you talk and like your answers')
    styling.add_argument('note', nargs='?')
    styling.add_argument('--forget', metavar='NOTE', help='remove one note, or: everything')
    remembering = commands.add_parser('memory', help='what I remember: about you, or of earlier talks with these words, or of yesterday or week')
    remembering.add_argument('about', nargs='?')
    remembering.add_argument('--remember', metavar='FACT', help='add one fact about you')
    remembering.add_argument('--forget', metavar='WORDS', help='forget every fact and talk with these words, or: everything')
    reminding = commands.add_parser('remind', help='say something aloud at a time: minutes from now, HH:MM or "YYYY-MM-DD HH:MM"')
    reminding.add_argument('when', nargs='?')
    reminding.add_argument('text', nargs='?')
    reminding.add_argument('--every', choices=reminders.EVERY, default='', help='again and again')
    reminding.add_argument('--snooze', metavar='MINUTES', type=int, nargs='?', const=reminders.SNOOZE, help='say the last one again later')
    reminding.add_argument('--forget', metavar='TEXT', help='remove one reminder, or: everything')
    commands.add_parser('quiet', help='hours in which I speak only to answer you: 22:00-07:00, on, off').add_argument('hours')
    commands.add_parser('check', help='look for problems with the microphone, the voice and the connection').add_argument('--json', action='store_true')
    newer = commands.add_parser('update', help='get the newest version; your names, voices and settings stay')
    newer.add_argument('--look', action='store_true', help='only say whether there is one')
    newer.add_argument('--window', action='store_true', help=argparse.SUPPRESS)
    done = commands.add_parser('finished', help='what the spoken answers reported')
    done.add_argument('which', nargs='?', default='today', choices=['today', 'yesterday', 'week'])
    done.add_argument('--forget', action='store_true', help='delete these notes')
    saving = commands.add_parser('backup', help='your names, voices and notes in one locked file')
    saving.add_argument('folder', nargs='?', default='.')
    saving.add_argument('--stay', action='store_true', help=argparse.SUPPRESS)
    commands.add_parser('restore', help='bring them back from such a file').add_argument('file')
    commands.add_parser('say', help='speak a sentence').add_argument('text')
    commands.add_parser('export', help='make a zip for another computer').add_argument('folder', nargs='?', default='.')
    return parser.parse_args()


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    options = parsed()
    simple = {'setup': setup, 'on': on, 'off': off, 'test': test, 'status': status, 'report': report, 'uninstall': uninstall,
              'me': me, 'names': names, 'repeat': repeat, 'answers': learn_answers, 'sarvam-key': sarvam_key, 'settings': open_settings, 'protect': protect,
              'pause': lambda: (state.pause(), print('Paused.')),
              'resume': lambda: (state.PAUSED.unlink(missing_ok=True), print('Listening again.'))}
    notes = {'heard': lambda: misheard(options.wrong, options.right), 'style': lambda: your_style(options.note, options.forget),
             'command': lambda: own_command(options.said, options.meaning, options.forget), 'key': lambda: key(options.choice),
             'memory': lambda: what_is_remembered(options.about, options.remember, options.forget), 'update': lambda: update(options.look, options.window)}
    if options.command in notes:
        notes[options.command]()
    elif options.command == 'remind':
        remind(options.when, options.text, options.forget, options.every, options.snooze)
    elif options.command == 'check':
        check(options.json)
    elif options.command == 'backup':
        save_backup(options.folder, options.stay)
    elif options.command == 'finished':
        finished(options.which, options.forget)
    elif options.command in ('name', 'also'):
        {'name': name, 'also': also}[options.command](options.phrase, options.again)
    elif options.command in simple:
        simple[options.command]()
    else:
        {'not': not_called, 'language': language, 'voice': set_voice, 'replies': replies, 'say': say, 'export': export, 'restore': restore_backup,
         'silence': silence, 'follow-up': follow_up, 'quiet': quiet, 'sensitivity': sensitivity, 'friend': friend, 'forget': forget, 'listen': listen, 'speed': speed,
         'startup': start_with_windows, 'private': private, 'group': group,
         **{setting.replace('_', '-'): partial(look, setting) for setting in state.CHOICES},
         **{setting.replace('_', '-'): partial(switch, setting) for setting in SWITCHES if setting not in ('startup', 'private', 'group')}
         }[options.command](next(value for key, value in vars(options).items() if key != 'command'))

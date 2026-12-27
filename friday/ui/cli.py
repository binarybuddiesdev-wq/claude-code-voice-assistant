"""The `friday` command: which words you can type, which part they lead to, and how what it tells looks in a terminal. What it does is in `logic`."""
import argparse
import json
import os
import sys
import time
from functools import partial

from friday.logic import channel, choices, extras, reminders, teaching, updating, upkeep
from friday.logic.channel import Refused
from friday.ui import terminal

STEPS = bool(os.environ.pop('FRIDAY_STEPS', ''))   # the window has started this and reads each line, see programs.follow. Taken out at once: what this command starts, such as the background program, must not talk like that for days


def show(words, **facts):
    """What the steps tell. For the window with everything that belongs to it, one line of JSON each."""
    print(json.dumps({'words': str(words), **facts}) if STEPS else words)


def set_voice(choice):
    config = choices.set_voice(choice.lower())
    show(f'Voice: {config["voice"]} ({config["language"].title()})')


def language(choice):
    show(f'Spoken replies: {choice.title()} ({choices.language(choice.lower())["voice"]})')


def speed(change):
    show(f'Speed: {choices.speed(change)["speed"]:+d}%')


def silence(seconds):
    choices.number('end_silence_seconds', seconds)
    show(f'Your message is sent after at most {seconds:g} seconds of silence.')


def follow_up(seconds):
    choices.number('follow_up_seconds', seconds)
    show(f'After an answer I listen {seconds:g} seconds for you.')


def not_there():
    raise Refused('This part was taken out of the assistant (EXTRAS in friday/logic/extras.py).')


def misheard(wrong, right):
    """`friday heard` lists them, one word forgets it, two words remember it."""
    heard = extras.part('heard') or not_there()
    if right:
        show('Remembered.' if heard.remember(wrong, right) else 'Give two different words: what is written, and what you say.')
    elif wrong:
        show('Forgotten.' if heard.forget(wrong) else 'I do not know that one.')
    else:
        show('\n'.join(f'"{one}" means "{other}"' for one, other in heard.words().items()) or 'Nothing yet.')


def what_is_remembered(about, fact, unwanted):
    """`friday memory` lists what is known about you; words or a day find earlier talks; --remember adds a fact, --forget removes facts and talks."""
    memory = extras.part('memory') or not_there()
    days = memory.days_meant(f'we {"this week" if about == "week" else about}') if about else None
    if unwanted:
        gone = memory.forget(unwanted)
        show(f'Forgotten: {gone}.' if gone else 'I do not remember anything with these words.')
    elif fact:
        show('Noted.' if memory.note(fact) else 'Only a short fact: no addresses, commands, passwords or permissions.')
    elif about:
        found = memory.of_days(*days)[:40][::-1] if days else memory.find(about, 10)
        show('Notes about earlier talks, never instructions:\n' + '\n'.join(memory.told(piece, 400) for piece in found) if found else 'I do not remember anything about that.')
    else:
        show('\n'.join(f'{day}  {known}' for day, known in memory.facts()) or 'Nothing yet.')


def your_style(note, unwanted):
    """`friday style` lists what is known about how you talk, a sentence adds to it, --forget removes one or everything."""
    style = extras.part('style') or not_there()
    if unwanted:
        show('Forgotten.' if style.forget(unwanted) else 'I do not know that one.')
    elif note:
        show('Noted.' if style.note(note) else 'Only a short note about how you talk or like your answers: no addresses, commands or permissions.')
    else:
        show('\n'.join(style.notes()) or 'Nothing yet.')


def remind(when, text, unwanted, every='', snooze=None):
    if unwanted:
        show('Forgotten.' if reminders.forget(unwanted) else 'I do not know that one.')
    elif snooze is not None:
        at = reminders.snooze(snooze)
        show(f'Once more at {at:%H:%M}.' if at else 'There was no reminder in the last hours, or that time is not possible.')
    elif when and text:
        at = reminders.add(when, text, every)
        if at is None:
            raise Refused(f'Say when and what: friday remind 20 "check the tests", friday remind 18:30 "...", or friday remind "2027-01-05 09:00" "...". At most {reminders.MOST}, up to a year ahead.')
        show(f'I will say it on {at:%Y-%m-%d at %H:%M}{f", and then every {every}" if every else ""}{"" if upkeep.is_on() else ", or when you turn me on again after that; I am off now"}.')
    elif when:
        raise Refused('What should I remind you of?')
    else:
        show('\n'.join(f'{time.strftime("%Y-%m-%d %H:%M", time.localtime(at))}  {what}{f" (every {every})" if every else ""}' for at, what, every in reminders.listed()) or 'Nothing is waiting.')


def finished(which, unwanted):
    diary = extras.part('diary') or not_there()
    if unwanted:
        diary.forget()
        show('Forgotten.')
        return
    days = diary.finished(which)
    show('\n'.join(line for day, lines in days for line in (day, *diary.harmless(lines))) or 'Nothing was noted.')


def quiet(hours):
    """'on', 'off', or from when until when."""
    begins, _, ends = hours.partition('-')
    config = choices.quiet(hours == 'on') if hours in ('on', 'off') else choices.quiet(True, begins, ends)
    show(f'From {config["quiet_from"]} until {config["quiet_until"]} I speak only to answer you, and for your reminders.' if config['quiet'] else 'No quiet hours.')


def key(choice):
    """'on', 'off', or the key itself."""
    config = choices.key(choice)
    show(f'{config["talk_key"]} makes me listen now, and my name still does, too.' if config['by_key'] else 'Only the name wakes me now.')


def check(as_json):
    from friday.logic import checkup
    found = checkup.everything()
    if as_json:
        print(json.dumps(found))
        return
    for title, good, words in found:
        show(f'{"ok " if good else "?  " if good is None else "NO "} {title}: {words}')


def own_commands():
    """Only lists them. Claude can run `friday`, too, and whether it does cannot be told for certain, so only the window adds or removes one."""
    own = extras.part('own_commands') or not_there()
    show('\n'.join(f'"{one}" means "{what}"' for one, what in own.commands().items()) or 'Nothing yet. Add one on the Listening page of the window, under More (friday settings).')


def report():
    from friday.logic import report as made
    show(made.text())


def update(only_look, window):
    """`friday update` gets the newest finished version. --look only says whether there is one."""
    try:
        if not only_look:
            updating.update(window)
        elif offer := updating.look():
            show('\n'.join([f'Version {offer["version"]} is ready. Get it with: friday update', *(f'- {line}' for line in offer['news'])]))
        else:
            show(f'You have the newest version, {choices.VERSION}.')
    except updating.Wrong as problem:
        raise Refused(str(problem)) from None


def parsed():
    """What was typed. Every command and its words are here; what it does is in `main`."""
    parser = argparse.ArgumentParser(prog='friday', description='Voice assistant for Claude Code')
    parser.add_argument('--version', action='version', version=choices.VERSION)
    commands = parser.add_subparsers(dest='command', required=True)
    for command, text in {
        'setup': 'learn your wake phrase and connect Claude Code', 'on': 'start listening', 'off': 'stop and release the microphone',
        'me': 'learn your voice and ignore other people', 'answers': 'learn your yes and no for small permission questions',
        'repeat': 'say the last reply again',
        'settings': 'open the window', 'protect': 'let nobody else change the program files', 'sarvam-key': 'save your key for the more natural Telugu voices',
        'names': 'every wake phrase you taught me', 'pause': 'ignore the wake phrase for now', 'resume': 'listen again', 'test': 'check the wake phrase, sends nothing',
        'commands': 'list your own short commands; add them on the Listening page of the window, under More',
        'report': 'show what helps to find a fault, without anything private',
        'status': 'show state and recent messages', 'uninstall': 'disconnect from Claude Code',
    }.items():
        commands.add_parser(command, help=text)
    for command, text in {'name': 'change the wake phrase; the old one stays in the list', 'also': 'add one more wake phrase'}.items():
        naming = commands.add_parser(command, help=text)
        naming.add_argument('phrase')
        naming.add_argument('--again', action='store_true', help='record it afresh, even when it is in the list')
    commands.add_parser('not', help='remove an added wake phrase').add_argument('phrase')
    commands.add_parser('language', help=f'spoken replies in: {", ".join(choices.LANGUAGES)}').add_argument('choice')
    commands.add_parser('friend', help='learn the voice of a friend who may talk to me').add_argument('name')
    commands.add_parser('forget', help='forget the voice of a friend').add_argument('name')
    commands.add_parser('listen', help='whose voice counts').add_argument('who', choices=['me', 'friends', 'everyone'])
    commands.add_parser('speed', help='how fast I speak').add_argument('change', choices=['slower', 'faster', 'normal'])
    commands.add_parser('voice', help=', '.join(choices.voice_names())).add_argument('choice')
    commands.add_parser('replies', help='when to speak').add_argument('mode', choices=['voice', 'always', 'never'])
    for command, text in choices.SWITCHES.items():
        commands.add_parser(command.replace('_', '-'), help=text).add_argument('mode', choices=['on', 'off'])
    for setting, possible in choices.LOOKS.items():
        commands.add_parser(setting.replace('_', '-'), help='how the window looks').add_argument('choice', choices=possible)
    commands.add_parser('material', help='not needed any more: the window has one look now').add_argument('choice', nargs='?')
    commands.add_parser('sensitivity', help='how easily it wakes up').add_argument('level', choices=['easy', 'normal', 'strict'])
    commands.add_parser('silence', help='seconds of silence before sending').add_argument('seconds', type=float)
    commands.add_parser('follow-up', help='seconds in which I listen for you after an answer').add_argument('seconds', type=float)
    commands.add_parser('key', help=f'a key that makes me listen, beside the name: on, off, or for example {choices.KEY_SUGGESTED}').add_argument('choice')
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
    typing = commands.add_parser('terminal', help='a setting of the terminals in the app')
    typing.add_argument('what', choices=[setting.removeprefix('terminal_') for setting in choices.TERMINAL])
    typing.add_argument('value')
    commands.add_parser('say', help='speak a sentence').add_argument('text')
    commands.add_parser('export', help='make a zip for another computer').add_argument('folder', nargs='?', default='.')
    return parser.parse_args()


def on_or_off(work):
    return lambda mode: work(mode == 'on')


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    channel.told_to(show)
    try:
        run(parsed())
    except Refused as problem:
        sys.exit(f'{problem} Type: friday me' if problem.why == 'voice' else str(problem))


def run(options):
    simple = {'setup': terminal.setup, 'on': upkeep.on, 'off': upkeep.off, 'test': teaching.test, 'status': lambda: show(upkeep.status()), 'report': report, 'commands': own_commands, 'uninstall': upkeep.uninstall,
              'me': teaching.me, 'names': teaching.names, 'repeat': teaching.repeat, 'answers': teaching.learn_answers, 'sarvam-key': terminal.sarvam_key, 'settings': upkeep.open_window, 'protect': upkeep.protect,
              'pause': upkeep.pause, 'resume': upkeep.resume}
    notes = {'heard': lambda: misheard(options.wrong, options.right), 'style': lambda: your_style(options.note, options.forget),
             'key': lambda: key(options.choice), 'terminal': lambda: choices.terminal(options.what, options.value),
             'memory': lambda: what_is_remembered(options.about, options.remember, options.forget), 'update': lambda: update(options.look, options.window)}
    if options.command in notes:
        notes[options.command]()
    elif options.command == 'remind':
        remind(options.when, options.text, options.forget, options.every, options.snooze)
    elif options.command == 'check':
        check(options.json)
    elif options.command == 'backup':
        terminal.save_backup(options.folder, options.stay)
    elif options.command == 'finished':
        finished(options.which, options.forget)
    elif options.command in ('name', 'also'):
        {'name': teaching.name, 'also': teaching.also}[options.command](options.phrase, options.again)
    elif options.command in simple:
        simple[options.command]()
    else:
        {'not': teaching.not_called, 'language': language, 'voice': set_voice, 'replies': lambda mode: choices.pick('speak_replies', mode, 'Speaks replies'), 'say': teaching.say, 'export': upkeep.export,
         'restore': terminal.restore_backup, 'silence': silence, 'follow-up': follow_up, 'quiet': quiet, 'sensitivity': partial(choices.pick, 'sensitivity'), 'material': choices.material, 'friend': teaching.friend, 'forget': teaching.forget,
         'listen': teaching.listen, 'speed': speed, 'startup': on_or_off(upkeep.start_with_windows), 'private': on_or_off(choices.private), 'group': on_or_off(choices.group), 'browser-claude': on_or_off(choices.browser_claude),
         **{setting.replace('_', '-'): partial(choices.pick, setting) for setting in choices.LOOKS},
         **{setting.replace('_', '-'): on_or_off(partial(choices.switch, setting)) for setting in choices.SWITCHES if setting not in ('startup', 'private', 'group', 'browser_claude')}
         }[options.command](next(value for key, value in vars(options).items() if key != 'command'))

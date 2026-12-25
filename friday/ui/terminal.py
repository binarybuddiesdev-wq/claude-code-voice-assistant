"""What is asked and typed in a text window: the first setup, and everything secret, which is typed unseen so that it is in no chat and no command history."""
import getpass
import sys

from friday.logic import teaching, upkeep, updating
from friday.logic.channel import Refused


def wanted(question):
    return input(f'{question} [Y/n] ').strip().lower() in ('', 'y', 'yes')


def setup():
    upkeep.begin_setup()
    phrase = ''
    while not phrase:   # there is no usual name: everyone chooses one
        phrase = input('What do you want to call me? Any name, in any language, for example Hey Nova: ').strip()
    teaching.name(phrase)
    print('\nWhile I am on, use the wake phrase, or press Space once to start and once to send. While I am off, Space works the way you had set it.\n')
    if wanted('Learn your voice now, so that other people are ignored? It takes 20 seconds.'):
        try:
            teaching.me()
        except Refused as problem:   # the rest of the setup still works without it
            print(problem, 'You can do this later: friday me')
    title = upkeep.title()
    if wanted(f'Start {title} by itself when you sign in to Windows? The microphone is then on.'):
        upkeep.start_with_windows(True)
    if updating.possible() and wanted('Look once a day whether there is a newer version? GitHub is asked for it and gets nothing from me. You decide when it is installed.'):
        updating.look_every_day()
    upkeep.on()
    print(f'''
Try it now, in any Claude Code window. One that is open already works, too:
  1. Say "{upkeep.first_name()}" and wait for the two tones and the red REC.
  2. Say: "Tell me in one sentence what this folder is for."
  3. After the answer say: "Remember that I like short answers."
Another language for my answers: friday language telugu (or hindi, tamil, kannada, english).
All settings: press the Windows key and type {title}. How I get to know you: docs\\FIRST-STEPS.md''')


def is_yours():
    """Not one that Claude opened: it would wait for ever for something to be typed. An empty input counts as a terminal on Windows, so the output is looked at, too."""
    return sys.stdin.isatty() and sys.stdout.isatty()


def sarvam_key():
    if not is_yours():
        raise Refused('Run this yourself in a terminal window, so that the key stays private: friday sarvam-key')
    upkeep.save_sarvam_key(getpass.getpass('Paste your Sarvam key (it stays invisible) and press Enter: '))
    print('Saved on this computer only. Listen to it with: friday voice kavitha. Back to the free one: friday voice shruti')


def password(*questions):
    if not is_yours():
        raise Refused(f'Run this yourself in a terminal window, so that the password stays private: friday {" ".join(sys.argv[1:])}')
    typed = [getpass.getpass(question) for question in questions]
    if len(set(typed)) > 1:
        raise Refused('These were not the same. Nothing was saved.')
    return typed[0]


def save_backup(folder, stay=False):
    """`stay`: the app opened this terminal for you, so it must not close before you have read it."""
    try:
        upkeep.save_backup(folder, lambda: password('A password for the file (stays invisible): ', 'Once more: '))
    except Refused as problem:
        if not stay:
            raise
        print(problem)
    if stay:
        input('\nPress Enter to close.')


def restore_backup(file):
    upkeep.restore_backup(file, lambda: password('The password of the file: '))

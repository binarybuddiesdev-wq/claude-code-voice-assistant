"""Your choices: the one place where a setting is changed, whether you say it, type it or click it. So what has to hold before a change, holds for all three."""
from functools import partial

from friday.logic.channel import Refused, tell
from friday.outside import claude_settings, startup, state, talk_key   # the parts with a model are loaded where they are needed: this file is behind every typed command
from friday.rules import settings
from friday.rules.languages import change_to, find_voice, LANGUAGES, voice_names

KEY_SUGGESTED, VERSION = talk_key.SUGGESTED, state.VERSION
LOOKS = {setting: possible for setting, possible in settings.CHOICES.items() if setting != 'material'}
LISTENS = 'me', 'friends', 'everyone'
NEEDS_YOUR_VOICE = 'I need to learn your voice first.'
# What is simply on or off, with the words for the typed command.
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
    'browser_keep': 'websites in the browser of the app know you again after it was closed',
    'browser_claude': 'Claude Code may use the browser of the app',
}
TERMINAL = tuple(setting for setting in settings.DEFAULTS if setting.startswith('terminal_'))   # `friday terminal`, and the settings on that page
JUST_SWITCHED = {*SWITCHES, *(setting for setting in TERMINAL if isinstance(settings.DEFAULTS[setting], bool)), 'by_key', 'quiet'} - {'startup', 'private', 'group', 'browser_claude'}   # nothing else has to happen with them


def switch(setting, on):
    state.save_config(**{setting: on})
    tell(f'{setting.replace("_", " ").capitalize()}: {"on" if on else "off"}')


def material(_):
    """There were three looks once, and somebody may still type this or have it in a script."""
    tell('The window has one look now: its colour shows what I am doing. Nothing was changed.')


def pick(setting, value, title=''):
    """One of a few words, such as the size of the letters."""
    if setting not in settings.OPTIONS or value not in settings.OPTIONS[setting]:
        raise Refused('That is not possible.')
    state.save_config(**{setting: value}, **({'widget_place': None} if setting == 'corner' else {}))
    tell(f'{title or setting.replace("_", " ").capitalize()}: {value}')


def listen_to(who):
    """Whose voice counts. Without your voice nobody could be told apart from you, so it would still be everybody."""
    if who not in LISTENS:
        raise Refused('That is not possible.')
    if who != 'everyone' and not (state.HOME / 'voiceprint.npy').exists():
        raise Refused(NEEDS_YOUR_VOICE, 'voice')
    state.save_config(listen_to=who)


def start_with_windows(on):
    startup.enable() if on else startup.disable()


def browser_claude(on):
    """Off counts at once, also when Claude Code cannot be told: the app then answers none of its tools."""
    if not on:
        switch('browser_claude', False)
    if not claude_settings.browser_tools(on) and on:
        raise Refused('Claude Code could not be told about the browser. Is it installed?')
    if on:
        switch('browser_claude', True)


def forget_site(site):
    """Claude has to ask for this website again."""
    state.save_config(browser_sites=[one for one in state.load_config()['browser_sites'] if one != site])


def number(setting, value):
    if not settings.fits(setting, value):
        raise Refused('Choose between {} and {}{}.'.format(*settings.LIMITS[setting], ' seconds' if setting.endswith('_seconds') else ''))
    return state.save_config(**{setting: round(value) if setting == 'speed' else value})   # the voices know only whole per cents


def speed(change):
    """'slower', 'faster' or 'normal'."""
    return number('speed', settings.next_speed(state.load_config()['speed'], change))


def quiet(on, begins=None, ends=None):
    """The hours in which it speaks only to answer you."""
    hours = {name: value for name, value in (('quiet_from', begins), ('quiet_until', ends)) if value is not None}
    if not all(settings.is_clock(value) for value in hours.values()) or begins is not None and begins == ends:
        raise Refused('Say it like this: friday quiet 22:00-07:00, friday quiet on, friday quiet off')
    return state.save_config(**({} if on is None else {'quiet': on}), **hours)


def key(choice):
    """'on', 'off', or the key that makes it listen."""
    if choice == 'off':
        return state.save_config(by_key=False)
    if problem := talk_key.choose(state.load_config()['talk_key'] or talk_key.SUGGESTED if choice == 'on' else choice):
        raise Refused(problem)
    return state.load_config()


def change(setting, value):
    """One of the settings above by its name, as a window asks for it. The value may be anything."""
    if isinstance(value, bool):
        if setting == 'startup':
            start_with_windows(value)
        elif setting == 'browser_claude':
            browser_claude(value)
        elif setting in JUST_SWITCHED:
            switch(setting, value)
        else:
            raise Refused('That is not possible.')
    elif setting == 'listen_to':
        listen_to(value)
    elif setting in settings.LIMITS:
        number(setting, value)
    elif setting in ('quiet_from', 'quiet_until'):
        quiet(None, **{'begins' if setting == 'quiet_from' else 'ends': str(value)})
    else:
        pick(setting, value)


def terminal(what, value):
    """One setting of the terminals, as it is typed: `friday terminal size 16`."""
    setting = f'terminal_{what}'
    if setting not in TERMINAL:
        raise Refused(f'Choose one of: {", ".join(name.removeprefix("terminal_") for name in TERMINAL)}')
    usual, words = settings.DEFAULTS[setting], str(value).strip()
    try:
        wanted = {'on': True, 'off': False}[words] if isinstance(usual, bool) else float(words) if isinstance(usual, float) else words
        if setting in settings.OPTIONS:
            wanted = next(one for one in settings.OPTIONS[setting] if str(one).lower() == str(wanted).lower())
    except (KeyError, ValueError, StopIteration):
        possible = ('on', 'off') if isinstance(usual, bool) else settings.OPTIONS.get(setting) or settings.LIMITS[setting]
        raise Refused(f'Choose one of: {", ".join(map(str, possible))}' if setting not in settings.LIMITS else 'Choose between {} and {}'.format(*possible)) from None
    change(setting, wanted)
    if setting in settings.LIMITS:   # the others say it themselves
        tell(f'Terminal {what}: {wanted}')


def usual_terminal():
    state.save_config(**{setting: settings.DEFAULTS[setting] for setting in TERMINAL})


# Voices and languages

def language(choice):
    if choice not in LANGUAGES:
        raise Refused(f'Not available yet. Choose one of: {", ".join(LANGUAGES)}')
    config = state.load_config()
    if change := change_to(choice, config):
        config = state.save_config(**change)
    return config


def set_voice(choice):
    from friday.outside import lively, sarvam
    found = find_voice(choice, state.load_config()['language'])
    if not found:
        raise Refused(f'Choose one of: {", ".join(voice_names())}')
    if sarvam.is_one(found[1]) and not sarvam.has_key():
        raise Refused('This voice needs a Sarvam key first. Run in your own terminal: friday sarvam-key')
    if lively.is_one(found[1]):
        _get(lively, 'the lively voice for this computer, once (about 123 MB, a minute or two)')
    return state.save_config(language=found[0], voice=found[1])


def forget_sarvam_key():
    """The voices that need it cannot speak any more, so the usual one takes over."""
    from friday.outside import sarvam
    sarvam.forget_key()
    config = state.load_config()
    if sarvam.is_one(config['voice']):
        state.save_config(voice=LANGUAGES[config['language']]['backup'])


def _get(part, what):
    """A model that is downloaded once, when it is first needed."""
    if part.ready():
        return
    tell(f'Downloading {what}...', step='download')
    try:
        part.download(partial(tell, step='download'))
    except ValueError as problem:   # damaged, no room, or gone from its place
        raise Refused(str(problem)) from None
    if not part.ready():
        raise Refused('The download did not finish. Run the same command again to continue it.')


# Where the work is done

def private(on):
    if on:
        from friday.outside import stt
        _get(stt, 'speech-to-text for this computer, once (about 290 MB, a few minutes)')
    claude_settings.follow_voice(state.is_running(), on)
    switch('private', on)
    tell('Your speech now stays on this computer; only the words go to Claude.' if on else 'Claude Code turns your speech into text again.')


def group(on):
    switch('group', on)
    if not on:
        return
    tell('Call me, then everybody can talk, up to nine minutes. I tell Claude who said what. I send it after a pause.')
    from friday.outside import stt
    if not stt.ready():
        _get(stt, 'speech-to-text for this computer, once (about 290 MB), so that Claude also gets the words of each person')
        state.save_config(group=True)   # it is loaded now

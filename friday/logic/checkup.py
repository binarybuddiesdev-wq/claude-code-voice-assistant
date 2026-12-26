"""Is everything all right? Each part is looked at by itself, and each problem comes with what to do about it. Sends nothing."""
import time

from friday.outside import claude_settings, state

LISTEN_SECONDS, TOO_QUIET = 2, 0.0005
WENT_WRONG = ('failed:', 'because of an error', 'could not', 'problem while listening', 'is damaged')
SERVICES = {'Microsoft': 'speech.platform.bing.com', 'Sarvam': 'api.sarvam.ai'}


def microphone():
    import queue
    from friday.outside.microphone import microphone as opened
    blocks = queue.Queue()
    try:
        with opened(blocks):
            sound = [blocks.get(timeout=3) for _ in range(LISTEN_SECONDS * 10)]
    except Exception as error:
        state.log(f'the check of the microphone failed: {error!r}')
        return False, 'It could not be opened. Plug it in, or allow it in Windows: Settings, Privacy, Microphone, desktop apps.'
    loudest = max(float(abs(block).max()) for block in sound)
    if not loudest:
        return False, 'It gives no sound at all. Look for a mute key on the laptop, and in Windows under Settings, System, Sound.'
    return True, 'Works, but it is very quiet here. If I hear you badly, raise its volume in Windows.' if loudest < TOO_QUIET else 'Works.'


def name():
    from friday.outside import wake
    try:
        known = len(wake.load_templates())
    except Exception as error:
        state.log(f'the check of the name failed: {error!r}')
        return False, 'The recordings of my name are damaged. Teach me the name again on the Listening page.'
    return (True, f'I know it from {known} recordings of yours.') if known else (False, 'Teach me a name on the Listening page.')


def your_voice():
    from friday.outside import speaker
    if not speaker.VOICEPRINT.exists():
        return False, 'I do not know your voice, so anybody can talk to me. Teach me on the People page.'
    try:
        speaker.load_owner('me')
    except Exception as error:
        state.log(f'the check of the voice failed: {error!r}')
        return False, 'What I know about your voice is damaged. Teach me again on the People page.'
    return True, 'I know it.' if state.load_config()['listen_to'] != 'everyone' else 'I know it, but you let me listen to everyone.'


def claude_code():
    try:
        settings = claude_settings.read()
    except (OSError, ValueError):
        return False, 'Its settings file cannot be read. The guide "When something does not work" says how to bring back a backup.'
    if not claude_settings.connected(settings):
        return False, 'I am not connected to it. Turn me off and on again.'
    if state.is_running() and not state.load_config()['private'] and not (settings.get('voice') or {}).get('enabled'):
        return False, 'Its voice input is off. Turn me off and on again.'
    good, words = claude_settings.sign_in()
    return (True, 'Connected, and signed in.') if good else (good, words)


def your_key():
    config = state.load_config()
    if not config['by_key']:
        return True, 'Off. You can choose a key that makes me listen on the Listening page.'
    if not config['talk_key']:
        return None, 'It is switched on, but you have not chosen a key yet. Press one on the Listening page.'
    if state.KEY_TAKEN.exists():
        return False, f'Another program uses {config["talk_key"]}. Choose another one on the Listening page.'
    return True, f'{config["talk_key"]} makes me listen.'


def speaking():
    from friday.outside import fetch, lively, offline, sarvam
    config = state.load_config()
    if config['local_voice']:
        return (True, 'With the voice on this computer.') if offline.can_speak(config['language']) else (False, 'There is no voice on this computer for this language. Switch "Speak without internet" off.')
    if lively.is_one(config['voice']):
        return (True, 'With the lively voice on this computer; other languages than English with Microsoft.') if lively.ready() else (None, 'The lively voice is not on this computer, so another one speaks. Get it with: friday voice luna, or leo.')
    service = 'Sarvam' if sarvam.is_one(config['voice']) else 'Microsoft'
    try:
        fetch.reach(SERVICES[service])
    except OSError:
        return False, f'The voice service of {service} cannot be reached. Check the internet; until then the plainer voice on this computer speaks, where there is one.'
    return True, f'The voice service of {service} can be reached.'


def lately():
    """Only how many: the log itself can hold details that are nobody else's business."""
    since, found = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time() - 86400)), 0
    if state.LOG.exists():
        found = sum(line[:19] >= since and any(words in line for words in WENT_WRONG) for line in state.LOG.read_text(encoding='utf-8', errors='replace').splitlines())
    return (True, 'Nothing went wrong in the last 24 hours.') if not found else (None, f'{found} small {"problem" if found == 1 else "problems"} in the last 24 hours. If something bothers you, ask Claude why I am not working.')


PARTS = {'Microphone': microphone, 'My name': name, 'Your voice': your_voice, 'Your key': your_key, 'Claude Code': claude_code, 'Speaking': speaking, 'Lately': lately}


def everything():
    """[title, True | False | None for a remark, words]"""
    found = []
    for title, look in PARTS.items():
        try:
            found.append([title, *look()])
        except Exception as error:   # one part that cannot be looked at must not hide the others
            state.log(f'the check of "{title}" failed: {error!r}')
            found.append([title, False, 'This could not be checked. Ask Claude why I am not working.'])
    return found

"""The commands with which you teach the assistant: names, voices, and your yes and no. Guided by voice, so they also work when Claude runs them for you."""
import os
import queue
import re
import time
from contextlib import contextmanager

from friday.logic import choices
from friday.logic.channel import Refused, tell
from friday.outside import identity, state
from friday.rules import matching, settings, sound
from friday.rules.languages import LANGUAGES
from friday.rules.private import permits

TAKES = 3
LEARN_SECONDS = 20


@contextmanager
def not_listening():
    """The assistant must not take a recording for a call. A pause of your own stays, also one that you ask for meanwhile."""
    me = str(os.getpid())
    if state.paused_by() is None:
        state.write_atomic(state.PAUSED, me)
    try:
        yield
    finally:
        if state.paused_by() == me:
            state.remove(state.PAUSED)


def record_take():
    """One spoken phrase, or None when nothing was said for six seconds."""
    import numpy as np
    from friday.outside.microphone import microphone
    from friday.outside.wake import Speech
    from friday.rules.sound import RATE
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
    from friday.outside import wake
    phrase = saved_or_learned(phrase, again)
    wake.use_saved(phrase)
    wake.forget_extra_names()
    state.save_config(wake_phrase=phrase, also_called=[])
    title = follow_name()
    tell(f'Done. The wake phrase is now "{phrase}". In the Start menu: {title}.\nSaved names: {", ".join(wake.saved_names().values())}')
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
    from friday.outside import wake
    if not wake.TEMPLATES.exists():
        raise Refused('Teach me my first name: friday name "Hey Nova"')
    phrase = saved_or_learned(phrase, again)
    if phrase == state.load_config()['wake_phrase']:
        raise Refused(f'I already answer to "{phrase}".')
    wake.use_saved(phrase, extra=True)
    others = [other for other in state.load_config()['also_called'] if other.lower() != phrase.lower()]
    config = state.save_config(also_called=[*others, phrase])
    tell(f'Done. I answer to "{settings.names(config)}".')
    speak_aloud('name_learned', name=phrase)


def saved_or_learned(phrase, again):
    from friday.outside import wake
    wake.keep_current_names(state.load_config())
    saved = wake.find_saved(phrase)
    if saved and not again:
        tell(f'"{saved}" is in the list, so no recording is needed. To record it afresh, add --again.')
        return saved
    must_be_a_name(phrase)
    phrase, templates = learn_name(phrase)
    if saved:  # what was learned from the old recordings goes with them
        (wake.NAMES / 'learned' / matching.file_name(phrase)).unlink(missing_ok=True)
    wake.keep_name(phrase, templates)
    return phrase


def must_be_a_name(words):
    """Each name gets a file. One without any letter would share it with others, and some words mean a device to older versions of Windows."""
    if words.strip() and not any(sign.isalnum() for sign in words) or re.fullmatch(r'con|prn|aux|nul|(com|lpt)\d', words.strip().lower()):
        raise Refused(f'"{words.strip()}" cannot be used as a name. Choose another one.')


def names():
    from friday.outside import wake
    config = state.load_config()
    wake.keep_current_names(config)
    for saved in wake.saved_names().values():
        tell(('* ' if saved in (config['wake_phrase'], *config['also_called']) else '  ') + saved)
    tell('* = I answer to it now. Go back to another one with: friday name "..."')


def not_called(phrase):
    from friday.outside import wake
    names = state.load_config()['also_called']
    kept = [other for other in names if other.lower() != phrase.strip().lower()]
    if len(kept) == len(names):
        raise Refused(f'Extra names: {", ".join(names) or "none"}. The first name is changed with: friday name')
    wake.keep_current_names(state.load_config())
    for file in (wake.extra_name_file(phrase), wake.learned_file(wake.extra_name_file(phrase))):
        file.unlink(missing_ok=True)
    tell(f'I answer to "{settings.names(state.save_config(also_called=kept))}".')


def learn_name(phrase, request='learn_name'):
    """Records a name three times. Guided by voice, so it also works when Claude runs it for you."""
    from friday.outside import voice, wake
    phrase = ' '.join(phrase.split())
    if not phrase:
        raise Refused('Give a name, for example: friday name "Hey Jarvis"')
    with not_listening():
        tell(f'After each tone, say "{phrase}" once, the way you will normally say it. {TAKES} times.', step='name', phrase=phrase, good=0, of=TAKES)
        speak_aloud(request, name=phrase, times=TAKES)
        takes, templates, attempts, good = [], None, 0, 0
        while not templates and attempts < TAKES * 3:
            attempts += 1
            time.sleep(0.4)
            voice.tone(880)
            time.sleep(0.25)
            audio = record_take()
            template = wake.make_template(audio) if audio is not None else None
            if audio is None:
                tell('  I heard nothing.')
            elif template is None:
                tell(f'  That was too short or too long ({len(matching.spoken_part(audio)) / sound.RATE:.1f} s). Say only the name.')
            else:
                alike = takes == [] or any(matching.agree(template, [other]) for other in takes)
                takes.append(template)
                templates = matching.matching(takes, TAKES)
                good += alike
                tell('  Good.' if alike else '  That sounded different from the ones before.', step='name', phrase=phrase, good=min(good, TAKES), of=TAKES)
                if alike:
                    continue
            voice.tone(300)
            time.sleep(0.3)
        if not templates:
            speak_aloud('name_failed' if request == 'learn_name' else 'voice_too_short')
            raise Refused(f'I did not hear {TAKES} takes that sound alike.' + (' The old name still works.' if request == 'learn_name' else ''))
        return phrase, templates


def learn_answers():
    """Your own yes and no, for small permission questions."""
    from friday.logic import answers
    from friday.outside import speaker
    if not speaker.VOICEPRINT.exists():
        raise Refused('I need to know your own voice first: friday me')
    taught_before, new = answers.known(), {}
    for kind, words in zip(answers.KINDS, ('Yes, allow it', 'No, stop there'), strict=True):
        if taught_before or not answers.files()[kind].exists():   # after a failed "no" the "yes" is not asked for again
            new[kind] = learn_name(words, 'learn_answer')[1]
            if not taught_before:   # otherwise the old two stay until both new ones are there
                answers.save({kind: new[kind]})
    if answers.too_similar(*(new.get(kind) or saved for kind, saved in zip(answers.KINDS, answers.load(), strict=True))):
        if not taught_before:
            answers.forget()
        speak_aloud('answers_alike')
        raise Refused('Your yes and no sounded alike, so nothing was saved. Try again: friday answers')
    answers.save(new)
    state.save_config(voice_answers=True)
    tell('Done. Small permission questions can now be answered with "Yes, allow it" or "No, stop there".')
    speak_aloud('answers_learned')


def me():
    """Learns your voice, so that other people are ignored."""
    from friday.logic import tuning
    from friday.outside import speaker
    learn_voice('learn_voice', speaker.VOICEPRINT)
    with state.one_at_a_time():   # it may just be learning something
        for learned in (speaker.LEARNED, tuning.FILE):   # it belongs to the recording before
            state.remove(learned)
    state.save_config(listen_to='me')
    tell('Done. From now on only your voice counts. To undo: friday listen everyone')
    speak_aloud('voice_learned')


def friend(name):
    """Learns a friend's voice, so that they can talk to the assistant too."""
    from friday.outside import speaker
    must_be_a_name(name)
    file = speaker.friend_file(name)
    if not file or permits(file.stem):   # Claude reads the name
        raise Refused('Give a name, for example: friday friend "Ravi"')
    if not speaker.VOICEPRINT.exists():
        raise Refused('I need to know your own voice first: friday me')
    learn_voice('learn_friend', file, name=file.stem)
    state.save_config(listen_to='friends')
    tell(f'Done. I now listen to you and: {", ".join(speaker.friends())}. Only you again: friday listen me')
    speak_aloud('friend_learned', name=file.stem)


def forget(name):
    from friday.outside import speaker
    file = speaker.friend_file(name)
    if not file or not file.exists():
        raise Refused(f'I do not know that voice. I know: {", ".join(speaker.friends()) or "nobody but you"}')
    file.unlink()
    state.save_config()  # makes the running assistant load the voices again
    tell(f'Forgot {file.stem}.')


def learn_voice(request, file, **details):
    import numpy as np
    from friday.outside import speaker, voice
    from friday.outside.microphone import microphone
    from friday.outside.wake import Speech, write_arrays
    with not_listening():
        tell(f'After the tone, talk normally for about {LEARN_SECONDS} seconds, about anything. Only you, in a quiet place.')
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
                        tell(f'  {len(spoken) // 10} of {LEARN_SECONDS} seconds', step='voice', done=len(spoken) // 10, of=LEARN_SECONDS)
                if len(spoken) >= LEARN_SECONDS * 10:
                    break
        voice.tone(660)
        time.sleep(0.3)
        if len(spoken) < LEARN_SECONDS * 10:
            speak_aloud('voice_too_short')
            raise Refused('I did not hear enough speech. Nothing was changed.')
        voiceprint = speaker.Voices().learn(np.concatenate(spoken))
        if voiceprint is None:
            speak_aloud('voice_mixed')
            raise Refused('That did not sound like one person. Try again in a quiet place. Nothing was changed.')
        write_arrays(file, np.save, voiceprint)


def listen(who):
    from friday.outside import speaker
    choices.listen_to(who)
    known = ', '.join(speaker.friends()) or 'nobody yet; add one with: friday friend "Ravi"'
    tell({'me': 'I listen only to you.', 'friends': f'I listen to you and your friends ({known}).',
          'everyone': 'I listen to everyone.'}[who])


def listens_to():
    from friday.outside import speaker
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
    from friday.logic.listener import SENSITIVITY
    from friday.outside.microphone import microphone
    from friday.outside.wake import listen_for_names
    config, blocks = state.load_config(), queue.Queue()
    wake = listen_for_names(SENSITIVITY[config['sensitivity']])
    tell(f'Say "{settings.names(config)}" and other sentences for 30 seconds. Nothing is sent.')
    loudest, count, nearest = 0.0, 0, 9.0
    with not_listening(), microphone(blocks):
        for _ in range(300):
            block = blocks.get(timeout=5)
            loudest = max(loudest, float(abs(block).max()))
            if wake.heard_in(block):
                count += 1
                tell(f'  woke up ({count}), distance {wake.closest:.2f}')
            else:
                nearest = min(nearest, wake.closest)
    tell(f'Finished: {count} wake-ups. Limit {wake.threshold:.2f}; closest other sound {nearest:.2f}.'
          + (' The microphone was silent; check Windows settings.' if loudest < 0.01 else ''))


def say(text):
    import threading
    from friday.outside import voice
    voice.play(voice.synthesize(text, state.load_config()), threading.Event())


def repeat():
    if not state.LAST.exists():
        raise Refused('Nothing was said yet.')
    say(state.LAST.read_text(encoding='utf-8'))

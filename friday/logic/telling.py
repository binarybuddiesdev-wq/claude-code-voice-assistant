"""What Claude is told together with your message, apart from what the parts in extras.py add. Standard library only."""
import time

from friday.logic import extras
from friday.outside import state
from friday.rules import feeling, settings
from friday.rules.languages import LANGUAGES
from friday.rules.texts import BY_SOUND, COMMANDS, COMMANDS_KNOWN, COMPANION, INSTRUCTION, UPDATES, VARIED

VOICE_TURN_SECONDS = 20
PATIENCE = 7            # seconds that the parts may take before Claude is told anything; Claude Code gives up on the hook after ten
MOST_CHARS = 9500       # Claude Code takes 10,000 from a hook; what fits beside the rest is left for the extras
COMMANDS_AGAIN = 15 * 60   # seconds after which a window gets the list of commands once more, for the case that Claude Code has shortened the conversation meanwhile


class Moment:
    """One message of yours, for the parts in extras.py. `who`: 'me', a friend's name, '' when the voice is unknown, None when it was typed. `yours`: it was certainly you, so what you once told may come up."""

    def __init__(self, prompt, session, config, who=None, yours=False, project='', signs='', began=None):
        self.prompt, self.session, self.config, self.who, self.yours, self.project, self.signs = prompt, session, config, who, yours, project, signs
        self.until = (began or time.monotonic()) + PATIENCE
        self.transcript, self.by_program, self.handed, self.damaged = '', False, False, False   # Claude Code's file of this conversation; a program wrote it, not you; you said it in another window, see projects.py
        self.beside = False   # you spoke, but somebody or something else was heard in it, too: then `yours` is False
        self.room, self.lines, self.add = 0, None, []   # letters left; the memory, once it was read; what a part wants Claude to know about this message in any case

    def seconds_left(self):
        return max(0, self.until - time.monotonic())


def signs_of_the_moment():
    """Only signs; what they mean is for Claude to judge together with the words. They belong to one message, so they are gone afterwards."""
    try:
        recent, manner = time.time() - state.MANNER.stat().st_mtime < VOICE_TURN_SECONDS, state.MANNER.read_text(encoding='utf-8')
        state.remove(state.MANNER)
    except OSError:
        recent = manner = ''
    return '; '.join(filter(None, [manner if recent else '', 'it is late in the evening or night' if settings.is_late() else ''])) or 'nothing unusual'


def commands_for(session):
    """What Claude can do for the user with `friday`: the whole list at first and then now and again, otherwise only a word, because it stays in the conversation."""
    given = state.GIVEN / session
    try:
        if time.time() - given.stat().st_mtime < COMMANDS_AGAIN:
            return COMMANDS_KNOWN
    except OSError:
        pass
    try:
        state.write_atomic(given, '')
    except OSError as error:   # then it gets the list once more
        state.log(f'could not note that the commands were told: {error!r}')
    return COMMANDS.format(languages=', '.join(name.title() for name in LANGUAGES))


def texts_for(moment, room=MOST_CHARS):
    """All that Claude gets with a message whose answer is spoken, in at most `room` letters. What it must know comes first, then what the parts add, as far as it fits."""
    who, config = moment.who, moment.config
    begin = [BY_SOUND] if who is not None and config['private'] else []
    if who in ('me', ''):   # a friend has another way of talking
        begin.append(COMPANION.format(signs=moment.signs))
    end = [INSTRUCTION.format(name=config['wake_phrase'].replace('"', ''), updates=VARIED + (UPDATES if config['updates'] else ''), style=LANGUAGES[config['language']]['style'],
                              signs=', '.join(f'{sign} {name}' for sign, (name, *_) in feeling.SIGNS.items())), commands_for(moment.session)]
    moment.room = room - sum(map(len, begin + end)) - 20
    return '\n'.join(begin + extras.told(moment) + end)

"""Whether you only ask how far the work is, and what the last steps mean."""
import re
from datetime import datetime

from friday.rules.languages import plain


_NOW = r'(?: (?:right )?now| so far| yet| at the moment| ఇప్పుడు| అసలు| अभी| இப்போ| ಈಗ)?'
# ~ is any ending, Indian vowel signs included
ASKED = re.compile((r"(?:(?:so )?(?:how far (?:are you|along are you|did you get|have you (?:got|gotten|come)|is it|is the work)|how ?i?s (?:it|the work|that|everything) (?:going|coming(?: along)?)|what ?(?:a?re) you (?:doing|working on|up to)"
                   r"|what ?i?s (?:happening|going on|the status)|(?:are you|is it|is that) (?:done|ready|finished)|(?:are you )?still working(?: on it)?|how much longer|(?:give me (?:a|the) )?status(?: update)?|any (?:progress|news|update))"
                   r"|(?:ఇప్పుడు )?(?:(?:పని |work )?(?:ఎంత ?వరకు|ఎక్కడి ?దాకా|ఎక్కడి ?వరకు) వచ్చ~|(?:ఏం|ఏమి|ఏమ్) చేస్తున్నా~|(?:పని |work )?(?:అయిపోయిందా|అయిందా|అయ్యిందా)|ఇంకా ?ఎంత ?సేపు|ఇంకెంత ?సేపు|(?:status|స్టేటస్) (?:ఏంటి|చెప్పు|ఏమిటి))"
                   r"|(?:entha ?varaku|ekkadi ?daka) vach~|em chestunna~|(?:pani )?ayipoyinda"
                   r"|(?:अभी )?(?:(?:काम )?कहा[ँं] तक (?:पहु[ँं]च~|हुआ)|(?:काम )?कितना (?:हुआ|हो गया|बाकी है)|क्या कर रह~ (?:हो|है|हैं)|(?:काम )?हो गया(?: क्या)?|और कितना (?:समय|टाइम|time))"
                   r"|(?:kaam )?kahan tak (?:pahunch~|hua)|kya kar rah~ ho"
                   r"|(?:இப்போ )?(?:எவ்வளவு (?:தூரம்|முடிஞ்ச~)(?: ~)?|என்ன (?:பண்ற~|பண்ணிட்டு இருக்~|செய்ற~)|முடிஞ்சு?தா|முடிந்ததா)"
                   r"|(?:ಈಗ )?(?:(?:ಕೆಲಸ )?ಎಲ್ಲಿ ?ವರೆಗೆ ಬಂ~|(?:ಕೆಲಸ )?ಎಷ್ಟು ಆಯ್ತು|ಏ(?:ನ್|ನು) ಮಾಡ್ತಿದ್ದೀ~|ಮುಗೀ?ಿ?ತಾ|ಆಯ್ತಾ))" + _NOW).replace('~', r'[\w\u0900-\u0d7f]*'))
_TESTS = re.compile(r'\b(?:tests?|pytest|unittest|jest|vitest|check|lint)\b', re.IGNORECASE)
KINDS = {**dict.fromkeys(('Read', 'Glob', 'Grep', 'LS', 'LSP', 'NotebookRead'), 'looking'), **dict.fromkeys(('Edit', 'Write', 'MultiEdit', 'NotebookEdit'), 'changing'), **dict.fromkeys(('WebSearch', 'WebFetch'), 'searching')}


def is_asked(text, config):
    said = plain(text, [config['wake_phrase'], *config['also_called']])
    return len(said) < 60 and bool(ASKED.fullmatch(said))


def _kind(tool):
    """What a step is, by the name of its tool. Nothing else of it is ever spoken."""
    name, details = str(tool.get('name')), tool.get('input') if isinstance(tool.get('input'), dict) else {}
    if name in ('Bash', 'PowerShell'):
        return 'testing' if _TESTS.search(str(details.get('command'))) else 'running'
    return KINDS.get(name, 'thinking')


def _at(entry):
    try:
        return datetime.fromisoformat(str(entry.get('timestamp'))).timestamp()
    except ValueError:
        return None

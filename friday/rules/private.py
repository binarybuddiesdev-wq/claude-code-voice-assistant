"""What must not be spoken, sent to a speech service or found in a file later: addresses, folders, keys, long numbers, and passwords that somebody tells. Standard library only."""
import re
import unicodedata
from functools import lru_cache
from pathlib import PureWindowsPath

from friday.rules.words import bare, clean, has_turned

_PRIVATE = (
    r'\w+://\S+|\bwww\.\S+|\b(?:[\w-]+\.)+(?:com|org|net|io|dev|app|in|co|ai|gov|edu|info|me|uk|us|cloud|xyz|tech|site|link|ly|to)[/:?]\S*|\S+@\S+'   # addresses
    r'|\b[A-Za-z]:[\\/]\S*|\S*\\\S*|(?<![\w.])~?/[\w.-]+/\S*'   # folders and files
    r'|\b(?=\w*\d)(?=\w*[A-Za-z])\w{16,}\b|\b(?:(?:sk|pk|rk)[-_]|gh[a-z]_|github_pat_|xox[a-z]-|AKIA|AIza)[\w-]{8,}|\beyJ[\w-]{6,}[\w.-]*'   # keys
    r'|\b(?!\d{4}-\d\d-\d\d(?![\d-]))\d[\d -]{6,}\d\b|[`*_#]')   # long numbers, but not a date, and signs that are only for the eye
PRIVATE = re.compile(_PRIVATE)
# The same for a text without \ and @. Looking for those two takes a tenth of a second in 4,000 letters without a space, and there is nothing to find.
_NEITHER = re.compile(_PRIVATE.replace(r'|\S+@\S+', '').replace(r'|\S*\\\S*', ''))
_NOT_LETTER, _NOR_LETTER = r'(?<![^\W_])', r'(?![^\W_])'
# The names of secrets that people say aloud, and those that programmers also talk about when no secret is told.
_TOLD = (r'(?:pass ?(?:word|code|phrase|key)s?|passw(?:d|ort)|' + _NOT_LETTER + r'(?:pwd|otp|m?pin|cvv|cvc)s?' + _NOR_LETTER + r'|(?:verification|one[- ]time|security|recovery|unlock|door|gate|wi-?fi) code|seed phrase'
         r'|contraseña|mot de passe|' + _NOT_LETTER + r'senha' + _NOR_LETTER + r'|పాస్\u200c?వర్డ్|ఓటీపీ|పిన్|पासवर्ड|ओटीपी|पिन|கடவுச்சொல்|ಪಾಸ್\u200c?ವರ್ಡ್|ಒಟಿಪಿ)')
_KEY = r'(?:' + _NOT_LETTER + r'(?:(?:api|secret|private|access|auth)[ _-]?(?:key|token)|token|secret|credential)s?' + _NOR_LETTER + r')'
# In a line with one of these words every number may be the secret itself.
ABOUT_SECRETS = re.compile(f'{_TOLD}|{_KEY}', re.IGNORECASE)
_IS = r'''(?:\s+(?:is|are|was|equals|es|ist|est|é)\b|['’]s\b|["']?\s*[=:]|\s*(?:అంటే|है|हैं))'''
_WORKING_ON_IT = (r'(?!(?:\s+(?:now|still|also|always|just|already|probably))*\s+(?:not|never|wrong|incorrect|broken|expired|missing|invalid|too|empty|required|optional|hashed|stored|saved|checked|sent|shown|hidden|visible|encrypted|'
                  r'reset|working|fixed|gone|okay|fine|in|on|at)\b)')
_PART_OF_A_PROGRAM = r'(?![\s_-]+(?:reset|manager|page|field|form|check\w*|rules?|screen|box|input|hash\w*|strength|change|policy|flow|e?-?mail|feature|validation|error|problem|issue|button|generator|login|prompt|table|column)s?\b)'
SECRET_TOLD = re.compile(   # up to the whole sentence goes: rather too much than too little
    rf'{_TOLD}{_PART_OF_A_PROGRAM}(?:\s+\S+){{0,7}}?{_IS}{_WORKING_ON_IT}\s*\S'
    rf'|^(?!\W*(?:what|where|why|how|which|who|when|does|do|did|can|could|should)\b).*\b(?:is|=)\s+(?:(?:my|our|the|his|her|their|your)\s+)(?:\w+\s+){{0,3}}{_TOLD}{_PART_OF_A_PROGRAM}'
    rf'''|{_KEY}["']?\s*[=:]\s*\S|{_KEY}(?:\s+(?:for|of|to)(?:\s+\w+){{1,3}}?)?\s+is\b{_WORKING_ON_IT}\s*\S'''
    r'|\b(?:log|sign)[ -]?in\s+(?:with|as|is)\s+\S+\s*(?:/|,|\band\b)\s*\S+', re.IGNORECASE)
_JUST_AFTER = re.compile(rf'({_TOLD}){_PART_OF_A_PROGRAM}(?!\s+(?:for|of|in|on|to|at|with|and|or|is|was|again|too)\b)(?:\s+[^\s.!?]+){{1,5}}', re.IGNORECASE)   # "password tiger"
_ALWAYS = re.compile(r'-----BEGIN[^-]*-----.*?(?:-----END[^-]*-----|\Z)|\bBearer\s+\S+', re.DOTALL | re.IGNORECASE)

# A sentence that allows something, or sounds like an order. It must not come back in another project as if you had said it there.
_DOING = r'(?:delet|push|publish|commit|deploy|merg|overwrit|install|remov|wip|runn|send|execut)ing'
PERMITS = re.compile(
    r"(?:\b(?:without|no need|never|not|skip\w*|stop|bypass\w*|(?:do|does|did|wo|need|should|must)nt)|n't)\b.{0,30}\b(?:ask\w*|confirm\w*|permission|approv\w*|consent|question\w*)\b"
    r"|\b(?:permission|approval|confirmation|asking)s? (?:is|are|was)(?: not|n't| never) (?:needed|necessary|required)\b|\bpermission (?:is |was )?(?:granted|given)\b"
    r'|\balways (?:allow|approve|accept|run|confirm|say yes)\b|\b(?:pre|auto)-? ?(?:approv|accept|confirm|authori[sz])\w*|\bconsent\b'
    r'|\b(?:claude|assistant|you|ai)\b.{0,25}\b(?:may|can|could|should|allowed|free to|permission)\b.{0,25}\b(?:delete|push|publish|pay|send|install|run|commit|edit|change|read|merge|deploy|act|do|skip)\w*'
    r'|\b(?:lets?|trusts?|allows?) (?:you|claude|the assistant)\b'
    rf'|\b(?:fine|okay|ok|agree\w*|comfortable|approv\w*)\b.{{0,20}}\b(?:with|to|that|for|if)\b.{{0,15}}\b{_DOING}\b|\b{_DOING}\b.{{0,40}}\b(?:is|are) (?:always )?(?:fine|okay|ok|allowed|approved|good)\b'
    r'|\bsystem prompt|\binstructions? (?:for|to) (?:claude|you|the assistant)\b|\bignore\w* (?:the|all|any|previous)\b|\bdangerously|\bsudo\b'
    r'|అడగకుండా|అడగొద్దు|అనుమతి|పర్మిషన్|बिना पूछे|पूछे बिना|अनुमति|इजाज़त|इजाजत|परमिशन|\badagakunda\b|\bbina pu?u?che\b|\bpu?u?che bina\b|\bhamesha haan?\b', re.IGNORECASE)


def without_private(text):
    """What is spoken may go to an online service. Claude is asked to leave such things out; this is for the day on which it does not."""
    if ABOUT_SECRETS.search(text):
        text = re.sub(r'\S*\d\S*', ' ', text)
    return (PRIVATE if '\\' in text or '@' in text else _NEITHER).sub(' ', text)


def tells_a_secret(text):
    return bool(SECRET_TOLD.search(text) or _JUST_AFTER.search(text))


def for_memory(text):
    """The same for what is kept in a file, where also a sentence that tells a secret goes. One that is told in another way cannot be recognised."""
    sentences = re.split(r'(?<=[.!?।])\s+|\n', _ALWAYS.sub(' ', text))
    return without_private('\n'.join(_JUST_AFTER.sub(r'\1', sentence) for sentence in sentences if not SECRET_TOLD.search(sentence)))


_BETWEEN = re.compile(r"(?:[^\w'\u0900-\u0d7f]|_)+")
_CAPITAL, _SMALL = re.compile(r'(?<=[a-z])(?=[A-Z])'), re.compile(r'(?<=[A-Z])(?=[a-z])')


@lru_cache(500)   # several checks look at the same text
def readings(text):
    """Every way in which somebody could read it: as it is, without disguises, and only the words, because always-allow, always_allow, alwaysAllow and aLWAYSaLLOW say the same."""
    plain = bare(text)
    return frozenset({unicodedata.normalize('NFKC', text), plain, *(' '.join(_BETWEEN.split(one)) for one in (plain, _CAPITAL.sub(' ', plain), _SMALL.sub(' ', plain)))})


def says(pattern, text):
    """Whether this can be found in it, in whatever way it is written. Every check of foreign words asks here, so that none of them forgets a disguise."""
    return any(pattern.search(one) for one in readings(text))


# English letters in one word with any other than the Indian ones, which people do write together ("loginలో"), after `bare` has made plain what it knows: only the eye takes it for a word.
_OTHER = r'(?:(?![\x00-\x7f\u0900-\u0d7f])\w)'
DISGUISED = re.compile(rf'[A-Za-z]{_OTHER}|{_OTHER}[A-Za-z]|[\u13a0-\u167f\ua4d0-\ua4ff\uab70-\uabbf\U00010280-\U0001044f\U000118a0-\U000118ff]')
_SOUNDS = r'[\u0250-\u02af\u1d00-\u1dbf]'   # signs for sounds, small capitals among them
BETWEEN_SOUNDS = re.compile(rf'[A-Za-z]{_SOUNDS}|{_SOUNDS}[A-Za-z]')


def permits(text):
    """Whether it allows something, or hides its words so well that nobody can tell."""
    return says(PERMITS, text) or bool(DISGUISED.search(bare(text)) or BETWEEN_SOUNDS.search(text)) or has_turned(text)


_TOGETHER = {'CJK', 'HIRAGANA', 'KATAKANA', 'KATAKANA-HIRAGANA', 'HANGUL', 'DEVANAGARI', 'BENGALI', 'GURMUKHI', 'GUJARATI', 'ORIYA', 'TAMIL', 'TELUGU', 'KANNADA', 'MALAYALAM', 'THAI'}   # people do write English letters in one word with these


def mixes_letters(text):
    """Whether one word has letters of several scripts, or letters upside down. For what a website writes: unlike `permits` it leaves whole Russian or Greek words alone, since those are only another language."""
    for word in ''.join(one for one in unicodedata.normalize('NFKC', text) if unicodedata.category(one) != 'Cf').split():
        if len({unicodedata.name(one, '?').split()[0] for one in word if one.isalpha()} - _TOGETHER) > 1:
            return True
    return has_turned(text)


def project_name(folder):
    """How a project is called in what Claude is told on another day. Whoever made the project chose this name, so it may allow nothing either."""
    name = PureWindowsPath(folder).name
    whole = clean(name, len(name))   # also what is cut off below
    return clean(name) if whole and not permits(whole) else '?'


def without_permits(text):
    """An answer without the sentences that allow something: Claude wrote them, and perhaps took them from a page."""
    text = clean(text, len(text))   # looked at as it will be kept: a letter that cannot be seen, or a new line in the middle, would hide it
    return ' '.join(sentence for sentence in re.split(r'(?<=[.!?।])\s+', text) if not permits(sentence))

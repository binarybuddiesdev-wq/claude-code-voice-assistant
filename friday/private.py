"""What must not be spoken, sent to a speech service or found in a file later: addresses, folders, keys, long numbers, and passwords that somebody tells. Standard library only."""
import re

PRIVATE = re.compile(
    r'\w+://\S+|\bwww\.\S+|\b(?:[\w-]+\.)+(?:com|org|net|io|dev|app|in|co|ai|gov|edu|info|me|uk|us|cloud|xyz|tech|site|link|ly|to)[/:?]\S*|\S+@\S+'   # addresses
    r'|\b[A-Za-z]:[\\/]\S*|\S*\\\S*|(?<![\w.])~?/[\w.-]+/\S*'   # folders and files
    r'|\b(?=\w*\d)(?=\w*[A-Za-z])\w{16,}\b|\b(?:(?:sk|pk|rk)[-_]|gh[a-z]_|github_pat_|xox[a-z]-|AKIA|AIza)[\w-]{8,}|\beyJ[\w-]{6,}[\w.-]*'   # keys
    r'|\b(?!\d{4}-\d\d-\d\d(?![\d-]))\d[\d -]{6,}\d\b|[`*_#]')   # long numbers, but not a date, and signs that are only for the eye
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


def without_private(text):
    """What is spoken may go to an online service. Claude is asked to leave such things out; this is for the day on which it does not."""
    if ABOUT_SECRETS.search(text):
        text = re.sub(r'\S*\d\S*', ' ', text)
    return PRIVATE.sub(' ', text)


def tells_a_secret(text):
    return bool(SECRET_TOLD.search(text) or _JUST_AFTER.search(text))


def for_memory(text):
    """The same for what is kept in a file, where also a sentence that tells a secret goes. One that is told in another way cannot be recognised."""
    sentences = re.split(r'(?<=[.!?।])\s+|\n', _ALWAYS.sub(' ', text))
    return without_private('\n'.join(_JUST_AFTER.sub(r'\1', sentence) for sentence in sentences if not SECRET_TOLD.search(sentence)))

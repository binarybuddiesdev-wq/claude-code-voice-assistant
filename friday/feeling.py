"""How a spoken line should sound, and in which language it is. Claude puts one sign in front of the line; every voice makes of it what it can. Standard library only."""
import re

# sign: (name, faster by per cent, higher by hertz, sound that the lively voice makes first)
SIGNS = {'😄': ('happy', 5, 10, ''), '😂': ('joking', 4, 12, '<laugh>'), '😌': ('calm', -8, -4, ''), '😮': ('surprised', 3, 16, ''), '😔': ('sorry', -9, -8, '<sigh>')}
PLAIN = ('plain', 0, 0, '')
PICTURES = re.compile('[\u2190-\u21ff\u2300-\u27bf\u2b00-\u2bff\ufe0f\U0001f000-\U0001faff]')   # signs that no voice should read out
SCRIPTS = {'hindi': '\u0900-\u097f', 'tamil': '\u0b80-\u0bff', 'telugu': '\u0c00-\u0c7f', 'kannada': '\u0c80-\u0cff', 'bengali': '\u0980-\u09ff', 'gujarati': '\u0a80-\u0aff', 'malayalam': '\u0d00-\u0d7f',
           'arabic': '\u0600-\u06ff', 'russian': '\u0400-\u04ff', 'japanese': '\u3040-\u30ff', 'korean': '\uac00-\ud7af', 'chinese': '\u4e00-\u9fff'}
EUROPEAN = '¿¡À-ÖØ-öø-ſ'   # Latin letters and signs that English does not use
# Words that nearly every English line has, and the other languages with Latin letters do not.
ENGLISH = re.compile(r'(?i)\b(?:the|and|you|your|it|i|my|we|of|with|that|this|are|was|have|has|here|to|for|not|done|works?|café|résumé|naïve)\b')


def split(text):
    """(how it should sound, the words alone)"""
    first = re.match(r'\s*([^\w\s])', text)
    how = SIGNS.get(first[1], PLAIN) if first else PLAIN
    return how, re.sub(r'\s+', ' ', PICTURES.sub(' ', re.sub(r'</?\w+>', ' ', text))).strip()


def language_of(text, usual):
    """The language of a line, by its letters, as far as a voice needs to know it. English words between Telugu ones are normal, so any other script counts for more than Latin letters. `usual` without any letter."""
    counts = {language: len(re.findall(f'[{letters}]', text)) for language, letters in SCRIPTS.items()}
    most = max(counts, key=counts.get)
    if counts['japanese']:   # it is written with Chinese signs, too
        return 'japanese'
    if counts[most]:
        return most
    if sum(bool(re.search(f'[{EUROPEAN}]', word)) for word in text.split()) > len(ENGLISH.findall(text)):   # a name such as Zoë in an English line does not change the voice
        return 'european'
    return 'english' if re.search('[A-Za-z]{2}', text) else usual

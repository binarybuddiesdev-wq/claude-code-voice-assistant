"""What is right in the browser of the app: what an address is, which website it belongs to, where Claude may go by itself, and how a page is told to Claude. Websites choose most of these words."""
import re

from friday.rules import private, shells
from friday.rules.words import clean

ENGINES = {'google': 'https://www.google.com/search?q=', 'bing': 'https://www.bing.com/search?q=', 'duckduckgo': 'https://duckduckgo.com/?q='}
LONGEST, LONGEST_TITLE, LONGEST_READ, LONGEST_LINE = 1900, 80, 16_000, 400   # letters: of an address, a title, one look at a page, and one line of it
BLANK = 'about:blank'
_HOST = re.compile(r'(?i)(https?)://(\[[0-9a-f:.]+\]|[a-z0-9_.-]+)(?::(\d{1,5}))?(?=[/?#]|$)')   # a name with an @ before it fits nothing here: it could look like another website
_NAME = r'(?:[^\s/?#:@.]+\.)+[^\W\d_][^\s/?#:@.]*[^\W_]'   # shop.example, with a last part that is no number
_NUMBERS = r'\d{1,3}(?:\.\d{1,3}){3}'
_SAFE = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~:/?#[]@!$&'()*+,;=%")


def _written(text, safe=_SAFE):
    """Other letters as an address has them: %E0%B0%85."""
    return ''.join(one if one in safe else ''.join(f'%{byte:02X}' for byte in one.encode('utf-8', 'replace')) for one in text)


def _with_plain_host(text):
    """A name such as bücher.example as the internet knows it: xn--bcher-kva.example. '' when it cannot be one."""
    begin, host, rest = re.match(r'(?i)(https?://)([^/?#]*)(.*)', text, re.S).groups()
    try:
        return begin.lower() + (host if host.isascii() else host.encode('idna').decode('ascii')) + _written(rest)
    except UnicodeError:
        return ''


def link(words):
    """An address that is written out, or ''."""
    found = _with_plain_host(words) if re.fullmatch(r'(?i)https?://\S+', words) else ''
    return found if shells.address(found) and site(found) else ''


def address(words, engine='google'):
    """Where to go for what was typed: an address, or a search for the words. '' for nothing. Only http and https come out, never a file, a script or a program."""
    words = ' '.join(str(words).split())[:LONGEST]
    if not words:
        return ''
    found = link(words)
    if found:
        return found
    if re.match(rf'(?i)(?:[a-z0-9-]+\.)*localhost(?::\d+)?(?:[/?#]\S*)?$|(?:{_NUMBERS}|\[[0-9a-f:.]+\])(?::\d+)?(?:[/?#]\S*)?$|[a-z0-9-]+:\d{{2,5}}(?:[/?#]\S*)?$', words):
        found = _with_plain_host(f'http://{words}')
    elif re.match(rf'(?i){_NAME}(?::\d+)?(?:[/?#]\S*)?$', words):
        found = _with_plain_host(f'https://{words}')
    if found and shells.address(found) and site(found):
        return found
    return ENGINES.get(engine, ENGINES['google']) + _written(words, _SAFE - set("%&#+=?/:;@$,[]!'()*"))


def site(url):
    """The website of an address as the browser wrote it: example.com, or '' when it is none. Without www., because both are the same website for you. Any other name before it counts as a website of its own."""
    found = _HOST.match(str(url))
    return found[2].lower().rstrip('.').removeprefix('www.') if found else ''


def is_here(url):
    """A page of a program on this computer, such as the project you work on."""
    name = site(url)
    return name in ('localhost', '127.0.0.1', '[::1]') or name.endswith('.localhost')


def may_open(url):
    """What the browser shows at all. Not your files, and no pages of the browser itself."""
    return str(url) == BLANK or bool(site(url)) or str(url).startswith('blob:http')


def may_claude(url, allowed):
    """Whether Claude may go there without asking. `allowed`: the websites that you allowed. Not certain means no."""
    return str(url) == BLANK or is_here(url) or bool(site(url)) and site(url) in allowed


def is_site(text):
    """Whether this can stand in the list of websites that you allowed for always."""
    return isinstance(text, str) and bool(text) and site(f'https://{text}') == text


def in_the_field(url):
    """(what stands in the address box, its sign: find, home, lock or open)"""
    for begin in ENGINES.values():
        if str(url).startswith(begin):
            asked = re.split('[&#]', str(url)[len(begin):])[0].replace('+', ' ')
            return clean(_read(asked), 200), 'find'
    if not site(url):
        return '', 'find'
    short = re.sub(r'^https?://(www\.)?', '', str(url))
    return short.removesuffix('/') if short.count('/') == 1 else short, 'home' if is_here(url) else 'lock' if str(url).startswith('https:') else 'open'


def _read(text):
    parts = re.split('%([0-9A-Fa-f]{2})', text)
    return b''.join(bytes([int(part, 16)]) if i % 2 else part.encode('utf-8', 'replace') for i, part in enumerate(parts)).decode('utf-8', 'replace')


def title(words, url):
    return clean(str(words), LONGEST_TITLE) or in_the_field(url)[0][:LONGEST_TITLE] or 'New page'


# What Claude does on a page

KEYS = {'Enter': 13, 'Tab': 9, 'Escape': 27, 'Backspace': 8, 'Delete': 46, 'ArrowUp': 38, 'ArrowDown': 40, 'ArrowLeft': 37, 'ArrowRight': 39, 'PageUp': 33, 'PageDown': 34, 'Home': 36, 'End': 35, 'Space': 32}
WRITTEN_IN = {'textbox', 'searchbox', 'combobox', 'spinbutton'}
HIDDEN = 'filled in by the user'   # in place of a password, a code or the number of a card
ACTIVE = {'button', 'link', 'textbox', 'searchbox', 'combobox', 'checkbox', 'radio', 'switch', 'tab', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'option', 'slider', 'spinbutton', 'listbox', 'treeitem'}
_SAYS_NOTHING = {'generic', 'none', 'presentation', 'InlineTextBox', 'LineBreak', 'RootWebArea', 'ListMarker', 'paragraph', 'Section'}
# Only the short words need to stand alone: cardcvv, ibannumber. No such list is ever complete, so `holds_a_card` looks at what stands in a field, too.
_SECRET_FIELD = re.compile(r'(?i)pass ?(word|wd|code|phrase)|one.?time.?(code|password)|cvv|cvc|iban|(security|verification|authenti\w*)[ _-]?code|\b(otp|totp|2fa|mfa|pin|csc)\b'
                           r'|\bcc([ _-]|num|no\b|nr\b|exp|name|type|cs[cv]|month|year)|card[ _-]?(num|holder|exp|pin|code|n[or]\b)'
                           r'|otp[ _-]?(code|value|input|field|num)|(sms|e?mail|login|user|phone|mobile)[ _-]?otp\b|\bpin[ _-]?(code|num|no\b)|(user|card|atm|login|bank|new|old|my)[ _-]?pin\b')
_TEXT_FIELDS = {'text', 'search', 'email', 'url', 'tel', 'number', 'date', 'time', 'month', 'week', 'datetime-local', ''}


def _names_a_secret(words):
    return private.says(_SECRET_FIELD, str(words)) or private.mixes_letters(str(words))


def is_secret(tag, about, label=''):
    """Whether a field is for a password, a code or a payment. Claude never writes there; you do. `about`: its attributes, as the browser itself knows them; `label`: what it is called for you, which can stand beside it."""
    if str(tag).lower() == 'input' and str(about.get('type', '')).lower() not in _TEXT_FIELDS:
        return True   # a password, a file, and whatever kind comes later
    return any(map(_names_a_secret, (label, *(about.get(part, '') for part in ('autocomplete', 'name', 'id', 'placeholder', 'aria-label')))))


def _adds_up(digits):
    """The check that every card number passes (Luhn)."""
    return sum(sum(divmod(int(one) * (1 + at % 2), 10)) for at, one in enumerate(reversed(digits))) % 10 == 0


def holds_a_card(text):
    """Whether the number of a card stands in it, in whatever groups, also with something before or behind it."""
    for run in re.findall(r'\d+(?:[\W_]{1,3}\d+)*', str(text)):
        groups = re.findall(r'\d+', run)
        for first in range(len(groups)):
            number = ''
            for group in groups[first:]:
                number += group
                if len(number) > 19:
                    break
                if len(number) >= 13 and 2 <= int(number[0]) <= 6 and _adds_up(number):
                    return True
    return False


def _value(node, part):
    found = node.get(part)
    return clean(str(found.get('value', '')), LONGEST_LINE) if isinstance(found, dict) else ''


def _state(node):
    known = {one.get('name'): (one.get('value') or {}).get('value') for one in node.get('properties') or []}
    said = [word for word in ('disabled', 'checked', 'selected', 'expanded', 'required') if known.get(word) in (True, 'true', 'mixed')]
    return f' ({", ".join(said)})' if said else ''


def _one_line(node, number):
    """How one thing on the page is told, or '' when it says nothing."""
    role, name, value = _value(node, 'role'), _value(node, 'name'), _value(node, 'value')
    if value and (_names_a_secret(name) or holds_a_card(value)):
        value = HIDDEN
    if number:
        return f'[{number}] {role} "{name}"' + (f' = "{value}"' if value and value != name else '') + _state(node)
    if node.get('ignored') or role in _SAYS_NOTHING or not name:
        return value if value == HIDDEN else ''
    return name if role == 'StaticText' else f'{role} "{name}"'


def label(node):
    """What a field is called for you."""
    return _value(node, 'name')


def holds(node):
    """All that stands in a field, not cut to a line."""
    return str((node.get('value') or {}).get('value', ''))


def filled(nodes):
    """The fields in which something may stand. Whoever reads the page asks for their attributes first, and puts HIDDEN into those that are secret."""
    return [node for node in nodes if (_value(node, 'value') or node.get('childIds')) if _value(node, 'role') in WRITTEN_IN or _value(node, 'value') and _is_an_editor(node)]


def _is_an_editor(node):
    """A part of the page in which you can write, although it does not call itself a field."""
    return any(one.get('name') == 'editable' for one in node.get('properties') or [])


def _without_what_is_in_fields(nodes):
    """The words in a field are told once, on its own line, where they may be hidden. They stand below it a second time."""
    known, gone = {node['nodeId']: node for node in nodes}, set()
    fields = [node for node in filled(nodes) if _value(node, 'role') in WRITTEN_IN or _value(node, 'value') == HIDDEN]   # an editor is read by the words in it
    waiting = [child for node in fields if _value(node, 'value') or _names_a_secret(_value(node, 'name')) for child in node.get('childIds') or []]
    while waiting:
        node = known.get(waiting.pop())
        if node and node['nodeId'] not in gone and _value(node, 'role') not in ('listbox', 'option'):   # what can be chosen is no secret
            gone.add(node['nodeId'])
            waiting += node.get('childIds') or []
    return [node for node in nodes if node['nodeId'] not in gone]


def outline(nodes):
    """(the page in lines, {number: which thing on the page}, whether that is all of it). `nodes`: what the browser tells a screen reader, so only what can really be read there."""
    nodes = _without_what_is_in_fields(nodes)
    known = {node['nodeId']: node for node in nodes}
    waiting, lines, things, long = [(node['nodeId'], 0, '') for node in reversed(nodes) if node.get('parentId') not in known], [], {}, 0
    seen = set()
    while waiting:
        at, deep, above = waiting.pop()
        node = known.get(at)
        if node is None or at in seen:
            continue
        seen.add(at)
        active = not node.get('ignored') and _value(node, 'role') in ACTIVE and node.get('backendDOMNodeId')
        line = _one_line(node, len(things) + 1 if active else 0)
        if line and not (line == above or not active and above and line in above):   # a button says its own words again inside
            if long + len(line) > LONGEST_READ:
                return '\n'.join(lines), things, False
            if active:
                things[len(things) + 1] = node['backendDOMNodeId']
            lines.append('  ' * min(deep, 6) + line)
            long += len(lines[-1]) + 1
            above, deep = line, deep + 1
        waiting += [(child, deep, above) for child in reversed(node.get('childIds') or [])]
    return '\n'.join(lines), things, True


_PAYS = re.compile(r'\b(pay|buy|purchase|donate|place (your |the )?order|order now|checkout|check out|complete (your |the )?order|transfer|send money|subscribe)\b', re.I)


def pays(name):
    """Whether a click there could spend your money. A second net behind your own look at the page; it knows English words only."""
    return private.says(_PAYS, str(name)) or private.mixes_letters(str(name))

/* How many places a letter takes in a terminal, and how Indian scripts are drawn there. The program in the terminal, Windows' console and this page must count alike: otherwise letters land on top of others and old ones stay. */
const letters = (() => {
  const WIDE = [[0x1100, 0x115f], [0x2329, 0x232a], [0x2e80, 0x303e], [0x3041, 0x4dbf], [0x4e00, 0xa4cf], [0xa960, 0xa97c], [0xac00, 0xd7a3], [0xf900, 0xfaff], [0xfe10, 0xfe19], [0xfe30, 0xfe6b], [0xff01, 0xff60], [0xffe0, 0xffe6],
    [0x16fe0, 0x18dff], [0x1aff0, 0x1b2ff], [0x1f200, 0x1f265], [0x20000, 0x3fffd]];
  const INDIAN = /[\u0900-\u0dff]/, WORD = /[\u0900-\u0dff][\u0900-\u0dff\u200c\u200d]+/g, ONE_WORD = /^[\u0900-\u0dff][\u0900-\u0dff\u200c\u200d]*$/;
  const TIES = [0x94d, 0x9cd, 0xacd, 0xb4d, 0xc4d, 0xd4d];   // the sign that ties two consonants into one letter, in those scripts where Unicode counts them as one
  const TIED = 1, JOINER = 2;
  const known = new Map();
  /** 0, 1 or 2 places for one sign; 3: a vowel sign with a place of its own */
  function kind(code) {
    if (code < 0x300) return 1;
    if (!known.has(code)) {
      const sign = String.fromCodePoint(code);
      known.set(code, /[\p{Mn}\p{Me}\u200b-\u200f\u2060-\u2064\ufeff\u{1f3fb}-\u{1f3ff}]/u.test(sign) ? 0 : /\p{Mc}/u.test(sign) ? 3 : /\p{Emoji_Presentation}/u.test(sign) || WIDE.some(([from, to]) => code >= from && code <= to) ? 2 : 1);
    }
    return known.get(code);
  }
  const value = (state, width, joins) => state << 3 | width << 1 | (joins ? 1 : 0);
  /** Windows' own console: every sign stands alone. */
  const single = {version: 'single', wcwidth: code => { const k = kind(code); return k == 2 || code >= 0x1f3fb && code <= 0x1f3ff ? 2 : code < 32 ? 0 : 1; }, charProperties: code => value(0, single.wcwidth(code), false)};
  /** The newer console and Claude Code: a letter with all its signs is one, at most two places wide. */
  const whole = {
    version: 'whole',
    wcwidth: code => code < 32 ? 0 : Math.min(2, kind(code) == 3 ? 1 : kind(code)),
    charProperties(code, before) {
      const k = kind(code), width = whole.wcwidth(code), had = before >> 1 & 3, state = before >> 3;
      const joins = before != 0 && (k == 0 || k == 3 || state == JOINER && k == 2 || state == TIED && /\p{Lo}/u.test(String.fromCodePoint(code)) && INDIAN.test(String.fromCodePoint(code)));
      const next = TIES.includes(code) ? TIED : code == 0x200d ? (state == TIED ? TIED : JOINER) : k == 0 ? state : 0;
      return value(next, joins ? code == 0xfe0f ? 2 : Math.min(2, had + width) : width, joins);
    },
  };
  function places(text, count) {
    let all = 0, before = 0;
    for (const sign of text) { const now = count.charProperties(sign.codePointAt(0), before); all += (now >> 1 & 3) - (now & 1 ? before >> 1 & 3 : 0); before = now; }
    return all;
  }

  const paper = document.createElement('canvas').getContext('2d'), sizes = new Map();
  function natural(text, font) {
    const key = font + text;
    if (!sizes.has(key)) { if (sizes.size > 5000) sizes.clear(); paper.font = font; sizes.set(key, paper.measureText(text).width); }
    return sizes.get(key);
  }
  /* The terminal is drawn by the graphics card (xterm-webgl.js, as in VS Code), which has blocks and lines drawn edge to edge. It writes each word once on a canvas of its own. There a word of an Indian script gets the room that its letters have together, and the browser makes it narrower when it does not fit. */
  function narrow() {
    const pen = CanvasRenderingContext2D.prototype, write = pen.fillText;
    if (write.narrow) return;
    pen.fillText = function (text, x, y, ...room) {
      if (room.length || this == paper || !ONE_WORD.test(text)) return write.call(this, text, x, y, ...room);
      return write.call(this, text, x, y, places(text, whole) * Math.floor(this.measureText('W').width));
    };
    pen.fillText.narrow = true;
  }
  /** The same without a graphics card, where every word is a piece of the page. */
  function drawn(T, from, to) {
    const rows = T.element?.querySelector('.xterm-rows')?.children, one = T.element?.querySelector('.xterm-screen')?.clientWidth / T.cols, count = T.unicode.activeVersion == 'whole' ? whole : single;
    for (let y = from; rows && y <= to; y++) for (const span of rows[y]?.children ?? []) {
      const text = span.textContent;
      if (!INDIAN.test(text)) continue;
      const room = places(text, count) * one, bold = span.classList.contains('xterm-bold') ? 'bold ' : '', needs = natural(text, `${bold}${T.options.fontSize}px ${T.options.fontFamily}`);
      span.style.letterSpacing = '0';
      if (needs <= room) span.style.width = `${room}px`;
      else span.style.cssText += `;width:${needs}px;transform:scaleX(${room / needs});transform-origin:0 0;margin-right:${room - needs}px`;
    }
  }
  function begin(T) {
    narrow();
    T.unicode.register(single); T.unicode.register(whole); T.unicode.activeVersion = 'single';
  }
  function opened(T) {   // only then it can draw
    T.registerCharacterJoiner(text => [...text.matchAll(WORD)].map(word => [word.index, word.index + word[0].length]));
    T.onRender(({start, end}) => drawn(T, start, end));
  }
  return {begin, opened, count: (T, all) => { const version = all ? 'whole' : 'single'; if (T.unicode.activeVersion != version) T.unicode.activeVersion = version; }, places, single, whole};
})();

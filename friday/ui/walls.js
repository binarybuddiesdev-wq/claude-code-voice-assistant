// The pictures behind a terminal: three that are drawn here, and yours. Each picture of yours is drawn anew before it is kept, so nothing else that was in the file is kept with it, such as the place where a photo was taken.
const walls = (() => {
  const WIDE = 1600, HIGH = 1000, SMALL = [192, 120], LARGEST = 6e6;   // LARGEST in bytes, as in logic/terminals.py
  const canvas = (wide, high) => { const c = Object.assign(document.createElement('canvas'), {width: wide, height: high}); return [c, c.getContext('2d')]; };

  /** How bright it is, 0 to 1. That decides how much it is darkened, so that the text can always be read. */
  function brightness(picture) {
    const [c, x] = canvas(24, 24);
    x.drawImage(picture, 0, 0, 24, 24);
    const dots = x.getImageData(0, 0, c.width, c.height).data;
    let sum = 0;
    for (let i = 0; i < dots.length; i += 4) sum += .2126 * dots[i] + .7152 * dots[i + 1] + .0722 * dots[i + 2];
    return sum / 576 / 255;
  }
  const darkness = light => Math.round(Math.min(85, 35 + light * 75));
  function thumb(picture) {
    const [c, x] = canvas(...SMALL), k = Math.max(SMALL[0] / picture.width, SMALL[1] / picture.height);
    x.drawImage(picture, (SMALL[0] - picture.width * k) / 2, (SMALL[1] - picture.height * k) / 2, picture.width * k, picture.height * k);
    return c.toDataURL('image/jpeg', .86);
  }

  function hills(x, colour, height) { x.fillStyle = colour; x.beginPath(); x.moveTo(0, HIGH); for (let i = 0; i <= WIDE; i += 8) x.lineTo(i, height(i)); x.lineTo(WIDE, HIGH); x.fill(); }
  function sky(x, end, ...colours) { const g = x.createLinearGradient(0, 0, 0, end); colours.forEach(([at, colour]) => g.addColorStop(at, colour)); x.fillStyle = g; x.fillRect(0, 0, WIDE, HIGH); }
  const SAMPLES = {
    Aurora(x) {
      sky(x, HIGH, [0, '#050b24'], [1, '#0c3340']); x.fillStyle = '#fff';
      for (let i = 0; i < 260; i++) { x.globalAlpha = (i * 37 % 100) / 130; x.fillRect(i * 613 % WIDE, i * 397 % (HIGH * .8), 2, 2); }
      x.globalAlpha = 1; x.filter = 'blur(34px)';
      ['#2ff0a5', '#33c9e8', '#8d6bff'].forEach((colour, n) => {
        for (let i = 0; i < WIDE; i += 9) {
          const y = 300 + n * 85 + Math.sin(i / 190 + n * 1.7) * 95 + Math.sin(i / 70 + n) * 24, h = 250 + Math.sin(i / 43 + n * 2) * 90, light = x.createLinearGradient(0, y - h, 0, y + 40);
          light.addColorStop(0, colour + '00'); light.addColorStop(.8, colour + '5c'); light.addColorStop(1, colour + '00'); x.fillStyle = light; x.fillRect(i, y - h, 16, h + 40);
        }
      });
      x.filter = 'none'; hills(x, '#030812', i => HIGH * .82 - Math.abs(Math.sin(i / 230) * 120 + Math.sin(i / 61) * 28));
    },
    Dunes(x) {
      sky(x, HIGH * .7, [0, '#5b3a78'], [.6, '#e0805e'], [1, '#ffd29a']); x.fillStyle = '#fff1cf'; x.beginPath(); x.arc(1130, 430, 70, 0, 7); x.fill();
      ['#c46a4e', '#9a4a48', '#6b3145', '#3b1c33'].forEach((colour, n) => hills(x, colour, i => 520 + n * 115 + Math.sin(i / (330 - n * 30) + n * 2.1) * 70 + Math.sin(i / 140 + n) * 18));
    },
    'City lights'(x) {
      x.fillStyle = '#0a0d1c'; x.fillRect(0, 0, WIDE, HIGH); x.globalCompositeOperation = 'lighter';
      const colours = ['#ff9a4d', '#ffcf6b', '#ff5470', '#5aa0ff', '#8d6bff'];
      let seed = 11;
      const next = () => (seed = seed * 16807 % 2147483647) / 2147483647;
      for (let i = 0; i < 120; i++) { const r = 14 + next() * next() * 80, at = next() * WIDE, down = HIGH * (.3 + .62 * Math.sqrt(next()) * next() + .12 * next()); x.globalAlpha = .08 + next() * .26; x.fillStyle = colours[i * 7 % 5]; x.beginPath(); x.arc(at, down, r, 0, 7); x.fill(); }
    },
  };
  const drawn = Object.keys(SAMPLES).map((name, i) => ({id: `sample-${i + 1}`, name, own: false}));
  let list = [...drawn];

  function draw(sample) {   // only when somebody looks at it
    const [c, x] = canvas(WIDE, HIGH);
    SAMPLES[sample.name](x); sample.light = brightness(c);
    return {large: c.toDataURL('image/jpeg', .86), small: thumb(c)};
  }
  async function fetched(one, small) { const answer = await ask('wall', one.id, small); return answer?.data ? 'data:image/jpeg;base64,' + answer.data : ''; }
  /** The picture as an address for the page. `small`: for the row of tiles. */
  function show(one, small = false) {
    if (!one.own) { const both = one.both ??= draw(one); return Promise.resolve(small ? both.small : both.large); }
    return one[small ? 'little' : 'big'] ??= fetched(one, small);
  }

  /** One picture of yours: only real pictures, never larger than a screen. */
  async function take(file) {
    if (!/^image\/(png|jpeg|webp|gif|bmp|avif)$/.test(file.type)) throw Error('This is not a picture I can use. Choose a JPG, PNG or WebP.');
    if (file.size > 4e7) throw Error('This picture is larger than 40 MB. Choose a smaller one.');
    let picture;
    try { picture = await createImageBitmap(file); } catch { throw Error('This picture cannot be opened. It may be damaged.'); }
    const k = Math.min(1, 2560 / picture.width, 1600 / picture.height), [c, x] = canvas(Math.max(1, Math.round(picture.width * k)), Math.max(1, Math.round(picture.height * k)));
    x.drawImage(picture, 0, 0, c.width, c.height); picture.close();
    let quality = .88, large = c.toDataURL('image/jpeg', quality);
    while (large.length * .75 > LARGEST && quality > .4) large = c.toDataURL('image/jpeg', quality -= .15);
    const small = thumb(c), light = brightness(c), name = file.name.replace(/\.\w+$/, '').slice(0, 40), bare = url => url.slice(url.indexOf(',') + 1);
    const answer = await ask('wall_add', name, light, bare(large), bare(small));
    if (!answer?.id) throw Error(answer?.problem ?? 'The picture could not be kept.');
    const one = {id: answer.id, name: name || 'Your picture', own: true, light, big: Promise.resolve(large), little: Promise.resolve(small)};
    list.push(one);
    return one;
  }
  return {
    get list() { return list; }, show, take, darkness,
    known(own) { const before = new Map(list.map(one => [one.id, one])); list = [...drawn, ...own.map(one => before.get(one.id) ?? {...one, own: true})]; },
    find: id => list.find(one => one.id == id),
    ready(one) { if (!one.own) show(one); return one; },   // how bright a drawn one is can be said once it is drawn
    forget(one) { list = list.filter(other => other != one); return ask('wall_gone', one.id); },
  };
})();

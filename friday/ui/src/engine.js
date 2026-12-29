// The voice engine: 168 blades of glass in a sky that changes with what happens. Built into ../engine.js, see docs/HOW-IT-WORKS.md.
// It knows nothing of the page. The page tells it a state, a place, how loud it is, and when to draw.
import * as T from 'three';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {ShaderPass} from 'three/addons/postprocessing/ShaderPass.js';
import {FXAAShader} from 'three/addons/shaders/FXAAShader.js';
import {Pass, FullScreenQuad} from 'three/addons/postprocessing/Pass.js';
import {toCreasedNormals} from 'three/addons/utils/BufferGeometryUtils.js';

// For each state the top of the sky and its horizon, two lamps, the glow, and how fast the rings turn
const STATES = {
  waiting: [['#081b45', '#5f8bd0'], ['#ffffff', '#8fb8ff'], '#dbe9ff', .05],
  listening: [['#4a0a2c', '#f0744a'], ['#ffd9b0', '#ff4f86'], '#ffb27a', .09],
  thinking: [['#101c58', '#8f74ec'], ['#c9e2ff', '#7d6bff'], '#a9c0ff', .55],
  speaking: [['#04323c', '#3fc9a6'], ['#f2ffe9', '#2fd6c4'], '#b9ffe4', .14],
  asking: [['#42260a', '#dba03f'], ['#fff2cf', '#ffb648'], '#ffdf9e', .05],
  paused: [['#141c30', '#66758f'], ['#c3cedf', '#7f8ea8'], '#8794ab', 0],
  off: [['#16181d', '#4a4f59'], ['#8b93a1', '#5a616e'], '#3a3f48', 0],
};
const RESTING = ['paused', 'off'];
const PAST = 512, SECOND = 60;   // the last eight seconds of the voice, sixty times a second
const color = hex => new T.Color(hex), vector = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z);
const ease = x => x < 0 ? 0 : x > 1 ? 1 : x < .5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2;
const bumps = p => Math.sin(p.x * 3.1 + 1) * Math.cos(p.y * 2.7 + 2) + .6 * Math.sin(p.z * 4.3 + p.x * 2) + .4 * Math.cos(p.y * 6.1 - p.z * 3);

const SKY = `uniform vec3 a,b,g;uniform float t,e;
vec3 sky(vec3 p){float w=.05*sin(p.x*3.+t*.12)+.035*sin(p.x*7.-t*.09+p.z*4.);float h=smoothstep(.34,-.3,p.y+w);vec3 c=mix(a,b,pow(h,1.6));float d=distance(p,normalize(vec3(.16,-.02,-1.)));return c+g*(.32+.35*e)*exp(-d*d*16.);}`;
// Glass without drawing the scene twice: the way of the light is worked out for red, green and blue alone, through the blade into the sky and into the lamps of a photo studio.
const GLASS_POINT = `attribute float amp;varying vec3 n,v;varying float y,m;
void main(){mat4 k=modelMatrix*instanceMatrix;vec4 w=k*vec4(position,1.);mat3 q=mat3(instanceMatrix);n=mat3(modelMatrix)*(q*(normal/vec3(dot(q[0],q[0]),dot(q[1],q[1]),dot(q[2],q[2]))));v=w.xyz-cameraPosition;y=position.y;m=amp;gl_Position=projectionMatrix*viewMatrix*w;}`;
const GLASS_LIGHT = SKY + `uniform vec3 l1,l2;uniform float on;varying vec3 n,v;varying float y,m;
float box(vec3 d,vec3 at,vec3 up,vec2 s,float soft){vec3 z=normalize(at),x=normalize(cross(up,z)),q=vec3(dot(d,x),dot(d,cross(z,x)),dot(d,z));vec2 p=abs(q.xy/max(q.z,.05))-s;return q.z>0.?smoothstep(soft,-soft,max(p.x,p.y)):0.;}
vec3 studio(vec3 d){float c=cos(t*.1),s=sin(t*.1);d.xz=mat2(c,s,-s,c)*d.xz;return l1*(3.4*box(d,vec3(-.8,.5,.5),vec3(0,1,0),vec2(.16,1.1),.05)+2.4*box(d,vec3(.1,1.,.25),vec3(0,0,1),vec2(.9,.16),.05)+1.7*box(d,vec3(.3,.2,-1.),vec3(0,1,0),vec2(.05,1.3),.03))+l2*(2.6*box(d,vec3(.9,-.1,.4),vec3(0,1,0),vec2(.22,.8),.12)+1.2*box(d,vec3(-.3,-1.,.3),vec3(0,0,1),vec2(1.2,.2),.1));}
void main(){vec3 V=normalize(v),K=normalize(n);if(dot(K,V)>0.)K=-K;float c=-dot(K,V),f=.04+.96*pow(1.-c,5.);vec3 o;
for(int i=0;i<3;i++){float ior=1.34+.075*float(i);vec3 q=refract(V,K,1./ior);q=normalize(q-K*.34*(1.-c));vec3 x=sky(q);x=pow(x,vec3(1.45))*1.12+studio(q)*.6;o[i]=x[i];}
vec3 film=.5+.5*cos(6.2832*(vec3(0.,.33,.67)+c*1.5+y*.35));o*=mix(vec3(1.),.5+1.05*film,.5*(1.-c));o*=1.-.42*pow(1.-c,2.);
o+=(sky(reflect(V,K))*.8+studio(reflect(V,K)))*f*on+studio(reflect(V,K))*.2*on;o+=g*m*(1.5*exp(-y*3.4)+.12)*on;gl_FragColor=vec4(o,1.);}`;
const DUST_POINT = `attribute vec4 s;uniform float t,e,px,f;varying float v;
vec3 n(vec3 p){return vec3(sin(p.y*1.7+t*.31)+cos(p.z*2.3-t*.23),sin(p.z*1.9-t*.27)+cos(p.x*2.1+t*.19),sin(p.x*1.6+t*.21)+cos(p.y*2.7-t*.33));}
void main(){float a=s.x*6.2832+t*(.05+.16*s.z),r=mix(1.1,4.8,pow(s.y,1.7));vec3 p=vec3(cos(a)*r,sin(a)*r,(s.w-.5)*(1.+r*.8));p+=n(p*.8)*.3*(1.+e*1.6);p+=n(p*2.1+4.)*.09;p*=1.+(1.-f)*1.4;
vec4 q=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*q;v=(.25+.75*s.z)*(.35+e*.9)*smoothstep(5.4,1.6,r);gl_PointSize=px*(8.+26.*pow(s.w,6.))/-q.z;}`;
const PANES = 12;   // as many pieces of frosted glass can lie over the picture
const LENS = `uniform sampler2D tDiffuse,soft;uniform float k,t;uniform vec2 size;uniform vec4 panes[${PANES}],looks[${PANES}];varying vec2 u;
void main(){vec2 d=u-.5;float r=dot(d,d);vec2 o=d*r*(.012+k*.04);vec3 c=vec3(texture2D(tDiffuse,u-o).r,texture2D(tDiffuse,u).g,texture2D(tDiffuse,u+o).b);float n=fract(52.9829189*fract(dot(gl_FragCoord.xy+mod(t*60.,64.)*5.588,vec2(.06711056,.00583715))));c+=(n-.5)*.022;c=mix(vec3(dot(c,vec3(.2126,.7152,.0722))),c,1.16);
vec2 at=vec2(u.x,1.-u.y)*size;for(int i=0;i<${PANES};i++){vec4 b=panes[i],l=looks[i];if(l.w<=0.)continue;vec2 q=abs(at-b.xy-b.zw*.5)-b.zw*.5+l.x;float far=length(max(q,0.))+min(max(q.x,q.y),0.)-l.x;if(far<.5){vec3 f=texture2D(soft,u).rgb;f=mix(vec3(dot(f,vec3(.2126,.7152,.0722))),f,1.16*l.y)*l.z+(n-.5)*.008;c=mix(c,f,l.w*clamp(.5-far,0.,1.));}}
c*=1.-r*.5;gl_FragColor=vec4(c,1.);}`;
// The blur of the frosted glass, in an eighth of the size. The page's own (backdrop-filter) looks the same, but for one small button the browser copies the whole window for each picture: over 100 MB.
const FLAT = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}', EIGHTH = 8, SOFT = 26;
const FEWER = 'uniform sampler2D from;uniform vec2 step;varying vec2 u;void main(){vec3 c=vec3(0.);for(int x=0;x<4;x++)for(int y=0;y<4;y++)c+=texture2D(from,u+(vec2(x,y)*2.-3.)*step).rgb;gl_FragColor=vec4(c/16.,1.);}';
const BLUR = 'uniform sampler2D from;uniform vec2 step;uniform float wide;varying vec2 u;void main(){vec3 c=vec3(0.);float all=0.;for(int i=-12;i<=12;i++){float w=exp(-float(i*i)/(2.*wide*wide));c+=texture2D(from,clamp(u+float(i)*step,0.,1.)).rgb*w;all+=w;}gl_FragColor=vec4(c/all,1.);}';

/** Draws the scene with smooth edges. That needs room for each point four times, over 100 MB for a large window, so it is done in strips, one after the other in the same small room. The picture is the same to the last point. The blades are worked out again for each strip, though: `light` draws all at once, and the edges are smoothed afterwards. */
const STRIPS = 4;
class Smooth extends Pass {
  constructor(scene, camera) {
    super(); this.needsSwap = false; Object.assign(this, {scene, camera});
    this.strip = new T.WebGLRenderTarget(1, 1, {type: T.HalfFloatType, samples: 4, minFilter: T.NearestFilter, magFilter: T.NearestFilter});
    this.quad = new FullScreenQuad(new T.ShaderMaterial({uniforms: {from: {value: this.strip.texture}}, vertexShader: FLAT, fragmentShader: 'uniform sampler2D from;varying vec2 u;void main(){gl_FragColor=texture2D(from,u);}', depthTest: false, depthWrite: false}));
  }
  setSize(wide, high) { this.wide = Math.floor(wide); this.high = Math.floor(high); this.strip.setSize(Math.ceil(this.wide / (this.light ? 1 : STRIPS)), this.high); }
  as(light) { if (light != this.light) { this.light = light; this.strip.samples = light ? 0 : 4; this.strip.dispose(); } }
  render(renderer, _, whole) {
    const {strip, wide, high} = this, each = strip.width, own = renderer.autoClear;
    for (let left = 0; left < wide; left += each) {
      strip.viewport.set(-left, 0, wide, high); renderer.autoClear = true; renderer.setRenderTarget(strip); renderer.render(this.scene, this.camera);
      whole.viewport.set(left, 0, each, high); renderer.autoClear = false; renderer.setRenderTarget(whole); this.quad.render(renderer);
    }
    whole.viewport.set(0, 0, wide, high); renderer.autoClear = own;
  }
}

/** Makes the soft picture out of the finished one, and leaves the finished one as it is. Without frosted glass it does nothing. */
class Frost extends Pass {
  constructor() {
    super(); this.needsSwap = false;
    const paint = fragmentShader => new T.ShaderMaterial({uniforms: {from: {value: null}, step: {value: new T.Vector2}, wide: {value: 1}}, vertexShader: FLAT, fragmentShader, depthTest: false, depthWrite: false});
    [this.one, this.two] = [0, 1].map(() => new T.WebGLRenderTarget(1, 1, {type: T.HalfFloatType, depthBuffer: false}));
    this.fewer = paint(FEWER); this.blur = paint(BLUR); this.quad = new FullScreenQuad(this.fewer);
  }
  setSize(wide, high) { this.wide = wide; this.high = high; for (const one of [this.one, this.two]) one.setSize(Math.max(1, Math.round(wide / EIGHTH)), Math.max(1, Math.round(high / EIGHTH))); }
  pass(renderer, material, from, to, x, y) { material.uniforms.from.value = from.texture; material.uniforms.step.value.set(x, y); this.quad.material = material; renderer.setRenderTarget(to); this.quad.render(renderer); }
  render(renderer, _, finished) {
    const {one, two} = this;
    this.blur.uniforms.wide.value = Math.max(.5, this.sigma / EIGHTH);
    this.pass(renderer, this.fewer, finished, one, 1 / this.wide, 1 / this.high);
    this.pass(renderer, this.blur, one, two, 1 / one.width, 0); this.pass(renderer, this.blur, two, one, 0, 1 / one.height);
  }
}

function blade(fine) {   // twisted like that of a turbine
  const outline = new T.Shape, w = .3, h = .03;
  outline.moveTo(-w, 0); outline.quadraticCurveTo(-w, h, -w * .6, h); outline.quadraticCurveTo(w * .3, h * 1.25, w, 0); outline.quadraticCurveTo(w * .3, -h * .5, -w * .6, -h); outline.quadraticCurveTo(-w, -h, -w, 0);
  const shape = new T.ExtrudeGeometry(outline, {depth: 1, steps: fine ? 12 : 6, bevelEnabled: fine, bevelSize: .012, bevelThickness: .012, bevelSegments: 2, curveSegments: fine ? 6 : 3});
  shape.rotateX(-Math.PI / 2);
  const p = shape.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const y = p.getY(i), a = y * .75, x = p.getX(i) * (1 - .35 * y * y), z = p.getZ(i);
    p.setXYZ(i, x * Math.cos(a) - z * Math.sin(a), y, x * Math.sin(a) + z * Math.cos(a));
  }
  return toCreasedNormals(shape, .7);
}

// How the blades stand in each place. `u` is 0 to 1 along them, and each one shows another moment of the voice: o = where, upwards, facing, how long, how wide, how bright
const PLACES = {
  now(e, i, u, o) {   // two rings that turn against each other; the newest sound is at the bottom and runs up both sides
    const odd = i % 2, a = Math.PI / 2 + u * 2 * Math.PI + e.turned[odd], along = ((a / 2 / Math.PI - .25) % 1 + 1) % 1, amp = e.past(1 - Math.abs(2 * along - 1));
    const open = e.state == 'speaking' ? .55 : e.state == 'thinking' ? .12 : .24, z = (odd ? .17 : -.17) * (e.state == 'thinking' ? 1.9 : 1), c = Math.cos(a), s = Math.sin(a), r = .92 + (odd ? .1 : 0);
    const shut = RESTING.includes(e.state) ? 1.35 : .85 - amp * .5;
    o.at.set(c * r, s * r, z); o.up.set(c * Math.cos(open), s * Math.cos(open), Math.sin(open) * (odd ? 1 : .35)).normalize(); o.face.set(-s * Math.sin(shut), c * Math.sin(shut), Math.cos(shut));
    o.long = .62 + (odd ? .1 : .3) + amp * .62; o.wide = 1 - amp * .25; o.glow = amp;
  },
  today(e, i, u, o) {   // a skyline: the day as a row that goes into the distance
    const day = Math.max(0, Math.sin(u * 9.4 + .2) * .5 + Math.sin(u * 23) * .24 + Math.sin(u * 51) * .12 + .34) ** 1.3, amp = e.past(u * .9);
    o.at.set(u * 8.2 - .55, -1.25, 1.3 - u * 7.5); o.up.set(0, 1, 0); o.face.set(.86, 0, .5).normalize(); o.long = .12 + day * 2.1 + amp * .5; o.wide = .95; o.glow = day * .05 + amp * .8;
  },
  people(e, i, u, o) {   // a burst, uneven like the numbers of a voice
    const y = 1 - 2 * (i + .5) / e.count, r = Math.sqrt(1 - y * y), a = i * 2.39996 + e.time * .08;
    o.up.set(Math.cos(a) * r, y, Math.sin(a) * r);
    const own = Math.abs(bumps(o.up)), amp = e.past(.5 - .5 * y);
    o.at.copy(o.up).multiplyScalar(.62); o.face.set(-Math.sin(a), .4, Math.cos(a)); o.long = .5 + own * .42 + amp * .45; o.wide = .36; o.glow = own * .12 + amp;
  },
  settings(e, i, u, o) {   // the inside of the engine, drawn out into a spiral
    const a = u * Math.PI * 7 + e.time * .12, r = .7 + u * .75, amp = e.past(u * .8);
    o.at.set(Math.cos(a) * r, Math.sin(a) * r, (u - .5) * 6.4); o.up.set(Math.cos(a), Math.sin(a), -.5).normalize(); o.face.set(-Math.sin(a) * .5, Math.cos(a) * .5, 1); o.long = .55 + amp * .7; o.wide = 1.05; o.glow = .06 + amp;
  },
};
PLACES.terminal = PLACES.now;   // the same rings; the page says where they stand, see `stand`
const EYES = {   // where the camera is, and what it looks at
  now: [vector(-1.4, .35, 9), vector(-1.16, -.06, 0)], today: [vector(0, .55, 8.6), vector(-1, -.1, 0)], people: [vector(-1.4, .7, 7.2), vector(-1.25, 0, 0)], settings: [vector(-4.6, 1.9, 7.2), vector(-1.7, .1, 0)],
  small: [vector(0, .1, 9.4), vector(0, -.78, 0)],
};
EYES.terminal = EYES.now;
const MIDDLE = [.64, .52, .79];   // where the rings stand by themselves in a window: across, down, and how high they are
const slot = () => ({at: vector(), up: vector(), face: vector(), long: 1, wide: 1, glow: 0});

// How it is drawn, from the full picture to the lightest one. First goes what nobody misses: four times smooth edges in four strips become one pass whose edges are smoothed afterwards, and the blades get simpler shapes.
// Only then the picture gets less sharp; glow and frosted glass cost little then, and stay almost to the end. `cost` is measured, on an Intel chip at 1920 x 1080, see docs/RING-PERFORMANCE.md.
const STEPS = [{sharp: 1, cost: 1}, ...[[1, .54], [.8, .34], [.64, .23], [.5, .17, 2500], [.4, .13, 2500]].map(([sharp, cost, dust = Infinity], i) => ({sharp, cost, dust, light: true, glow: i < 4}))];
const LAST = STEPS.length - 1, LOOK = 500, TRY = 30000, LONGEST = 600000;   // thousandths of a second: one look, and how long until a sharper picture is tried
/** Finds by itself how much this computer can draw. It looks only at when the pictures really came, so it is right for every graphics chip, also for one that is busy or hot for a while. Nobody has to choose anything. */
class Quality {
  static STEPS = STEPS;
  constructor() { Object.assign(this, {step: 0, beat: 1000 / 60, late: 0, first: 0, wait: TRY, due: 0, tried: -Infinity, trying: false, vain: 0}); this.forget(); }
  /** What came before says nothing about what comes now. */
  forget() { this.gaps = []; this.sum = 0; this.skip = 3; }
  /** Where to begin, so that a weak laptop is smooth from the first moment. Only a beginning: what is wrong here is put right within seconds. */
  know(name) { if (/SwiftShader|Basic Render|llvmpipe/i.test(name)) this.step = LAST; else if (/\bU?HD Graphics \d/i.test(name)) this.step = Math.max(this.step, 3); }
  /** One more picture, `gap` after the last one. Says whether it has to be drawn in another way from now on. */
  add(gap, pace, ms, busy) {
    if (gap > 1000) this.forget();   // the window was away
    if (this.skip-- > 0) return false;
    const usual = Math.ceil((1000 / pace - 6) / this.beat - .01) * this.beat;   // a screen shows a picture only at its own beat
    this.gaps.push({gap, over: gap - usual * 1.15}); this.sum += gap;
    if (this.sum < LOOK || this.gaps.length < 6 && this.sum < 3 * LOOK) return false;
    const seen = this.gaps.sort((a, b) => a.over - b.over).slice(0, -Math.ceil(this.gaps.length / 10)), mean = part => seen.reduce((sum, one) => sum + one[part], 0) / seen.length;   // a single jerk does not count
    this.gaps = []; this.sum = 0;
    return mean('over') > 5 ? this.down(mean('gap'), ms) : this.up(mean('gap'), pace, ms, busy);
  }
  to(step, ms) { this.step = step; this.due = ms + this.wait; this.late = 0; this.forget(); return true; }
  down(gap, ms) {
    if (this.trying) { this.trying = false; this.wait = Math.min(LONGEST, this.wait * 2); return this.to(this.step + 1, ms); }   // too much for it: back at once, and tried again later than the last time
    this.late += gap > 150 ? 2 : 1;   // so slow that nobody waits for a second look
    if (this.late < 2 || ms < this.vain) return false;
    if (ms - this.tried < 60000) this.wait = Math.min(LONGEST, this.wait * 2);
    if (this.step < 2) this.first ||= gap;   // compared only with a nearly full picture: between two light ones the difference is too small to say anything
    if (this.step < LAST) { const fits = STEPS.findIndex((each, i) => i > this.step && gap * each.cost / STEPS[this.step].cost <= 19); return this.to(fits < 0 ? LAST : fits, ms); }
    if (Math.abs(gap - 1000 / 30) < 2) this.beat = 1000 / 30;   // the screen shows only thirty in a second, or this chip can do only that: steady, and good enough
    if (!this.first || gap < this.first * .85) return false;   // it did help, and there is no more to take away
    this.vain = ms + this.wait; this.first = 0;   // it is not the drawing that is slow, so nothing is taken away for it
    return this.to(0, ms);
  }
  up(gap, pace, ms, busy) {
    this.late = this.first = this.vain = 0; this.due ||= ms + 8000;
    if (pace == 60 && gap < this.beat * .75) this.beat = 1000 / 60;
    if (this.trying) { this.trying = false; this.due = ms + 5000; }   // it can do that; perhaps more, too
    if (!this.step) { if (ms - this.tried > 60000) this.wait = TRY; return false; }
    if (busy || ms < this.due) return false;
    this.trying = true; this.tried = ms; this.step--; this.forget();
    return true;
  }
}

class Engine {
  static Quality = Quality;
  constructor(canvas, {count = 168, dust = 6000, small = false, sharpest = 1.6} = {}) {
    Object.assign(this, {count, small, sharpest, state: 'off', place: 'now', before: 'now', flip: 1, born: 0, time: 0, level: 0, energy: 0, soft: 0, since: 0, turned: [0, 0], heard: new Float32Array(PAST), head: 0, rest: 0, calm: false, covered: false, quality: new Quality, lit: .12, still: 0, typing: false, stands: null, wanted: null, moved: 0, onDrawn: null});
    this.lean = vector(); this.leaning = vector();
    const [air, lamps, glow] = STATES.off;
    this.mix = {a: color(air[0]), b: color(air[1]), l1: color(lamps[0]), l2: color(lamps[1]), g: color(glow)};
    this.renderer = new T.WebGLRenderer({canvas, antialias: false, depth: false, stencil: false, powerPreference: small ? 'low-power' : 'high-performance'});
    this.renderer.toneMapping = T.ACESFilmicToneMapping; this.renderer.toneMappingExposure = 1.05;
    const chip = this.renderer.getContext(), named = chip.getExtension('WEBGL_debug_renderer_info');
    this.quality.know(named ? String(chip.getParameter(named.UNMASKED_RENDERER_WEBGL)) : '');
    this.scene = new T.Scene; this.camera = new T.PerspectiveCamera(30, 1, .1, 80);
    this.eye = (this.small ? EYES.small : EYES.now)[0].clone(); this.aim = (this.small ? EYES.small : EYES.now)[1].clone();
    this.build(dust); this.lenses();
    [this.one, this.two, this.qa, this.qb, this.m, this.side, this.scale, this.spot, this.tint] = [slot(), slot(), new T.Quaternion, new T.Quaternion, new T.Matrix4, vector(), vector(), vector(), new T.Color];
  }
  build(dust) {
    const {mix, count} = this, air = this.air = {a: {value: mix.a}, b: {value: mix.b}, g: {value: mix.g}, t: {value: 0}, e: {value: 0}};
    this.scene.add(new T.Mesh(new T.SphereGeometry(40, 48, 32), new T.ShaderMaterial({side: T.BackSide, depthWrite: false, uniforms: air,
      vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `varying vec3 p;${SKY}void main(){gl_FragColor=vec4(sky(normalize(p)),1.);}`})));
    const [shape, simple] = this.shapes = [blade(true), blade(false)]; this.glow = new T.InstancedBufferAttribute(new Float32Array(count), 1); for (const one of [shape, simple]) one.setAttribute('amp', this.glow);
    this.glass = new T.ShaderMaterial({side: T.DoubleSide, uniforms: {...air, l1: {value: mix.l1}, l2: {value: mix.l2}, on: {value: .12}}, vertexShader: GLASS_POINT, fragmentShader: GLASS_LIGHT});
    this.blades = new T.InstancedMesh(shape, this.glass, count);
    this.cores = new T.InstancedMesh(new T.CapsuleGeometry(.011, 1, 3, 8).translate(0, .5, 0), new T.MeshBasicMaterial({color: '#fff', transparent: true, blending: T.AdditiveBlending, depthWrite: false}), count);
    const points = this.points = new T.BufferGeometry, seeds = new Float32Array(dust * 4);
    let seed = 7;
    for (let i = 0; i < seeds.length; i++) { seed = seed * 16807 % 2147483647; seeds[i] = seed / 2147483647; }
    points.setAttribute('position', new T.BufferAttribute(new Float32Array(dust * 3), 3)); points.setAttribute('s', new T.BufferAttribute(seeds, 4));
    this.dust = new T.Points(points, new T.ShaderMaterial({transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: {t: {value: 0}, e: {value: 0}, c: {value: mix.g}, px: {value: 1}, f: {value: 0}}, vertexShader: DUST_POINT,
      fragmentShader: 'uniform vec3 c;varying float v;void main(){float d=length(gl_PointCoord-.5);gl_FragColor=vec4(c,smoothstep(.5,.05,d)*v);}'}));
    this.blades.frustumCulled = this.cores.frustumCulled = this.dust.frustumCulled = false;
    this.rig = new T.Group; this.rig.add(this.blades, this.cores, this.dust); this.scene.add(this.rig);
  }
  lenses() {
    this.picture = new EffectComposer(this.renderer, new T.WebGLRenderTarget(1, 1, {type: T.HalfFloatType, depthBuffer: false}));
    this.bloom = new UnrealBloomPass(new T.Vector2(1, 1), .3, .7, .95); this.frost = new Frost;
    const empty = () => Array.from({length: PANES}, () => new T.Vector4);
    this.lens = new ShaderPass(new T.ShaderMaterial({uniforms: {tDiffuse: {value: null}, soft: {value: this.frost.one.texture}, k: {value: 0}, t: {value: 0}, size: {value: new T.Vector2(1, 1)}, panes: {value: empty()}, looks: {value: empty()}}, vertexShader: FLAT, fragmentShader: LENS}));
    this.smooth = new Smooth(this.scene, this.camera); this.edges = new ShaderPass(FXAAShader);
    for (const pass of [this.smooth, this.bloom, new OutputPass, this.edges, this.frost, this.lens]) this.picture.addPass(pass);
    this.frosted([]);
  }

  // What the page tells it
  show(state) { if (STATES[state] && state != this.state) { this.state = state; this.since = 0; this.rest = 0; } }
  go(place) {
    if (!PLACES[place] || place == this.place) return;
    if (PLACES[place] != PLACES[this.place]) { this.before = this.place; this.flip = 0; }   // the same rings only move over
    this.place = place; this.rest = 0;
  }
  /** Where the rings stand: [middle across, middle down, height] in the window, or null for their own place. */
  stand(at) { if (at && this.wanted?.every((one, i) => Math.abs(one - at[i]) < 1) || !at && !this.wanted) return; this.wanted = at; this.rest = 0; }
  /** You are typing: less movement, and less work for the battery. */
  hush(on) { this.typing = on; }
  /** The pieces of frosted glass that lie over the picture: [left, top, width, height, how round, colour, brightness, how much of it is seen], in the measure of the page. */
  frosted(all) {
    const key = all.join(), {panes, looks} = this.lens.uniforms;
    if (key == this.panes) return;
    this.panes = key; this.rest = 0; this.frost.enabled = all.length > 0;
    for (let i = 0; i < PANES; i++) { const [x, y, w, h, ...look] = all[i] ?? [0, 0, 0, 0, 0, 1, 1, 0]; panes.value[i].set(x, y, w, h); looks.value[i].set(...look); }
  }
  /** Gives the memory of its pictures back while nothing moves. What is on the screen stays there, and the next picture takes it again. */
  release() { if (this.wide && !this.released) { this.released = true; this.room(1, 1, 1); } }
  room(wide, high, ratio) { this.picture.setPixelRatio(ratio); this.picture.setSize(wide, high); this.bloom.setSize(wide * ratio / 2, high * ratio / 2); }
  look(x, y) { if (this.covered) return; this.leaning.set(x, y, 0); this.rest = 0; }
  /** For a computer with little memory: as many points as the page has, not more, and it begins with a lighter picture. */
  spare() { this.sharpest = 1; this.shape = -1; this.rest = 0; this.quality.step = Math.max(this.quality.step, 2); }
  /** Something lies over the ring, or it is seen again. */
  cover(on) { if (on != this.covered) { this.covered = on; this.rest = 0; } }
  size(wide, high) {
    if (wide == this.wide && high == this.high && this.shape == this.quality.step) return;
    if (wide != this.wide || high != this.high) this.quality.forget();
    [this.wide, this.high, this.shape, this.rest] = [wide, high, this.quality.step, 0];
    const {sharp, light = false, glow = true, dust = Infinity} = STEPS[this.shape], ratio = Math.min(devicePixelRatio || 1, this.sharpest) * sharp;
    this.smooth.as(light); this.edges.enabled = light; this.edges.uniforms.resolution.value.set(1 / (wide * ratio), 1 / (high * ratio)); this.blades.geometry = this.shapes[light ? 1 : 0];
    this.renderer.setPixelRatio(ratio); this.renderer.setSize(wide, high, false); this.ratio = ratio; this.released = false; this.room(wide, high, ratio); this.frost.sigma = SOFT * ratio; this.lens.uniforms.size.value.set(wide, high);
    this.bloom.enabled = glow; this.points.setDrawRange(0, dust);
    this.camera.aspect = wide / high; this.camera.fov = this.small ? 28 : wide < high ? 44 : 30; this.camera.updateProjectionMatrix();
    this.dust.material.uniforms.px.value = ratio * high / 760;
  }

  past(u) { return this.heard[(this.head - 1 - Math.floor(u * 420) + 2 * PAST) % PAST]; }
  breath() {   // what moves while nobody speaks
    const t = this.time;
    return Math.max(this.level, {waiting: .05 + .035 * Math.sin(t * .9), listening: .03, thinking: .16 + .1 * Math.sin(t * 2), speaking: .04, asking: .1 + .08 * Math.sin(t * 2.4)}[this.state] ?? 0);
  }
  /** Is something going on that you should see smoothly, or can it draw less often, or not at all? */
  get pace() {
    if (this.covered) return this.rest > 1.5 ? 0 : 60;   // a website lies over the ring
    if (this.flip < 1 || this.born < 1 || this.since < 3 || this.level > .02 || ['listening', 'speaking'].includes(this.state)) return 60;
    if (RESTING.includes(this.state) || this.calm) return this.rest > 1.5 ? 0 : 60;
    if (this.quality.trying) return 60;   // whether a sharper picture is possible shows only at full speed
    if (this.still > .6) return 20;
    return this.state == 'thinking' ? 40 : this.rest < 4 ? 60 : 24;
  }
  step(dt) {
    this.still += ((this.typing ? 1 : 0) - this.still) * (1 - Math.exp(-dt * 5));
    const still = (this.calm ? .25 : 1) * (1 - .88 * this.still);
    this.time += dt * still; this.since += dt; this.rest += dt; this.flip = this.calm ? 1 : Math.min(1, this.flip + dt / 1.9); this.born = this.calm ? 1 : Math.min(1, this.born + dt / 2.6);
    this.ticks = (this.ticks ?? 0) + dt * SECOND;
    for (; this.ticks >= 1; this.ticks--) {   // always sixty moments a second, however often it is drawn
      this.soft += (this.breath() - this.soft) * .18; this.heard[this.head] = this.soft; this.head = (this.head + 1) % PAST; this.energy += (this.soft - this.energy) * .11;
    }
    const [air, lamps, glow, speed] = STATES[this.state], {mix, tint} = this, k = 1 - Math.exp(-dt * 3.2);
    const turns = speed * still * (['now', 'terminal'].includes(this.place) ? 1 : .6);   // calmer beside a page that you read
    this.turned[0] += dt * turns; this.turned[1] -= dt * turns * (this.state == 'thinking' ? 1 : .55);
    for (const [one, wanted] of [[mix.a, air[0]], [mix.b, air[1]], [mix.l1, lamps[0]], [mix.l2, lamps[1]], [mix.g, glow]]) one.lerp(tint.set(wanted), k);
    this.lit += ((this.state == 'off' ? .12 : this.state == 'paused' ? .45 : 1) - this.lit) * (1 - Math.exp(-dt * 3.6));
    const [eye, aim] = EYES[this.small ? 'small' : this.place], c = this.calm ? 1 : 1 - Math.exp(-dt * 2.3);
    this.eye.lerp(eye, c); this.aim.lerp(aim, c); this.lean.lerp(this.calm ? vector() : this.leaning, 1 - Math.exp(-dt * 3));
    this.moved += ((this.wanted ? 1 : 0) - this.moved) * (this.calm ? 1 : 1 - Math.exp(-dt * 3.4));
    if (this.wanted) this.stands = this.stands ? this.stands.map((one, i) => one + (this.wanted[i] - one) * (this.calm ? 1 : 1 - Math.exp(-dt * 4.4))) : [...this.wanted];
    if (this.moved < .002) this.stands = null;
  }
  turn(o, q) { const {side} = this; side.crossVectors(o.up, o.face).normalize(); o.face.crossVectors(side, o.up); q.setFromRotationMatrix(this.m.makeBasis(side, o.up, o.face)); }
  arrange() {
    const {one, two, qa, qb, spot, scale, tint, mix, m} = this;
    for (let i = 0; i < this.count; i++) {
      const u = i / this.count;
      PLACES[this.place](this, i, u, two); this.turn(two, qb); spot.copy(two.at);
      if (this.flip < 1) {   // on the way from one place to the other, each blade a little later than the last
        PLACES[this.before](this, i, u, one); this.turn(one, qa);
        const f = ease(this.flip * 1.7 - .7 * (i * .618 % 1)), arc = Math.sin(f * Math.PI);
        spot.lerpVectors(one.at, two.at, f).addScaledVector(one.up, arc * 1.1); spot.z += arc * .8; qb.copy(qa.slerp(qb, f));
        for (const part of ['long', 'wide', 'glow']) two[part] = one[part] + (two[part] - one[part]) * f;
        two.glow += arc * .25;
      }
      if (this.born < 1) { const b = ease(this.born * 1.8 - .8 * u); spot.addScaledVector(two.up, (1 - b) * 5); spot.z += (1 - b) * 3 * Math.sin(i * 2.4); two.long *= b + .001; two.wide *= b + .001; }
      this.blades.setMatrixAt(i, m.compose(spot, qb, scale.set(two.wide, Math.max(.001, two.long), two.wide)));
      this.cores.setMatrixAt(i, m.compose(spot, qb, scale.set(1, Math.max(.001, two.long * .8), 1)));
      this.glow.array[i] = two.glow; this.cores.setColorAt(i, tint.copy(mix.g).multiplyScalar((.05 + two.glow * 1.1) * this.lit));
    }
    this.glow.needsUpdate = this.blades.instanceMatrix.needsUpdate = this.cores.instanceMatrix.needsUpdate = this.cores.instanceColor.needsUpdate = true;
  }
  /** Moves the picture and not the rings, so the light stays the same. */
  frameRings() {
    const {camera, stands: at, wide, high} = this;
    if (!at) { if (camera.view) camera.clearViewOffset(); return; }
    const f = this.moved ** 2 * (3 - 2 * this.moved), x = wide * MIDDLE[0], y = high * MIDDLE[1], size = 1 + (at[2] / (high * MIDDLE[2]) - 1) * f;
    camera.setViewOffset(wide, high, x - (x + (at[0] - x) * f) / size, y - (y + (at[1] - y) * f) / size, wide / size, high / size);
  }
  draw() {
    if (this.released) { this.released = false; this.room(this.wide, this.high, this.ratio); }
    const dust = this.dust.material.uniforms, {camera, lean} = this;
    this.arrange();
    this.glass.uniforms.on.value = this.lit; this.air.t.value = dust.t.value = this.lens.uniforms.t.value = this.time; this.air.e.value = dust.e.value = this.energy;
    dust.f.value = ease(this.born); this.dust.visible = !RESTING.includes(this.state); this.lens.uniforms.k.value = Math.sin(Math.min(1, this.flip) * Math.PI) + (1 - ease(this.born)) * .6;
    this.rig.rotation.set(-.06 + lean.y * .13, (this.small ? -.2 : ['now', 'terminal'].includes(this.place) ? -.34 : -.1) + lean.x * .2, 0);
    camera.position.copy(this.eye); camera.position.x += lean.x * .25; camera.lookAt(this.aim); this.frameRings(); this.picture.render(); this.onDrawn?.(this.renderer.domElement, this.stands);
  }
  /** Nothing more can be taken away, and it is still too slow. */
  get spent() { return this.quality.step == LAST || this.quality.vain > 0; }
  /** Called for every picture of the screen; draws when it is time for one. Returns whether it goes on moving. */
  frame(ms) {
    const pace = this.pace, gap = ms - (this.drawn ?? ms - 50);
    if (!pace) { this.drawn = ms; this.quality.forget(); return false; }
    if (pace < 60 && gap < 1000 / pace - 6) return true;
    if (!this.covered && this.quality.add(gap, pace, ms, this.still > .6)) this.size(this.wide, this.high);
    this.step(Math.min(.1, gap / 1000)); this.drawn = ms; this.draw();
    return true;
  }
}
window.Engine = Engine;

{
// ============================================================================================ base
const W = 480, H = 270;
const C = {
  k0:'141210', k1:'2a2420', k2:'3d332b', k3:'594a3c', k4:'7a6650', k5:'9c8a70',
  g6:'3f3e3b', g7:'6e6c66', g8:'9a968c', g9:'c4bfb2', s0:'2f3436', s1:'4f5a5c', s2:'7d8584',
  r0:'3e1a18', r1:'6b2a24', r2:'8f4a36', p0:'b08a6a', p1:'d2ac88', bo:'e6e2d4', v0:'2c2738', v1:'5b5170',
  m0:'4e4b34', m1:'6f6a45', rv:'b24a36', amb:'e0a048', alr:'cc4630', pap:'b3a58c'
};
const ALLOWED = new Set(Object.values(C));
const RGB = {};
for (const h of ALLOWED) RGB[h] = [parseInt(h.slice(0,2),16), parseInt(h.slice(2,4),16), parseInt(h.slice(4,6),16)];
const hexOf = (r,g,b) => ((1<<24)|(r<<16)|(g<<8)|b).toString(16).slice(1);
const BAYER = [0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5];
const bay = (x,y) => BAYER[(y&3)*4 + (x&3)];

const buf = new Uint8ClampedArray(W*H*4);
const hudMask = new Uint8Array(W*H);
let badPixels = 0;
function put(x, y, c) {
  x |= 0; y |= 0;
  if (x < 0 || y < 0 || x >= W || y >= H || !c) return;
  const v = RGB[c];
  if (!v) { badPixels++; return; }
  const i = (y*W + x)*4;
  buf[i] = v[0]; buf[i+1] = v[1]; buf[i+2] = v[2]; buf[i+3] = 255;
  hudMask[y*W + x] = 1;
}
function rect(x, y, w, h, c) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) put(x+i, y+j, c); }
function hl(x, y, w, c) { for (let i = 0; i < w; i++) put(x+i, y, c); }
function vl(x, y, h, c) { for (let j = 0; j < h; j++) put(x, y+j, c); }
function dith(x, y, w, h, c, lvl) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) if (bay(x+i, y+j) < lvl) put(x+i, y+j, c); }
// darkens the world behind a panel with a tramado of the darkest colour (no alpha, stays in palette)
function shade(x, y, w, h, lvl, c) { dith(x, y, w, h, c || C.k0, lvl); }
// 2 px frame: dark outside, light top-left, shadow bottom-right, outer corner pixel cut
function frame(x, y, w, h, o, l, s) {
  hl(x+1, y, w-2, o); hl(x+1, y+h-1, w-2, o); vl(x, y+1, h-2, o); vl(x+w-1, y+1, h-2, o);
  hl(x+1, y+1, w-2, l); vl(x+1, y+2, h-3, l);
  hl(x+2, y+h-2, w-3, s); vl(x+w-2, y+2, h-4, s);
}
function panel(x, y, w, h, fill, o, l, s) { rect(x+2, y+2, w-4, h-4, fill); frame(x, y, w, h, o, l, s); }

// ---------------------------------------------------------------------------------- the game's font
const FONT = window.HUD_FONT;
function textW(s) {
  let w = 0;
  for (const ch of s) w += (ch === ' ' ? 3 : (FONT[ch] ? FONT[ch][0].length : 3)) + 1;
  return Math.max(0, w - 1);
}
function text(s, x, y, c, ol) {
  // y is the cap top (the 2 accent rows sit above it)
  let cx = x;
  for (const ch of s) {
    const g = FONT[ch];
    if (ch === ' ' || !g) { cx += 4; continue; }
    const w = g[0].length;
    if (ol) for (let j = 0; j < 11; j++) for (let i = 0; i < w; i++) if (g[j][i] === '#')
      for (const [a, b] of [[1,0],[-1,0],[0,1],[0,-1]]) {
        const ii = i + a, jj = j + b;
        if (!(jj >= 0 && jj < 11 && ii >= 0 && ii < w && g[jj][ii] === '#')) put(cx+ii, y-2+jj, ol);
      }
    for (let j = 0; j < 11; j++) for (let i = 0; i < w; i++) if (g[j][i] === '#') put(cx+i, y-2+j, c);
    cx += w + 1;
  }
  return cx - x - 1;
}
const textR = (s, xr, y, c, ol) => text(s, xr - textW(s), y, c, ol);
const textC = (s, xc, y, c, ol) => text(s, Math.round(xc - textW(s)/2), y, c, ol);

// 3x5 font for keys and counts
const T5 = {
  '0':'111101101101111','1':'010110010010111','2':'111001111100111','3':'111001011001111','4':'101101111001001',
  '5':'111100111001111','6':'111100111101111','7':'111001010010010','8':'111101111101111','9':'111101111001111',
  'x':'000101010101000','A':'010101111101101','S':'011100010001110','D':'110101101101110','F':'111100110100100',
  'E':'111100110100111','B':'110101110101110','N':'101111111111101','I':'111010010010111','P':'110101110100100',
  'T':'111010010010010','H':'101101111101101','M':'101111111101101','R':'110101110101101','%':'101001010100101',
  '/':'001001010100100','-':'000000111000000','+':'000010111010000',':':'000010000010000','V':'101101101101010'
};
function tiny(s, x, y, c, ol) {
  let cx = x;
  for (const ch of s) {
    const g = T5[ch];
    if (!g) { cx += 2; continue; }
    if (ol) for (let j = -1; j < 6; j++) for (let i = -1; i < 4; i++) {
      const on = i >= 0 && i < 3 && j >= 0 && j < 5 && g[j*3+i] === '1';
      if (on) continue;
      let near = false;
      for (const [a, b] of [[1,0],[-1,0],[0,1],[0,-1]]) { const ii = i+a, jj = j+b; if (ii >= 0 && ii < 3 && jj >= 0 && jj < 5 && g[jj*3+ii] === '1') near = true; }
      if (near) put(cx+i, y+j, ol);
    }
    for (let j = 0; j < 5; j++) for (let i = 0; i < 3; i++) if (g[j*3+i] === '1') put(cx+i, y+j, c);
    cx += 4;
  }
  return cx - x - 1;
}
const tinyW = s => s.length*4 - 1;
function bits(rows, x, y, map) {
  rows.forEach((r, j) => { for (let i = 0; i < r.length; i++) { const c = map[r[i]]; if (c) put(x+i, y+j, c); } });
}
const GL = {
  shield: ['#####','#ooo#','#ooo#','.#o#.','..#..'],
  mist:   ['.###.','#ooo.','.o###','#ooo.','.###.'],
  sun:    ['..#..','.#.#.','#.o.#','.#.#.','..#..'],
  moon:   ['.##..','#o...','#o...','#o...','.##..'],
  drop:   ['..#..','.#o#.','#ooo#','#ooo#','.###.']
};

// ---------------------------------------------------------------------------------- images
const IMG = {};
function loadImages() {
  const src = window.HUD_IMG;
  return Promise.all(Object.keys(src).map(k => new Promise(res => {
    const im = new Image();
    im.onload = () => {
      const cv = document.createElement('canvas');
      cv.width = im.width; cv.height = im.height;
      const cx = cv.getContext('2d');
      cx.drawImage(im, 0, 0);
      IMG[k] = { w: im.width, h: im.height, d: cx.getImageData(0, 0, im.width, im.height).data };
      res();
    };
    im.onerror = () => res();
    im.src = src[k];
  })));
}
function blit(name, x, y, map) {
  const m = IMG[name];
  if (!m) return;
  for (let j = 0; j < m.h; j++) for (let i = 0; i < m.w; i++) {
    const k = (j*m.w + i)*4;
    if (m.d[k+3] < 128) continue;
    let c = hexOf(m.d[k], m.d[k+1], m.d[k+2]);
    if (map) c = map(c, i, j);
    if (c) put(x+i, y+j, c);
  }
}
function bg(name) {
  const m = IMG[name];
  buf.fill(0); hudMask.fill(0); badPixels = 0;
  if (!m) return;
  for (let i = 0; i < W*H; i++) { buf[i*4] = m.d[i*4]; buf[i*4+1] = m.d[i*4+1]; buf[i*4+2] = m.d[i*4+2]; buf[i*4+3] = 255; }
}
const icon = (id, x, y, s) => id && blit('icon_' + id + '_' + (s || 16), x, y);

// ---------------------------------------------------------------------------------- the hero's body
const ZONES = ['cabeza','torso','hombro.d','hombro.i','brazo.d','brazo.i','antebrazo.d','antebrazo.i',
               'muslo.d','muslo.i','rodilla.d','rodilla.i','pantorrilla.d','pantorrilla.i'];
const ZNAME = {'cabeza':'Cabeza','torso':'Torso','hombro.d':'Hombro der.','hombro.i':'Hombro izq.','brazo.d':'Brazo der.',
  'brazo.i':'Brazo izq.','antebrazo.d':'Antebrazo der.','antebrazo.i':'Antebrazo izq.','muslo.d':'Muslo der.','muslo.i':'Muslo izq.',
  'rodilla.d':'Rodilla der.','rodilla.i':'Rodilla izq.','pantorrilla.d':'Pantorrilla der.','pantorrilla.i':'Pantorrilla izq.'};
// sample state for every mockup
const BODY = {
  level: {'torso':26,'hombro.i':38,'brazo.i':72,'antebrazo.i':55,'muslo.d':14},
  wound: {'muslo.d':'open','antebrazo.d':'band','rodilla.i':'clean'},
  sel: 'brazo.i'
};
const stageOf = l => l >= 85 ? 'Tomada' : l >= 50 ? 'Infectada' : l >= 20 ? 'Expuesta' : 'Limpia';
const LUM = c => { const v = RGB[c]; return v ? 0.3*v[0] + 0.59*v[1] + 0.11*v[2] : 0; };
const STYLE = {
  normal: c => c,
  ink: c => c === C.k0 ? C.k1 : ({ '6b2a24':C.r2, '3e1a18':C.r1, '8f4a36':C.r2, 'b24a36':C.rv }[c])
        || (LUM(c) < 50 ? C.g7 : LUM(c) < 95 ? C.g8 : LUM(c) < 150 ? C.g9 : C.bo),
  leather: c => c === C.k0 ? C.k0 : LUM(c) < 45 ? C.k1 : LUM(c) < 80 ? C.k2 : LUM(c) < 115 ? C.k3 : LUM(c) < 150 ? C.k4 : C.k5,
  fogday: (c, x, y) => c === C.k0 ? (bay(x, y) < 8 ? C.g6 : null) : LUM(c) < 60 ? C.s0 : LUM(c) < 110 ? C.s1 : C.g7,
  fog: (c, x, y) => c === C.k0 ? (bay(x, y) < 8 ? C.s0 : null) : LUM(c) < 60 ? C.s1 : LUM(c) < 110 ? C.g7 : C.g8
};
function doll(x, y, view, size, style, t, opts) {
  opts = opts || {};
  const base = 'doll_' + view + '_' + size, zm = IMG[base + '_zonas'], fn = STYLE[style] || STYLE.normal;
  const blinkOn = Math.floor(t*4) % 2 === 0;
  blit(base, x, y, (c, i, j) => {
    let out = fn(c, x+i, y+j);
    if (!zm || out === null) return out;
    const k = (j*zm.w + i)*4;
    if (zm.d[k+3] < 128) return out;
    const z = ZONES[Math.round(zm.d[k]/16) - 1];
    if (!z) return out;
    const lvl = BODY.level[z] || 0, band = zm.d[k+1] > 128, order = zm.d[k+2];
    if (lvl >= 20 && order <= lvl/100*255 + 30) {
      if (lvl >= 85) out = C.v0;
      else if (lvl >= 50) out = (LUM(out) < 70 ? C.v0 : C.v1);
      else if (bay(x+i, y+j) < 8) out = C.v1;
    }
    const w = BODY.wound[z];
    if (band && w === 'band') out = (bay(x+i, y+j) < 12 ? C.bo : C.g9);
    if (band && w === 'clean') out = C.r2;
    if (band && w === 'open') out = blinkOn ? C.alr : C.r1;
    if (opts.sel && z === BODY.sel && c === C.k0) out = blinkOn ? C.bo : out;
    return out;
  });
}

// ---------------------------------------------------------------------------------- shared data
const NAMES = { venda:'Venda', unguento:'Ungüento', tonico:'Tónico', tintura:'Tintura', hierbas:'Hierba seca', nota:'Nota',
  llave:'Llave de hierro', hacha:'Hacha de guerra', escudo:'Escudo de madera', malla:'Cota de malla', espada:'Espada de mano',
  capucha:'Capucha de cuero', jubon:'Jubón de cuero' };
const BAG = [['venda',3],['unguento',2],['tonico',1],['tintura',2],['hierbas',4],['nota',1],
             ['llave',1],['hacha',1],['escudo',1],['malla',1],null,null];
const BAG_SEL = 1;
const EQUIP = [['Cabeza','capucha'],['Torso','jubon'],['Brazos',null],['Piernas',null],['Arma','espada'],['Escudo',null]];
const BELT = [['venda',2],['tonico',1],['tintura',1],null];
const KEYS = ['A','S','D','F'];
const DETAIL = ['Limpia una herida abierta.', 'Usar: 1,2 s   Ruido: bajo'];
const EFFECTS = [['Daño de golpe','-14 %'],['Margen del parry','-20 %']];
const TOTALS = [['Vida máxima','-5 %'],['Correr','-8 %'],['Daño de golpe','-14 %'],['Margen del parry','-20 %']];
const WOUNDS = [['Abierta','Muslo der.',C.alr],['Vendada','Antebrazo der.',C.bo],['Limpia','Rodilla izq.',C.r2]];
const RESIST = 0.55, BRUMA = 0.18;

// state of the scene at time t (seconds)
function sceneState(key, t) {
  const s = { hp: 0.68, ghost: 0.68, st: 0.85, tired: false, eye: 'dim', blinkLow: false, hit: false, night: false };
  if (key === 'danger') {
    const iw = 76, p = t % 3.2, hi = 0.34, lo = 0.20;
    s.night = true; s.eye = 'seen'; s.st = 0.12; s.tired = true;
    if (p < 2.6) {
      s.hp = lo;
      const g = hi*iw - Math.max(0, p - 0.45)*90;
      s.ghost = Math.max(lo*iw, g)/iw;
    } else {
      s.hp = lo + (hi - lo)*Math.min(1, (p - 2.6)/0.6);
      s.hp = Math.floor(s.hp*iw)/iw; s.ghost = s.hp;
    }
    s.hit = p < 0.12;
    s.blinkLow = s.hp < 0.25 && Math.floor(t*4) % 2 === 0;
  }
  if (key === 'stealth') {
    s.night = true;
    const p = t % 5.6;
    s.eye = p < 2.2 ? 'hidden' : p < 4.2 ? 'sus' : 'seen';
  }
  return s;
}

// a bar following docs/hud-guidelines.md section 5: pozo, ghost, bevelled fill with grain, frame on top
function bar(x, y, w, h, val, ghost, kind, fr, opts) {
  opts = opts || {};
  const ix = x+2, iy = y+2, iw = w-4, ih = h-4;
  rect(ix, iy, iw, ih, C.k0);
  hl(ix, iy, iw, C.k1); vl(ix, iy, ih, C.k1);
  for (let j = Math.max(0, ih-2); j < ih; j++) for (let i = 0; i < iw; i++) if (bay(i, j) < 1) put(ix+i, iy+j, C.k1);
  const ramp = kind === 'hp' ? [C.rv, C.r2, C.r1] : opts.tired ? [C.g8, C.g7, C.g6] : kind === 'st' ? [C.s2, C.s1, C.s0]
             : kind === 'res' ? [C.s2, C.s1, C.s0] : [C.v1, C.v1, C.v0];
  const gc = kind === 'hp' ? C.g9 : C.g8;
  const L = Math.round(val*iw), G = Math.round((ghost == null ? val : ghost)*iw);
  if (G > L) rect(ix+L, iy, G-L, ih, gc);
  for (let i = 0; i < L; i++) for (let j = 0; j < ih; j++) {
    let c = j === 0 ? ramp[0] : j === ih-1 ? ramp[2] : ramp[1];
    if (ih > 2 && j === Math.floor(ih/2) && i % 4 === 3) c = ramp[2];
    if (i === L-1) c = ramp[0];
    put(ix+i, iy+j, c);
  }
  if (opts.dissolve && L < iw) for (let i = L; i < Math.min(iw, L+6); i++) for (let j = 0; j < ih; j++)
    if (bay(ix+i, iy+j) < 12 - (i-L)*2) put(ix+i, iy+j, j === 0 ? ramp[0] : ramp[1]);
  if (opts.hatch && G < iw) for (let i = G; i < iw; i++) for (let j = 0; j < ih; j++) if ((i + j) % 3 === 0) put(ix+i, iy+j, C.k3);
  let light = fr[1];
  if (opts.blinkLow) light = C.alr;
  if (opts.tiredBlink) light = C.amb;
  frame(x, y, w, h, fr[0], light, fr[2]);
}

// the eye: 14x7 drawing, three light states plus suspicion and detection
const EYE = {
  open:   ['....######....','..##......##..','.#....oo....#.','#....oooo....#','.#....oo....#.','..##......##..','....######....'],
  half:   ['..............','..............','..##########..','.#....oo....#.','#....oooo....#','.##........##.','...########...'],
  closed: ['..............','..............','..............','#............#','.##........##.','...########...','....#.#..#.#..']
};
function eye(x, y, state, line, t) {
  const shape = state === 'hidden' ? 'closed' : state === 'dim' ? 'half' : 'open';
  const iris = state === 'sus' ? C.amb : state === 'seen' ? C.alr : state === 'lit' ? C.bo : C.g8;
  bits(EYE[shape], x, y, { '#': state === 'sus' ? C.amb : state === 'seen' ? C.alr : line, 'o': iris });
  if (state === 'sus' || state === 'seen') {
    const c = state === 'sus' ? C.amb : C.alr, on = state === 'sus' || Math.floor(t*6) % 2 === 0;
    if (on) { hl(x+6, y-3, 2, c); put(x+1, y-2, c); put(x+12, y-2, c); put(x-2, y+3, c); put(x+15, y+3, c); }
  }
}
const lightWord = s => s === 'hidden' ? 'Oculto' : s === 'dim' ? 'Penumbra' : s === 'lit' ? 'Expuesto' : s === 'sus' ? 'Sospecha' : 'Detectado';

function keybox(k, x, y, o, l, s, fill, ink) {
  panel(x, y, 9, 11, fill, o, l, s);
  tiny(k, x+3, y+3, ink);
}
function slot(x, y, size, item, n, fr, fill, opts) {
  opts = opts || {};
  panel(x, y, size, size, fill, fr[0], opts.sel ? C.bo : fr[1], fr[2]);
  if (item) icon(item, x + (size - (size >= 24 ? 20 : 16))/2, y + (size - (size >= 24 ? 20 : 16))/2, size >= 24 ? 20 : 16);
  if (item && n > 1) tiny(String(n), x + size - 2 - tinyW(String(n)), y + size - 7, C.bo, C.k0);
  if (opts.sel) { put(x-1, y-1, C.bo); put(x+size, y-1, C.bo); put(x-1, y+size, C.bo); put(x+size, y+size, C.bo); }
}
function damageFlash(s) { if (s.hit) { frame(0, 0, W, H, C.alr, C.alr, C.alr); } }
function pauseVeil() { shade(0, 0, W, H, 11); }

// ============================================================================================ shared layouts
function pickup(x, y, ink, ol) {
  icon('venda', x, y, 16);
  const w = text('Venda', x+19, y+5, ink, ol);
  tiny('+2', x+22+w, y+6, C.bo, C.k0);
}
function promptLine(x, y) { return textW('Revisar el arcón') + 18; }

// inventory as a grid window: bag, worn pieces and the selected item
function invGrid(o) {
  const rows = 12/o.cols, gw = o.cols*24 - 2, gh = rows*24 - 2;
  const w = 8 + gw + 12 + 70 + 8, dy = 18 + Math.max(gh, 46) + 6, h = dy + 11*3 + 16;
  const x = o.x, y = o.anchorBottom ? o.y - h : o.y;
  o.chrome(x, y, w, h, gw);
  text('Morral', x+8, y+6, o.ink, o.ol);
  tiny('10/12', x + 8 + gw - tinyW('10/12'), y+7, o.mute, o.ol);
  BAG.forEach((it, i) => {
    const sx = x + 8 + (i % o.cols)*24, sy = y + 18 + Math.floor(i / o.cols)*24;
    slot(sx, sy, 22, it && it[0], it && it[1], o.slotFr, o.slotFill, { sel: i === BAG_SEL });
    if (it && o.tape) { put(sx+1, sy, C.g8); put(sx+2, sy, C.g8); put(sx, sy+1, C.g8); put(sx+1, sy+1, C.bo); }
  });
  const ex = x + 8 + gw + 12;
  text('Puesto', ex, y+6, o.ink, o.ol);
  EQUIP.forEach((e, i) => {
    const sx = ex + (i % 3)*24, sy = y + 18 + Math.floor(i / 3)*24;
    slot(sx, sy, 22, e[1], 1, o.slotFr, o.slotFill);
    if (!e[1]) tiny(e[0][0], sx+9, sy+8, o.mute);
  });
  const it = BAG[BAG_SEL];
  const nw = text(NAMES[it[0]], x+8, y+dy, o.ink, o.ol);
  tiny('x' + it[1], x + 12 + nw, y+dy+1, o.mute, o.ol);
  text(DETAIL[0], x+8, y+dy+11, o.mute, o.ol);
  text(DETAIL[1], x+8, y+dy+22, o.mute, o.ol);
  text('Z: usar    A S D F: al cinturón', x+8, y+dy+35, o.hint || o.mute, o.ol);
  return { x, y, w, h };
}

// body window (B): front and back, zone, wounds, totals
function bodyPanel(o, t) {
  const x = 56, y = 18, w = 368, h = 234;
  pauseVeil();
  o.chrome(x, y, w, h);
  text('Cuerpo', x+10, y+8, o.ink, o.ol);
  textR('Pausa', x+144, y+8, o.mute, o.ol);
  doll(x+2, y+22, 'front', 'l', o.style, t, { sel: true });
  doll(x+58, y+22, 'back', 'l', o.style, t, { sel: true });
  textC('Frente', x+47, y+110, o.mute, o.ol);
  textC('Espalda', x+109, y+110, o.mute, o.ol);
  // leader from the selected zone on the front figure
  hl(x+70, y+56, 82, o.line); vl(x+152, y+14, 43, o.line); hl(x+152, y+14, 4, o.line);
  const cx = x + 160, xr = x + w - 10;
  let cw = text(ZNAME[BODY.sel], cx, y+10, o.ink, o.ol);
  cw += text(stageOf(BODY.level[BODY.sel]), cx + cw + 8, y+10, C.v1, o.ol) + 8;
  tiny(BODY.level[BODY.sel] + '%', cx + cw + 6, y+11, o.ink, o.ol);
  EFFECTS.forEach((e, i) => { text(e[0], cx, y+26 + i*11, o.mute, o.ol); textR(e[1], xr, y+26 + i*11, o.val, o.ol); });
  text('Heridas', cx, y+56, o.ink, o.ol);
  WOUNDS.forEach((wd, i) => {
    const yy = y + 68 + i*11;
    const c = wd[0] === 'Abierta' && Math.floor(t*4) % 2 ? C.r1 : wd[2];
    rect(cx, yy+1, 5, 5, c); frame(cx-1, yy, 7, 7, C.k0, c, c);
    text(wd[0], cx+10, yy, o.ink, o.ol); textR(wd[1], xr, yy, o.mute, o.ol);
  });
  text('Todo el cuerpo', cx, y+108, o.ink, o.ol);
  TOTALS.forEach((e, i) => { text(e[0], cx, y+120 + i*11, o.mute, o.ol); textR(e[1], xr, y+120 + i*11, o.val, o.ol); });
  text('Resistencia', cx, y+174, o.mute, o.ol); bar(cx+62, y+172, 136, 9, RESIST, null, 'res', o.fr);
  text('Bruma', cx, y+188, o.mute, o.ol); bar(cx+62, y+186, 136, 9, BRUMA, null, 'bruma', o.fr);
  const legend = [['Limpia', o.clean], ['Expuesta', 'dith'], ['Infectada', C.v1], ['Tomada', C.v0]];
  legend.forEach((l, i) => {
    const lx = x + 12 + (i % 2)*68, ly = y + 126 + Math.floor(i/2)*13;
    if (l[1] === 'dith') { rect(lx+1, ly+1, 5, 5, o.clean); dith(lx+1, ly+1, 5, 5, C.v1, 8); } else rect(lx+1, ly+1, 5, 5, l[1]);
    frame(lx, ly, 7, 7, C.k0, C.k0, C.k0);
    text(l[0], lx+10, ly, o.ink, o.ol);
  });
  text('El contorno marca la zona.', x+12, y+156, o.mute, o.ol);
  text('Vendas sobre la figura.', x+12, y+167, o.mute, o.ol);
  text('Flechas: elegir zona     B: cerrar', x+12, y+h-18, o.hint || o.mute, o.ol);
}

// ============================================================================================ A: cuaderno de campo
const A = {
  name: 'Cuaderno de campo',
  fr: [C.k0, C.bo, C.k5],
  status(s, t) {
    panel(8, 8, 24, 20, C.g9, ...this.fr);
    eye(13, 14, s.eye, C.k1, t);
    put(9, 7, C.g7); put(10, 7, C.g8);                       // tack
    bar(35, 9, 80, 9, s.hp, s.ghost, 'hp', this.fr, { blinkLow: s.blinkLow, hatch: true });
    bar(35, 20, 64, 7, s.st, null, 'st', this.fr, { tired: s.tired });
  },
  paper(x, y, w, h) {
    panel(x, y, w, h, C.g9, ...this.fr);
    for (let yy = y + 16; yy < y + h - 4; yy += 11) for (let i = x + 3; i < x + w - 3; i++) if (i % 2) put(i, yy, C.g8);
  },
  mini(s, t) {
    panel(8, 32, 34, 50, C.g9, ...this.fr);
    doll(9, 33, 'front', 's', 'ink', t);
    bar(10, 66, 30, 6, RESIST, null, 'res', this.fr);
    bar(10, 73, 30, 6, BRUMA, null, 'bruma', this.fr);
  },
  belt(s, t) {
    hl(184, 225, 112, C.k3); hl(184, 226, 112, C.k1);
    BELT.forEach((b, i) => {
      const x = 189 + i*26;
      vl(x+11, 225, 3, C.k3);
      slot(x, 228, 24, b && b[0], b && b[1], this.fr, C.g9);
      put(x+11, 230, C.k1); put(x+12, 230, C.k1);
      tiny(KEYS[i], x+10, 254, C.k1, C.g9);
    });
  },
  prompt(s, t) {
    const w = promptLine(), x = 240 - (w >> 1), y = 208;
    panel(x, y, w, 15, C.g9, ...this.fr);
    keybox('E', x+3, y+2, C.k0, C.bo, C.k5, C.g9, C.k1);
    text('Revisar el arcón', x+15, y+4, C.k1);
  },
  pickup(s, t) { pickup(8, 90, C.k1, C.g9); },
  clock(s, t) {
    panel(426, 8, 46, 15, C.g9, ...this.fr);
    bits(s.night ? GL.moon : GL.sun, 430, 13, { '#': C.k1, 'o': s.night ? C.g7 : C.p0 });
    text(s.night ? '20:15' : '10:30', 438, 12, C.k1);
    textR(s.night ? 'Torre derruida' : 'Cenizal', 472, 29, C.g9, C.k0);
  },
  inv(s, t) {
    invGrid({ x: 8, y: 32, cols: 4, ink: C.k1, mute: C.k3, slotFr: [C.k1, C.bo, C.k5], slotFill: C.bo, tape: true,
      chrome: (x, y, w, h, gw) => { this.paper(x, y, w, h); const sp = x + 8 + gw + 5; vl(sp, y+2, h-4, C.k5); vl(sp+1, y+2, h-4, C.k3);
        for (let yy = y+6; yy < y+h-4; yy += 8) put(sp, yy, C.k1); } });
  },
  body(s, t) {
    bodyPanel({ chrome: (x, y, w, h) => this.paper(x, y, w, h), ink: C.k1, mute: C.k3, val: C.r1, line: C.k3, style: 'ink',
      fr: this.fr, clean: C.bo }, t);
  }
};

// ============================================================================================ B: cuero, cuerda y hierro
const B = {
  name: 'Cuero, cuerda y hierro',
  fr: [C.k0, C.k4, C.k1],
  iron: [C.k0, C.g8, C.g6],
  status(s, t) {
    panel(8, 8, 24, 20, C.g7, ...this.iron);
    for (const [a, b] of [[3,3],[19,3],[3,15],[19,15]]) { put(8+a, 8+b, C.g9); put(9+a, 9+b, C.k0); }
    rect(12, 13, 16, 9, C.k0);
    eye(13, 14, s.eye, C.g8, t);
    const cover = s.eye === 'hidden' ? 4 : s.eye === 'dim' ? 2 : 0;          // iron shutters
    if (cover) { rect(12, 13, 16, cover, C.g6); hl(12, 13+cover, 16, C.k0); rect(12, 22-cover, 16, cover, C.g6); hl(12, 21-cover, 16, C.k0); }
    bar(35, 9, 80, 9, s.hp, s.ghost, 'hp', this.fr, { blinkLow: s.blinkLow });
    for (let i = 38; i < 112; i += 3) put(i, 10, C.k3);                     // stitching on the strap
    rect(113, 8, 4, 11, C.k3); frame(113, 8, 4, 11, C.k0, C.p0, C.k3); put(115, 13, C.k0);   // buckle
    bar(35, 20, 64, 7, s.st, null, 'st', this.fr, { tired: s.tired });
    rect(97, 19, 3, 9, C.k4); put(98, 21, C.k3); put(98, 24, C.k3); put(100, 22, C.k4); put(100, 25, C.k5);  // rope knot
  },
  leather(x, y, w, h) {
    panel(x, y, w, h, C.k2, ...this.fr);
    for (let i = x+4; i < x+w-4; i += 3) { put(i, y+3, C.k4); put(i, y+h-4, C.k4); }
    for (let j = y+5; j < y+h-4; j += 3) { put(x+3, j, C.k4); put(x+w-4, j, C.k4); }
    for (const [a, b] of [[x+1, y+1], [x+w-3, y+1], [x+1, y+h-3], [x+w-3, y+h-3]]) { put(a, b, C.p0); put(a+1, b+1, C.k3); }
  },
  mini(s, t) {
    this.leather(8, 32, 36, 52);
    doll(10, 34, 'front', 's', 'leather', t);
    bar(11, 68, 30, 6, RESIST, null, 'res', this.fr);
    bar(11, 75, 30, 6, BRUMA, null, 'bruma', this.fr);
  },
  belt(s, t) {
    rect(176, 236, 128, 8, C.k1); hl(176, 235, 128, C.k0); hl(176, 244, 128, C.k0);
    for (let i = 177; i < 303; i += 3) { put(i, 237, C.k3); put(i, 242, C.k3); }
    BELT.forEach((b, i) => {
      const x = 189 + i*26;
      slot(x, 228, 24, b && b[0], b && b[1], this.fr, C.k2);
      put(x+11, 229, C.p0); put(x+12, 229, C.k3);
      tiny(KEYS[i], x+10, 254, C.p0, C.k0);
    });
  },
  prompt(s, t) {
    const w = promptLine(), x = 240 - (w >> 1), y = 208;
    panel(x, y, w, 15, C.k2, ...this.fr);
    keybox('E', x+3, y+2, C.k0, C.g8, C.g6, C.g7, C.k0);
    text('Revisar el arcón', x+15, y+4, C.g9);
  },
  pickup(s, t) { pickup(8, 92, C.g9, C.k0); },
  clock(s, t) {
    panel(426, 8, 46, 15, C.g7, ...this.iron);
    bits(s.night ? GL.moon : GL.sun, 430, 13, { '#': C.k0, 'o': s.night ? C.g9 : C.p1 });
    text(s.night ? '20:15' : '10:30', 438, 12, C.k0);
    textR(s.night ? 'Torre derruida' : 'Cenizal', 472, 29, C.g9, C.k0);
  },
  inv(s, t) {
    const r = invGrid({ x: 120, y: 224, anchorBottom: true, cols: 6, ink: C.g9, mute: C.k5, hint: C.k5, slotFr: [C.k0, C.k3, C.k1], slotFill: C.k1,
      chrome: (x, y, w, h) => {
        this.leather(x, y, w, h);
        // flap folded back over the top edge, with its strap and buckle
        rect(x+20, y-6, w-40, 6, C.k3); hl(x+20, y-7, w-40, C.k0); vl(x+19, y-6, 6, C.k0); vl(x+w-20, y-6, 6, C.k0);
        for (let i = x+22; i < x+w-22; i += 3) put(i, y-4, C.k4);
        rect(x+w/2-3, y-9, 6, 12, C.k1); frame(x+w/2-4, y-10, 8, 6, C.k0, C.p0, C.k3);
      } });
    vl(r.x + 8 + 142 + 5, r.y + 4, r.h - 8, C.k1);
  },
  body(s, t) {
    bodyPanel({ chrome: (x, y, w, h) => this.leather(x, y, w, h), ink: C.g9, mute: C.k5, val: C.p1, line: C.k4, style: 'normal',
      fr: this.fr, clean: C.k5 }, t);
  }
};

// ============================================================================================ C: bruma
const Cs = {
  name: 'Bruma',
  fr: [C.k0, C.g7, C.s0],
  // the fog takes the tone of the hour: pale by day, dark at night or in pause
  pal(s) { return (s.night || s.paused) ? { f: C.k0, f2: C.s0, ink: C.g9, mute: C.g8, ol: C.k0, dark: true }
                                         : { f: C.g9, f2: C.bo, ink: C.k1, mute: C.k3, ol: C.g9, dark: false }; },
  fog(x, y, w, h, lvl, c, edge) {
    edge = edge || 6;
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
      const e = Math.min(i, j, w-1-i, h-1-j);
      const l = e < edge ? Math.round(lvl * e / edge) : lvl;
      if (bay(x+i, y+j) < l) put(x+i, y+j, c);
    }
  },
  status(s, t) {
    const p = this.pal(s);
    this.fog(4, 4, 118, 28, 11, p.f);
    rect(10, 10, 20, 16, C.k0); dith(10, 10, 20, 16, C.s0, 5);
    frame(8, 8, 24, 20, ...this.fr);
    eye(13, 14, s.eye, C.g8, t);
    bar(35, 9, 80, 9, s.hp, s.ghost, 'hp', this.fr, { blinkLow: s.blinkLow, dissolve: true });
    bar(35, 20, 64, 7, s.st, null, 'st', this.fr, { tired: s.tired, dissolve: true });
  },
  mini(s, t) {
    const p = this.pal(s);
    this.fog(2, 204, 108, 64, 16, p.f, 8);
    const drift = Math.round(Math.sin(t*1.3));
    doll(8, 214 + drift, 'front', 'm', p.dark ? 'fog' : 'fogday', t);
    bits(GL.shield, 56, 240, { '#': C.s1, 'o': C.s2 }); bar(63, 239, 40, 7, RESIST, null, 'res', this.fr, { dissolve: true });
    bits(GL.mist, 56, 250, { '#': C.v0, 'o': C.v1 }); bar(63, 249, 40, 7, BRUMA, null, 'bruma', this.fr, { dissolve: true });
  },
  belt(s, t) {
    const p = this.pal(s);
    this.fog(181, 220, 118, 44, 14, p.f);
    BELT.forEach((b, i) => {
      const x = 189 + i*26;
      rect(x+2, 230, 20, 20, C.k0); dith(x+2, 230, 20, 20, C.s0, 4);
      frame(x, 228, 24, 24, ...this.fr);
      if (b) { icon(b[0], x+2, 230, 20); if (b[1] > 1) tiny(String(b[1]), x+22-tinyW(String(b[1])), 245, C.bo, C.k0); }
      tiny(KEYS[i], x+10, 254, p.ink, p.ol);
    });
  },
  prompt(s, t) {
    const p = this.pal(s), w = promptLine(), x = 240 - (w >> 1), y = 208;
    this.fog(x-8, y-4, w+16, 23, 16, p.f);
    keybox('E', x+3, y+2, C.k0, C.g7, C.s0, C.k0, C.g9);
    text('Revisar el arcón', x+15, y+4, p.ink);
  },
  pickup(s, t) { const p = this.pal(s); this.fog(4, 30, 72, 24, 16, p.f); pickup(8, 34, p.ink); },
  clock(s, t) {
    const p = this.pal(s);
    this.fog(406, 3, 70, 34, 16, p.f);
    bits(s.night ? GL.moon : GL.sun, 430, 11, { '#': p.mute, 'o': s.night ? C.s2 : C.p0 });
    text(s.night ? '20:15' : '10:30', 438, 10, p.ink);
    textR(s.night ? 'Torre derruida' : 'Cenizal', 470, 23, p.mute);
  },
  inv(s, t) {
    const p = this.pal(s), x = 298, y = 20, w = 174, h = 232;
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const l = i < 14 ? i + 3 : 16; if (bay(x+i, y+j) < l) put(x+i, y+j, p.f); }
    dith(x+14, y+2, w-16, h-4, p.f2, 2);
    frame(x, y, w, h, ...this.fr);
    text('Puesto', x+10, y+8, p.ink);
    EQUIP.forEach((e, i) => { const sx = x + 8 + i*24; slot(sx, y+20, 22, e[1], 1, this.fr, C.k0); if (!e[1]) tiny(e[0][0], sx+9, y+28, C.g7); });
    text('Morral', x+10, y+48, p.ink); tiny('10/12', x + w - 10 - tinyW('10/12'), y+49, p.mute);
    let row = 0;
    BAG.forEach((it, i) => {
      if (!it) return;
      const yy = y + 58 + row*16; row++;
      if (i === BAG_SEL) { rect(x+6, yy-1, w-12, 18, C.s0); frame(x+5, yy-2, w-10, 20, C.k0, C.g8, C.s0); }
      icon(it[0], x+10, yy, 16);
      text(NAMES[it[0]], x+30, yy+5, i === BAG_SEL ? C.bo : p.ink);
      if (it[1] > 1) tiny('x' + it[1], x + w - 12 - tinyW('x' + it[1]), yy+6, i === BAG_SEL ? C.g9 : p.mute);
    });
    text('2 huecos libres', x+30, y + 58 + row*16 + 4, p.mute);
    // floating detail next to the selected row
    const ty = y + 58 + 1*16 - 6;
    this.fog(164, ty-8, 140, 66, 16, p.f);
    frame(170, ty-2, 126, 54, ...this.fr);
    text(NAMES[BAG[BAG_SEL][0]], 176, ty+4, p.ink);
    text(DETAIL[0], 176, ty+16, p.mute);
    text(DETAIL[1], 176, ty+27, p.mute);
    text('Z: usar  A S D F: al cint.', 176, ty+39, p.mute);
  },
  body(s, t) {
    bodyPanel({ chrome: (x, y, w, h) => { this.fog(x-8, y-8, w+16, h+16, 16, C.k0, 8); dith(x+2, y+2, w-4, h-4, C.s0, 2); frame(x, y, w, h, ...this.fr); },
      ink: C.g9, mute: C.g8, val: C.p1, line: C.g7, style: 'fog', fr: this.fr, clean: C.g7, ol: null }, t);
  }
};

// ============================================================================================ D: hierro forjado y vela
const D = {
  name: 'Hierro forjado y vela',
  fr: [C.k0, C.g8, C.g6],
  wood: [C.k0, C.k4, C.k1],
  lantern(s, t) {
    panel(8, 8, 24, 20, C.k1, ...this.fr);
    vl(12, 11, 14, C.g6); vl(27, 11, 14, C.g6);                              // lantern bars
    rect(18, 21, 4, 5, C.g9); vl(18, 21, 5, C.bo); put(21, 25, C.g8);      // candle
    rect(15, 25, 10, 2, C.g7); hl(15, 25, 10, C.g8);                        // holder
    const f = Math.floor(t*8) % 3, e = s.eye;
    if (e === 'hidden') { put(20, 19 - f % 2, C.g7); put(19, 17, C.g7); put(20, 15 + f % 2, C.g6); put(20, 20, C.k0); }
    else {
      const core = C.bo, mid = e === 'sus' ? C.amb : e === 'seen' ? C.alr : C.p1, out = e === 'sus' ? C.amb : e === 'seen' ? C.alr : C.rv;
      const tall = e === 'dim' ? 3 : 6;
      if (e !== 'dim') for (let j = 12; j < 22; j++) for (let i = 13; i < 27; i++) {
        const d = Math.abs(i - 19.5) + Math.abs(j - 17); if (d < 7 && bay(i, j) < 5 - d/2) put(i, j, e === 'lit' ? C.p0 : mid);
      }
      for (let j = 0; j < tall; j++) {
        const yy = 20 - j, wdt = j === tall - 1 ? 1 : (j < 2 || tall < 4) ? 2 : 3;
        const xx = 19 + ((j === tall - 1 && f === 1) ? 1 : 0) - (wdt === 3 ? 1 : 0);
        for (let i = 0; i < wdt; i++) put(xx + i, yy, j === 0 ? out : (j < tall - 2 && i === (wdt >> 1)) ? core : mid);
      }
    }
  },
  status(s, t) {
    this.lantern(s, t);
    put(8+11, 7, C.g8); put(8+12, 7, C.g8);                                  // hanging ring
    bar(35, 9, 80, 9, s.hp, s.ghost, 'hp', this.fr, { blinkLow: s.blinkLow });
    bar(35, 20, 64, 7, s.st, null, 'st', this.fr, { tired: s.tired });
    for (const [x, y] of [[36, 13], [113, 13], [36, 23], [97, 23]]) { put(x, y, C.g9); }
    rect(115, 11, 2, 5, C.g7); put(115, 11, C.g9);                          // forged end caps
    rect(99, 21, 2, 5, C.g7); put(99, 21, C.g9);
  },
  woodPanel(x, y, w, h) {
    panel(x, y, w, h, C.k1, ...this.wood);
    for (let j = y+4; j < y+h-3; j += 5) for (let i = x+3; i < x+w-3; i++) if ((i*7 + j*3) % 11 < 6) put(i, j, C.k2);
    for (const [a, b, dx, dy] of [[x, y, 1, 1], [x+w-1, y, -1, 1], [x, y+h-1, 1, -1], [x+w-1, y+h-1, -1, -1]]) {
      for (let k = 1; k < 7; k++) { put(a + dx*k, b + dy, C.g7); put(a + dx, b + dy*k, C.g7); }
      put(a + dx*2, b + dy*2, C.g9);
    }
  },
  mini(s, t) {
    // relicario: wooden niche with a pointed top, the figure inside is always visible
    for (let k = 0; k < 12; k++) { const half = 2 + k*2; hl(30 - half, 199 + k, half*2, k === 0 ? C.k0 : C.k1); put(30 - half, 199 + k, C.k0); put(29 + half, 199 + k, C.k0); put(31 - half, 199 + k, C.k4); }
    this.woodPanel(8, 210, 44, 52);
    rect(12, 213, 36, 44, C.k0); dith(12, 213, 36, 44, C.k1, 5);
    doll(8, 212, 'front', 'm', 'normal', t);
    bits(GL.shield, 56, 239, { '#': C.g6, 'o': C.s2 }); bar(63, 238, 44, 7, RESIST, null, 'res', this.fr);
    bits(GL.mist, 56, 249, { '#': C.v0, 'o': C.v1 }); bar(63, 248, 44, 7, BRUMA, null, 'bruma', this.fr);
  },
  belt(s, t) {
    BELT.forEach((b, i) => {
      const x = 189 + i*26;
      slot(x, 228, 24, b && b[0], b && b[1], this.wood, C.k2);
      for (const [a, c] of [[x+2, 230], [x+20, 230], [x+2, 248], [x+20, 248]]) { put(a, c, C.g8); put(a+1, c, C.g7); put(a, c+1, C.g7); }
      tiny(KEYS[i], x+10, 254, C.k5, C.k0);
    });
  },
  prompt(s, t) {
    const w = promptLine(), x = 240 - (w >> 1), y = 208;
    panel(x, y, w, 15, C.g6, ...this.fr);
    keybox('E', x+3, y+2, C.k0, C.k4, C.k1, C.k2, C.bo);
    text('Revisar el arcón', x+15, y+4, C.bo);
  },
  pickup(s, t) { pickup(8, 34, C.bo, C.k0); },
  clock(s, t) {
    this.woodPanel(426, 8, 46, 15);
    bits(s.night ? GL.moon : GL.sun, 430, 13, { '#': C.g8, 'o': s.night ? C.g9 : C.p1 });
    text(s.night ? '20:15' : '10:30', 438, 12, C.bo);
    textR(s.night ? 'Torre derruida' : 'Cenizal', 472, 29, C.g9, C.k0);
  },
  inv(s, t) {
    invGrid({ x: 8, y: 196, anchorBottom: true, cols: 4, ink: C.bo, mute: C.k5, slotFr: [C.k0, C.k3, C.k0], slotFill: C.k0,
      chrome: (x, y, w, h, gw) => {
        // botica: the lid stands open above the box, hinged with iron
        for (let k = 0; k < 10; k++) { hl(x + 6 + k, y - 10 + k, w - 12 - 2*k, k === 0 ? C.k0 : (k % 3 ? C.k2 : C.k1)); put(x + 5 + k, y - 10 + k, C.k0); put(x + w - 7 - k, y - 10 + k, C.k0); }
        this.woodPanel(x, y, w, h);
        rect(x + 20, y - 2, 6, 4, C.g7); rect(x + w - 26, y - 2, 6, 4, C.g7); put(x + 21, y - 1, C.g9); put(x + w - 25, y - 1, C.g9);
        const sp = x + 8 + gw + 5; vl(sp, y+3, h-6, C.k0); vl(sp+1, y+3, h-6, C.k3);
      } });
  },
  body(s, t) {
    bodyPanel({ chrome: (x, y, w, h) => this.woodPanel(x, y, w, h), ink: C.bo, mute: C.k5, val: C.p1, line: C.k4, style: 'normal',
      fr: this.fr, clean: C.k5, ol: C.k0 }, t);
  }
};


// ============================================================================================ E y F: vela de D con cuero de B
const IRON = [C.k0, C.g8, C.g6];
function strapBars(s, buckleIron) {
  bar(35, 9, 80, 9, s.hp, s.ghost, 'hp', B.fr, { blinkLow: s.blinkLow });
  for (let i = 38; i < 112; i += 3) put(i, 10, C.k3);
  if (buckleIron) { rect(113, 8, 4, 11, C.g6); frame(113, 8, 4, 11, C.k0, C.g9, C.g6); put(115, 13, C.k0); }
  else { rect(113, 8, 4, 11, C.k3); frame(113, 8, 4, 11, C.k0, C.p0, C.k3); put(115, 13, C.k0); }
  bar(35, 20, 64, 7, s.st, null, 'st', B.fr, { tired: s.tired });
  rect(97, 20, 2, 7, C.k4); put(97, 22, C.k3); put(98, 25, C.k3);           // rope end
  vl(99, 21, 5, C.g8); vl(100, 21, 5, C.g6); put(99, 20, C.k0); put(99, 26, C.k0);  // iron ring
}
function ironCorners(x, y, w, h, len) {
  for (const [a, b, dx, dy] of [[x, y, 1, 1], [x+w-1, y, -1, 1], [x, y+h-1, 1, -1], [x+w-1, y+h-1, -1, -1]]) {
    for (let k = 1; k < len; k++) { put(a + dx*k, b + dy, C.g7); put(a + dx, b + dy*k, C.g7); }
    put(a + dx*2, b + dy*2, C.g9);
  }
}
function leatherBelt(s, t) {
  rect(176, 236, 128, 8, C.k1); hl(176, 235, 128, C.k0); hl(176, 244, 128, C.k0);
  for (let i = 177; i < 303; i += 3) { put(i, 237, C.k3); put(i, 242, C.k3); }
  rect(300, 234, 5, 12, C.g6); frame(300, 234, 5, 12, C.k0, C.g9, C.g6);   // iron buckle at the end of the belt
  BELT.forEach((b, i) => {
    const x = 189 + i*26;
    slot(x, 228, 24, b && b[0], b && b[1], B.fr, C.k2);
    ironCorners(x+1, 229, 22, 22, 4);
    tiny(KEYS[i], x+10, 254, C.k5, C.k0);
  });
}
const E = {
  name: 'Vela y correa (D con algo de B)',
  fr: B.fr,
  status(s, t) {
    D.lantern(s, t);
    hl(18, 7, 4, C.k3); put(18, 7, C.k0); put(21, 7, C.k0);               // leather tab the lantern hangs from
    strapBars(s, true);
  },
  mini(s, t) { D.mini(s, t); },
  belt: leatherBelt,
  prompt(s, t) { B.prompt(s, t); },
  pickup(s, t) { D.pickup(s, t); },
  clock(s, t) { D.clock(s, t); },
  inv(s, t) { D.inv(s, t); },
  body(s, t) { D.body(s, t); }
};
const F = {
  name: 'Vela y alforja (mitad D, mitad B)',
  fr: B.fr,
  status(s, t) { E.status(s, t); },
  mini(s, t) {
    // the relicario hangs from two leather straps; the bars sit on a stitched leather tab
    vl(14, 192, 8, C.k3); vl(15, 192, 8, C.k1); vl(45, 192, 8, C.k3); vl(46, 192, 8, C.k1);
    D.mini(s, t);
    B.leather(53, 234, 56, 26);
    bits(GL.shield, 57, 239, { '#': C.g6, 'o': C.s2 }); bar(64, 238, 42, 7, RESIST, null, 'res', IRON);
    bits(GL.mist, 57, 249, { '#': C.v0, 'o': C.v1 }); bar(64, 248, 42, 7, BRUMA, null, 'bruma', IRON);
  },
  belt: leatherBelt,
  prompt(s, t) { B.prompt(s, t); },
  pickup(s, t) { D.pickup(s, t); },
  clock(s, t) { B.clock(s, t); },
  inv(s, t) {
    const r = invGrid({ x: 120, y: 224, anchorBottom: true, cols: 6, ink: C.g9, mute: C.k5, hint: C.k5, slotFr: [C.k0, C.k3, C.k1], slotFill: C.k1,
      chrome: (x, y, w, h) => {
        B.leather(x, y, w, h);
        ironCorners(x, y, w, h, 8);
        rect(x+20, y-6, w-40, 6, C.k3); hl(x+20, y-7, w-40, C.k0); vl(x+19, y-6, 6, C.k0); vl(x+w-20, y-6, 6, C.k0);
        for (let i = x+22; i < x+w-22; i += 3) put(i, y-4, C.k4);
        rect(x+w/2-3, y-9, 6, 12, C.k1); rect(x+w/2-4, y-10, 8, 6, C.g6); frame(x+w/2-4, y-10, 8, 6, C.k0, C.g9, C.g6);
      } });
    vl(r.x + 8 + 142 + 5, r.y + 4, r.h - 8, C.k1);
  },
  body(s, t) {
    bodyPanel({ chrome: (x, y, w, h) => {
        D.woodPanel(x, y, w, h);
        // stitched leather band inside the wooden frame
        for (let i = x+5; i < x+w-5; i++) { put(i, y+5, C.k2); put(i, y+h-6, C.k2); }
        for (let j = y+5; j < y+h-5; j++) { put(x+5, j, C.k2); put(x+w-6, j, C.k2); }
        for (let i = x+7; i < x+w-7; i += 3) { put(i, y+5, C.k4); put(i, y+h-6, C.k4); }
        for (let j = y+7; j < y+h-7; j += 3) { put(x+5, j, C.k4); put(x+w-6, j, C.k4); }
      }, ink: C.bo, mute: C.k5, val: C.p1, line: C.k4, style: 'normal', fr: B.fr, clean: C.k5, ol: C.k0 }, t);
  }
};

const SKINS = { E, F, D, B, A, C: Cs };
const STATES = {
  explore: { bg: 'bg_dia', label: 'Explorando' },
  inv:     { bg: 'bg_dia', label: 'Inventario abierto' },
  body:    { bg: 'bg_dia', label: 'Cuerpo (B)' },
  danger:  { bg: 'bg_noche', label: 'Golpe y vida baja' },
  stealth: { bg: 'bg_noche', label: 'Sigilo: el ojo' }
};

function render(skinKey, stateKey, t) {
  const sk = SKINS[skinKey], st = STATES[stateKey], s = sceneState(stateKey, t);
  bg(st.bg);
  if (stateKey === 'body') { s.paused = true; sk.body(s, t); return; }
  if (stateKey !== 'inv') sk.mini(s, t);
  sk.belt(s, t);
  if (!(stateKey === 'inv' && skinKey === 'C')) sk.clock(s, t);
  if (stateKey === 'explore') { sk.prompt(s, t); sk.pickup(s, t); }
  if (stateKey === 'inv') sk.inv(s, t);
  sk.status(s, t);
  if (stateKey === 'inv' && (skinKey === 'D' || skinKey === 'E' || skinKey === 'F')) sk.mini(s, t);
  damageFlash(s);
}

// ============================================================================================ page
const views = [];
function attach(canvas, skin, state, scale) {
  canvas.width = W; canvas.height = H;
  canvas.style.width = (W*scale) + 'px'; canvas.style.height = (H*scale) + 'px';
  const v = { canvas, cx: canvas.getContext('2d'), skin, state, scale, img: null };
  v.img = v.cx.createImageData(W, H);
  views.push(v);
  return v;
}
function paint(v, t) {
  render(v.skin, v.state, t);
  v.img.data.set(buf);
  v.cx.putImageData(v.img, 0, 0);
  let n = 0; for (let i = 0; i < hudMask.length; i++) n += hudMask[i];
  v.hudPixels = n; v.bad = badPixels;
}
window.HUD = { attach, paint, views, SKINS, STATES, loadImages, W, H, lightWord };
}

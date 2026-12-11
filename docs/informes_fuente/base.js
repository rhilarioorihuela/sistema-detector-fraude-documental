// Utilidades de dibujo SVG + render a PNG con resvg-wasm (sin binarios nativos).
const fs = require('fs');
const path = require('path');
const { Resvg, initWasm } = require('@resvg/resvg-wasm');

const C = {
  navy: '#0f2540', ink: '#1e293b', slate: '#475569', mute: '#64748b', soft: '#94a3b8', line: '#d6dee8',
  bg: '#f4f7fb', white: '#ffffff',
  c1: '#64748b', c2: '#2563eb', c3: '#0d9488', c4: '#ea580c', c5: '#7c3aed', c6: '#16a34a', tr: '#334155',
  amber: '#f59e0b', red: '#dc2626', green: '#16a34a', teal: '#0d9488', blue: '#2563eb', violet: '#7c3aed',
  orange: '#ea580c', pink: '#db2777', cyan: '#0891b2',
};

function mix(hex, t, base = '#ffffff') { // t = 0 -> base, 1 -> hex
  const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const a = p(hex), b = p(base);
  return '#' + a.map((v, i) => Math.round(b[i] + (v - b[i]) * t).toString(16).padStart(2, '0')).join('');
}
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

// ancho aproximado de texto (Segoe UI) para partir líneas
function wrap(str, maxPx, size, mono = false) {
  const k = mono ? 0.55 : 0.5;
  const maxCh = Math.max(4, Math.floor(maxPx / (size * k)));
  const out = []; let cur = '';
  for (const w of String(str).split(' ')) {
    if (!cur) cur = w;
    else if ((cur + ' ' + w).length <= maxCh) cur += ' ' + w;
    else { out.push(cur); cur = w; }
  }
  if (cur) out.push(cur);
  return out;
}

function T(x, y, s, o = {}) {
  const { size = 22, w = 400, fill = C.ink, anchor = 'start', mono = false, lh = 1.3, op = 1, italic = false, ls = 0 } = o;
  const fam = mono ? 'Consolas' : 'Segoe UI';
  const lines = Array.isArray(s) ? s : (o.wrap ? wrap(s, o.wrap, size, mono) : [s]);
  return `<text${mono ? ' xml:space="preserve"' : ''} x="${x}" y="${y}" font-family="${fam}" font-size="${size}" font-weight="${w}" fill="${fill}" fill-opacity="${op}" text-anchor="${anchor}"${italic ? ' font-style="italic"' : ''}${ls ? ` letter-spacing="${ls}"` : ''}>` +
    lines.map((l, i) => `<tspan x="${x}" dy="${i ? size * lh : 0}">${esc(l)}</tspan>`).join('') + '</text>';
}
// alto que ocupa un bloque de texto
const hT = (s, o = {}) => {
  const size = o.size || 22, lh = o.lh || 1.3;
  const n = Array.isArray(s) ? s.length : (o.wrap ? wrap(s, o.wrap, size, o.mono).length : 1);
  return n * size * lh;
};

function R(x, y, w, h, o = {}) {
  const { fill = C.white, stroke = 'none', sw = 2, r = 14, shadow = false, dash = null, op = 1 } = o;
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" fill-opacity="${op}" stroke="${stroke}" stroke-width="${sw}"${dash ? ` stroke-dasharray="${dash}"` : ''}${shadow ? ' filter="url(#sh)"' : ''}/>`;
}
function Circ(cx, cy, r, o = {}) {
  const { fill = C.white, stroke = 'none', sw = 2, op = 1 } = o;
  return `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${fill}" fill-opacity="${op}" stroke="${stroke}" stroke-width="${sw}"/>`;
}
function L(x1, y1, x2, y2, o = {}) {
  const { stroke = C.soft, sw = 2, dash = null, op = 1 } = o;
  return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="${sw}" stroke-opacity="${op}"${dash ? ` stroke-dasharray="${dash}"` : ''} stroke-linecap="round"/>`;
}
// flecha por una lista de puntos [[x,y],...] con punta al final
function A(pts, o = {}) {
  const { stroke = C.slate, sw = 3, dash = null, head = 13 } = o;
  const [x1, y1] = pts[pts.length - 2], [x2, y2] = pts[pts.length - 1];
  const ang = Math.atan2(y2 - y1, x2 - x1);
  const bx = x2 - head * Math.cos(ang), by = y2 - head * Math.sin(ang);
  const p = pts.slice(0, -1).concat([[bx, by]]).map(q => q.join(',')).join(' ');
  const w = head * 0.62;
  const h1 = [x2, y2], h2 = [bx + w * Math.sin(ang), by - w * Math.cos(ang)], h3 = [bx - w * Math.sin(ang), by + w * Math.cos(ang)];
  return `<polyline points="${p}" fill="none" stroke="${stroke}" stroke-width="${sw}" stroke-linejoin="round" stroke-linecap="round"${dash ? ` stroke-dasharray="${dash}"` : ''}/>` +
    `<polygon points="${[h1, h2, h3].map(q => q.join(',')).join(' ')}" fill="${stroke}"/>`;
}
// píldora con texto centrado
function Pill(x, y, text, o = {}) {
  const { size = 17, fill = C.bg, color = C.ink, stroke = 'none', mono = false, w: fw = null, padX = 14, h = size * 1.9, weight = 600 } = o;
  const w = fw || Math.round(String(text).length * size * (mono ? 0.56 : 0.52) + padX * 2);
  return { w, svg: R(x, y, w, h, { fill, stroke, r: h / 2, sw: 1.5 }) + T(x + w / 2, y + h / 2 + size * 0.35, text, { size, fill: color, anchor: 'middle', mono, w: weight }) };
}
// encabezado de la figura
function Head(kicker, title, color = C.c4, W = 1600) {
  return R(0, 0, W, 8, { fill: color, r: 0 }) +
    T(48, 62, kicker.toUpperCase(), { size: 17, w: 700, fill: color, ls: 2.2 }) +
    T(48, 104, title, { size: 34, w: 700, fill: C.navy });
}
function Svg(W, H, body, bg = C.white) {
  return `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
<defs>
  <filter id="sh" x="-8%" y="-8%" width="116%" height="124%"><feDropShadow dx="0" dy="5" stdDeviation="7" flood-color="#0b1b2e" flood-opacity="0.13"/></filter>
  <filter id="sh2" x="-8%" y="-8%" width="116%" height="124%"><feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#000000" flood-opacity="0.35"/></filter>
  <linearGradient id="gNavy" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b1d33"/><stop offset="0.55" stop-color="#12345a"/><stop offset="1" stop-color="#0e4d6b"/></linearGradient>
  <linearGradient id="gOrange" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f97316"/><stop offset="1" stop-color="#c2410c"/></linearGradient>
  <linearGradient id="gHeat" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1e3a8a"/><stop offset="0.35" stop-color="#0891b2"/><stop offset="0.6" stop-color="#facc15"/><stop offset="0.8" stop-color="#f97316"/><stop offset="1" stop-color="#dc2626"/></linearGradient>
  <radialGradient id="gBlob" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#ef4444" stop-opacity="0.95"/><stop offset="0.45" stop-color="#f97316" stop-opacity="0.75"/><stop offset="0.75" stop-color="#facc15" stop-opacity="0.35"/><stop offset="1" stop-color="#facc15" stop-opacity="0"/></radialGradient>
</defs>
<rect width="${W}" height="${H}" fill="${bg}"/>
${body}
</svg>`;
}

let listo = null;
async function iniciar() {
  if (!listo) listo = initWasm(fs.readFileSync(require.resolve('@resvg/resvg-wasm/index_bg.wasm')));
  return listo;
}
const FUENTES = ['segoeui.ttf', 'segoeuib.ttf', 'seguisb.ttf', 'consola.ttf', 'consolab.ttf', 'seguisym.ttf']
  .map(f => path.join('C:/Windows/Fonts', f)).filter(f => fs.existsSync(f)).map(f => fs.readFileSync(f));

async function render(nombre, svg, ancho = 2000) {
  await iniciar();
  const dir = path.join(__dirname, 'img');
  fs.writeFileSync(path.join(dir, nombre + '.svg'), svg);
  const r = new Resvg(svg, { fitTo: { mode: 'width', value: ancho }, font: { fontBuffers: FUENTES, defaultFontFamily: 'Segoe UI', loadSystemFonts: false } });
  const png = r.render().asPng();
  fs.writeFileSync(path.join(dir, nombre + '.png'), png);
  return png.length;
}
const dataUri = (p) => 'data:image/' + (p.endsWith('.png') ? 'png' : 'jpeg') + ';base64,' + fs.readFileSync(p).toString('base64');

module.exports = { C, mix, esc, wrap, T, hT, R, Circ, L, A, Pill, Head, Svg, render, dataUri };

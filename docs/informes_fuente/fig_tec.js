// Infografías del informe de tecnologías (para no especialistas).
const { C, mix, T, hT, R, Circ, L, A, Pill, Head, Svg, render, dataUri } = require('./base');
const EV = 'C:/Claude_carpeta/ForenseDOC_Sistema/datos/analisis/FD-2026-00006/evidencia/';

const gris = v => { const h = Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0'); return '#' + h + h + h; };

// ---------------------------------------------------------------- portada
function portada() {
  const W = 1600, H = 620;
  let s = R(0, 0, W, H, { fill: 'url(#gNavy)', r: 0 });
  for (let x = 0; x <= W; x += 40) s += L(x, 0, x, H, { stroke: '#ffffff', sw: 1, op: 0.05 });
  for (let y = 0; y <= H; y += 40) s += L(0, y, W, y, { stroke: '#ffffff', sw: 1, op: 0.05 });
  // boleta estilizada
  const bx = 1040, by = 70;
  let b = R(bx, by, 330, 500, { fill: '#fbfaf6', r: 10, shadow: false });
  b += R(bx + 70, by + 34, 190, 14, { fill: '#334155', r: 4 }) + R(bx + 100, by + 60, 130, 9, { fill: '#94a3b8', r: 4 });
  for (let i = 0; i < 7; i++) { b += R(bx + 30, by + 110 + i * 34, 150 - (i % 3) * 22, 10, { fill: '#94a3b8', r: 4 }) + R(bx + 250, by + 110 + i * 34, 50, 10, { fill: '#94a3b8', r: 4 }); }
  b += L(bx + 26, by + 360, bx + 304, by + 360, { stroke: '#64748b', sw: 2 });
  b += R(bx + 30, by + 400, 110, 18, { fill: '#1e293b', r: 4 }) + R(bx + 210, by + 396, 92, 26, { fill: '#1e293b', r: 4 });
  b += `<ellipse cx="${bx + 256}" cy="${by + 409}" rx="78" ry="40" fill="url(#gBlob)"/>`;
  s += `<g transform="rotate(-6 ${bx + 165} ${by + 250})" filter="url(#sh2)">${b}</g>`;
  // lupa con rejilla 8x8
  const lx = 1390, ly = 420, lr = 110;
  s += `<clipPath id="lupa"><circle cx="${lx}" cy="${ly}" r="${lr}"/></clipPath>`;
  let g = '';
  for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) {
    const v = Math.cos((2 * i + 1) * 2 * Math.PI / 16) * Math.cos((2 * j + 1) * 3 * Math.PI / 16);
    g += R(lx - lr + j * 27.5, ly - lr + i * 27.5, 27.5, 27.5, { fill: gris(128 + v * 110), r: 0 });
  }
  s += `<g clip-path="url(#lupa)">${g}</g>`;
  s += Circ(lx, ly, lr, { fill: 'none', stroke: '#e2e8f0', sw: 12 });
  s += `<line x1="${lx + 80}" y1="${ly + 80}" x2="${lx + 150}" y2="${ly + 150}" stroke="#e2e8f0" stroke-width="26" stroke-linecap="round"/>`;
  s += T(80, 150, 'FORENSEDOC 2.4', { size: 22, w: 700, fill: '#7dd3fc', ls: 4 });
  s += T(80, 225, 'Las tecnologías del sistema', { size: 58, w: 700, fill: '#ffffff' });
  s += T(80, 292, 'explicadas para no especialistas', { size: 40, w: 400, fill: '#e2e8f0' });
  s += R(80, 340, 420, 4, { fill: C.amber, r: 2 });
  s += T(80, 400, 'Píxeles, JPEG y frecuencias · huellas forenses · redes neuronales', { size: 22, fill: '#cbd5e1' });
  s += T(80, 434, 'umbrales y métricas · la aplicación web que lo une todo', { size: 22, fill: '#cbd5e1' });
  return Svg(W, H, s, C.navy);
}

// ---------------------------------------------------------------- la imagen son números
function numeros() {
  const W = 1600, H = 840;
  let s = Head('Tecnología 1 · la imagen digital', 'Para la computadora, una boleta es una cuadrícula de números', C.c2);
  // patrón 8x8: un trazo de «T»
  const M = [];
  for (let i = 0; i < 8; i++) { M.push([]); for (let j = 0; j < 8; j++) { const tinta = (i === 1 && j >= 1 && j <= 6) || (j >= 3 && j <= 4 && i >= 1 && i <= 6); M[i].push(tinta ? 38 + ((i * 7 + j * 3) % 25) : 236 + ((i * 5 + j * 11) % 18)); } }
  const panel = (x, t, sub, col) => R(x, 150, 360, 520, { fill: C.white, stroke: C.line, shadow: true }) + R(x, 150, 360, 8, { fill: col, r: 4 }) +
    T(x + 24, 196, t, { size: 21, w: 700, fill: C.navy }) + T(x + 24, 224, sub, { size: 16, fill: C.slate });
  s += '<g transform="translate(16,3) scale(0.98)">';
  // 1 persona
  s += panel(34, '1 · Lo que ve una persona', 'una cifra de la boleta', C.c1);
  s += R(64, 270, 300, 300, { fill: '#f7f5ef', r: 8, stroke: C.line, sw: 1 });
  s += T(214, 440, 'T', { size: 230, w: 700, fill: '#1f2937', anchor: 'middle', mono: true });
  s += R(150, 300, 128, 128, { fill: 'none', stroke: C.red, sw: 3, r: 4, dash: '8 5' });
  s += T(214, 610, 'recuadro: 8 × 8 píxeles ampliados', { size: 15, fill: C.red, anchor: 'middle' });
  // 2 números
  s += panel(434, '2 · Lo que ve la computadora', 'cada casilla: luz de 0 (negro) a 255 (blanco)', C.c2);
  const c = 38;
  for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) {
    const v = M[i][j], x = 462 + j * c, y = 262 + i * c;
    s += R(x, y, c - 2, c - 2, { fill: gris(v), r: 3 });
    s += T(x + c / 2 - 1, y + c / 2 + 5, String(v), { size: 13, mono: true, fill: v < 128 ? '#f8fafc' : '#334155', anchor: 'middle' });
  }
  s += T(614, 610, 'tinta = números bajos · papel = altos', { size: 15, fill: C.slate, anchor: 'middle' });
  // 3 RGB
  s += panel(834, '3 · Tres capas de color (RGB)', 'rojo, verde y azul superpuestos', C.c4);
  [['#ef4444', 'Rojo (R)'], ['#22c55e', 'Verde (G)'], ['#3b82f6', 'Azul (B)']].forEach(([col, n], k) => {
    const x = 880 + k * 46, y = 290 + k * 46;
    s += R(x, y, 200, 200, { fill: col, op: 0.32, stroke: col, sw: 3, r: 10 });
    s += T(x + 12, y + 26, n, { size: 16, w: 700, fill: mix(col, 0.8, '#000000') });
  });
  s += T(1014, 610, 'forma: (alto, ancho, 3)', { size: 16, mono: true, fill: C.slate, anchor: 'middle' });
  // 4 máscara
  s += panel(1234, '4 · La máscara (la respuesta)', '0 = intacto · 1 = alterado', C.red);
  for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) {
    const alt = i >= 3 && i <= 6 && j >= 2 && j <= 6, x = 1262 + j * c, y = 262 + i * c;
    s += R(x, y, c - 2, c - 2, { fill: alt ? mix(C.red, 0.85) : '#f1f5f9', r: 3 });
    s += T(x + c / 2 - 1, y + c / 2 + 5, alt ? '1' : '0', { size: 14, mono: true, w: 700, fill: alt ? '#fff' : '#94a3b8', anchor: 'middle' });
  }
  s += T(1414, 610, 'siempre en PNG, sin pérdida', { size: 15, fill: C.slate, anchor: 'middle' });
  [394, 794, 1194].forEach(x => { s += A([[x + 4, 410], [x + 36, 410]], { stroke: C.slate, sw: 3, head: 11 }); });
  s += '</g>';
  s += R(34, 700, 1532, 110, { fill: C.bg, r: 14 });
  s += T(64, 742, 'La boleta del ejemplo mide 660 × 1 102 píxeles: 727 320 casillas × 3 colores ≈ 2,2 millones de números.', { size: 21, w: 600, fill: C.ink });
  s += T(64, 776, 'La red no lee letras: busca cambios de patrón en esos números. Por eso funciona en cualquier idioma, pero una cifra copiada', { size: 18, fill: C.slate });
  s += T(64, 800, 'con la misma fuente deja pocas huellas en el RGB y hacen falta otras evidencias (JPEG, ruido, contexto).', { size: 18, fill: C.slate });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- JPEG
function jpeg() {
  const W = 1600, H = 900;
  let s = Head('Tecnología 2 · JPEG y frecuencias', 'Cómo se comprime una foto y dónde deja huellas', C.c3);
  const x0 = 34, w = 288, g = 23, y0 = 150, h = 400;
  const pasos = [
    ['1', 'Separa brillo y color', 'El ojo nota más el brillo que el color: el color se guarda con menos detalle.', C.c2],
    ['2', 'Bloques de 8 × 8', 'La imagen se corta en cuadritos de 64 píxeles que se tratan por separado.', C.c2],
    ['3', 'DCT: 64 «notas»', 'Cada bloque se reescribe como notas graves (fondo liso) y agudas (bordes). Sin pérdida.', C.c3],
    ['4', 'Cuantización', 'Cada nota se divide por un número de una tabla y se redondea: aquí se pierde información.', C.red],
    ['5', 'Empaquetado', 'Los números se comprimen sin pérdida y se guardan junto con la tabla.', C.c2],
  ];
  pasos.forEach(([n, t, d, col], i) => {
    const x = x0 + i * (w + g), dest = i === 3;
    s += R(x, y0, w, h, { fill: dest ? mix(C.red, 0.05) : C.white, stroke: dest ? C.red : C.line, sw: dest ? 3 : 2, shadow: true });
    s += Circ(x + 36, y0 + 40, 22, { fill: col }) + T(x + 36, y0 + 48, n, { size: 22, w: 700, fill: '#fff', anchor: 'middle' });
    s += T(x + 70, y0 + 48, t, { size: 21, w: 700, fill: C.navy });
    // ilustración
    const ix = x + 24, iy = y0 + 80, iw = w - 48;
    if (i === 0) { s += Circ(ix + 70, iy + 70, 52, { fill: '#cbd5e1' }) + Circ(ix + 150, iy + 70, 40, { fill: '#fca5a5', op: 0.8 }) + Circ(ix + 205, iy + 70, 40, { fill: '#93c5fd', op: 0.8 }); s += T(ix + 70, iy + 150, 'brillo', { size: 15, fill: C.slate, anchor: 'middle' }) + T(ix + 178, iy + 150, 'color', { size: 15, fill: C.slate, anchor: 'middle' }); }
    if (i === 1) { for (let a = 0; a < 4; a++) for (let b = 0; b < 6; b++) s += R(ix + 10 + b * 38, iy + 8 + a * 36, 36, 34, { fill: (a + b) % 2 ? '#e2e8f0' : '#f1f5f9', r: 2, stroke: '#94a3b8', sw: 1 }); }
    if (i === 2) {
      for (let u = 0; u < 4; u++) for (let v = 0; v < 4; v++) for (let a = 0; a < 8; a++) for (let b = 0; b < 8; b++) {
        const val = Math.cos((2 * a + 1) * u * Math.PI / 16) * Math.cos((2 * b + 1) * v * Math.PI / 16);
        s += R(ix + 16 + v * 58 + b * 6.2, iy + 2 + u * 38 + a * 4.3, 6.2, 4.3, { fill: gris(128 + val * 120), r: 0 });
      }
      s += T(ix + 16, iy + 170, 'grave', { size: 14, fill: C.slate }) + T(ix + 238, iy + 170, 'agudo', { size: 14, fill: C.slate, anchor: 'end' });
    }
    if (i === 3) {
      const vals = [['−415', '16', '−26'], ['  12', '11', '  1'], ['   3', '24', '  0'], ['  −2', '40', '  0']];
      s += T(ix + 6, iy + 20, 'nota  ÷  tabla  =', { size: 16, mono: true, fill: C.slate, w: 700 });
      vals.forEach((r, k) => { s += T(ix + 6, iy + 52 + k * 30, `${r[0].padStart(4)}  ÷ ${r[1].padStart(3)}  = ${r[2].padStart(3)}`, { size: 17, mono: true, fill: r[2].trim() === '0' ? C.red : C.ink, w: r[2].trim() === '0' ? 700 : 400 }); });
      s += T(ix + 6, iy + 180, 'las notas finas quedan en 0', { size: 15, fill: C.red, w: 700 });
    }
    if (i === 4) { s += T(ix + 8, iy + 40, '0110 1001 0011', { size: 20, mono: true, fill: C.slate }) + T(ix + 8, iy + 72, '1100 0101 1010', { size: 20, mono: true, fill: C.slate }) + R(ix + 8, iy + 98, iw - 16, 60, { fill: mix(C.c3, 0.12), r: 10 }) + T(ix + iw / 2, iy + 135, 'archivo .jpg + tabla', { size: 17, w: 700, fill: C.c3, anchor: 'middle' }); }
    s += T(x + 24, y0 + 290, d, { size: 17, fill: C.slate, wrap: w - 48, lh: 1.35 });
    if (i < 4) s += A([[x + w + 2, y0 + 40], [x + w + g - 2, y0 + 40]], { stroke: C.slate, sw: 3, head: 10 });
  });
  // huellas
  const hy = 610;
  const hu = [
    [1, 'Rejilla de bloques (BAG)', 'Un trozo pegado trae su propia rejilla, que no coincide con la del documento.', 'Módulo 1 y rama de frecuencia de la FFDN'],
    [2, 'Coeficientes DCT', 'La red los lee directamente del archivo, con la tabla real.', 'Entrada de la FFDN (paso 2 → paso 4)'],
    [3, 'Tabla de cuantización', 'Cada cámara o app usa la suya: delata calidad y origen.', 'Módulo 1: calidad JPEG estimada'],
  ];
  hu.forEach(([i, t, d, uso], k) => {
    const x = x0 + i * (w + g) + w / 2;
    s += A([[x, y0 + h + 4], [x, hy - 4]], { stroke: C.amber, sw: 3, dash: '6 5', head: 11 });
    const bx = 34 + k * 516;
    s += R(bx, hy, 500, 170, { fill: mix(C.amber, 0.08), stroke: mix(C.amber, 0.6), sw: 2 });
    s += T(bx + 24, hy + 38, 'HUELLA · ' + t, { size: 18, w: 700, fill: '#b45309' });
    s += T(bx + 24, hy + 72, d, { size: 17, fill: C.ink, wrap: 450, lh: 1.35 });
    s += T(bx + 24, hy + 148, 'Se usa en: ' + uso, { size: 16, fill: C.slate, italic: true });
  });
  s += T(48, 830, 'El revés: reenviar por WhatsApp o volver a escanear recomprime todo el documento y borra también las huellas de la alteración.', { size: 18, fill: C.slate, italic: true });
  s += T(48, 858, 'Por eso la red pierde acierto con compresión fuerte y el proyecto busca evidencia adicional en el contexto.', { size: 18, fill: C.slate, italic: true });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- cuatro huellas
function huellas() {
  const W = 1600, H = 820;
  let s = Head('Tecnología 3 · huellas de una alteración', 'Cuatro rastros que deja editar una cifra, y qué los borra', C.red);
  const w = 371, g = 16, y0 = 150, h = 630;
  const cartas = [
    ['Rejilla 8×8 (BAG)', 'Las costuras de los bloques JPEG. Un trozo pegado trae costuras desalineadas.', 'Módulo 1 (residuo) y rama de frecuencia de la FFDN', 'Una recompresión impone una sola rejilla a todo', C.c2],
    ['Ruido (SRM)', 'El «grano» del sensor y de cada edición: filtros que restan lo que predicen los vecinos.', 'Indicio de ruido en el módulo 2 (contexto)', 'Desenfoque y reducción de tamaño', C.c3],
    ['ELA', 'Se vuelve a guardar la imagen y se mide cuánto cambia cada zona: lo recién pegado cambia más.', 'Vista de apoyo para el revisor (Capa 6)', 'Dos recompresiones seguidas aplanan la diferencia', C.violet],
    ['Tabla de cuantización', 'Los 64 divisores que usó quien guardó el archivo; cada cámara y app tiene la suya.', 'Módulo 1: calidad y origen; la FFDN la multiplica por la DCT', 'Guardar con otra app reemplaza la tabla', C.c4],
  ];
  cartas.forEach(([t, que, uso, enga, col], i) => {
    const x = 34 + i * (w + g);
    s += R(x, y0, w, h, { fill: C.white, stroke: C.line, shadow: true }) + R(x, y0, w, 8, { fill: col, r: 4 });
    s += T(x + 24, y0 + 52, t, { size: 24, w: 700, fill: C.navy });
    // ilustración 240 alto
    const ix = x + 24, iy = y0 + 78, iw = w - 48, ih = 220;
    s += R(ix, iy, iw, ih, { fill: '#f8fafc', r: 10 });
    if (i === 0) {
      for (let a = 0; a <= iw; a += 32) s += L(ix + a, iy, ix + a, iy + 182, { stroke: '#94a3b8', sw: 1.2 });
      for (let b = 0; b <= 182; b += 26) s += L(ix, iy + b, ix + iw, iy + b, { stroke: '#94a3b8', sw: 1.2 });
      s += R(ix + 120, iy + 70, 120, 90, { fill: mix(C.red, 0.12), r: 0, stroke: C.red, sw: 2 });
      for (let a = 132; a < 240; a += 32) s += L(ix + a, iy + 70, ix + a, iy + 160, { stroke: C.red, sw: 1.5, dash: '4 3' });
      for (let b = 82; b < 160; b += 32) s += L(ix + 120, iy + b, ix + 240, iy + b, { stroke: C.red, sw: 1.5, dash: '4 3' });
      s += T(ix + iw / 2, iy + ih - 14, 'parche con rejilla corrida 12 px', { size: 14, fill: C.red, anchor: 'middle' });
    }
    if (i === 1) {
      let seed = 7; const rnd = () => (seed = (seed * 9301 + 49297) % 233280) / 233280;
      for (let k = 0; k < 520; k++) { const px = ix + rnd() * iw, py = iy + rnd() * (ih - 30); const dentro = px > ix + 110 && px < ix + 230 && py > iy + 60 && py < iy + 150; if (dentro && rnd() < 0.8) continue; s += Circ(px, py, 1.8 + rnd() * 1.6, { fill: '#475569', op: 0.25 + rnd() * 0.5 }); }
      s += R(ix + 110, iy + 60, 120, 90, { fill: 'none', stroke: C.red, sw: 2, r: 4 });
      s += T(ix + iw / 2, iy + ih - 14, 'zona pegada: menos «grano»', { size: 14, fill: C.red, anchor: 'middle' });
    }
    if (i === 2) {
      const barras = [['papel', 18], ['texto', 26], ['TOTAL', 120], ['fecha', 22]];
      barras.forEach(([n, v], k) => {
        const bx = ix + 30 + k * 76, alto = v * 1.0;
        s += R(bx, iy + 170 - alto, 46, alto, { fill: n === 'TOTAL' ? C.red : mix(C.violet, 0.45), r: 6 });
        s += T(bx + 23, iy + 192, n, { size: 14, fill: C.slate, anchor: 'middle' });
      });
      s += T(ix + iw / 2, iy + 26, 'cuánto cambia al volver a guardar', { size: 14, fill: C.slate, anchor: 'middle' });
    }
    if (i === 3) {
      const t1 = [[16, 11, 10, 16], [12, 12, 14, 19], [14, 13, 16, 24], [14, 17, 22, 29]];
      const t2 = [[3, 2, 2, 3], [2, 2, 3, 4], [3, 3, 4, 6], [3, 4, 6, 7]];
      [[t1, 'cámara (Q≈50)', 0], [t2, 'app (Q≈90)', 160]].forEach(([tb, n, dx]) => {
        tb.forEach((r, a) => r.forEach((v, b) => {
          s += R(ix + 12 + dx + b * 34, iy + 30 + a * 34, 32, 32, { fill: mix(C.c4, Math.min(1, v / 30) * 0.85 + 0.08), r: 3 });
          s += T(ix + 12 + dx + b * 34 + 16, iy + 30 + a * 34 + 21, String(v), { size: 13, mono: true, fill: v > 15 ? '#fff' : C.ink, anchor: 'middle' });
        }));
        s += T(ix + 12 + dx + 68, iy + 196, n, { size: 14, fill: C.slate, anchor: 'middle' });
      });
    }
    let y = iy + ih + 44;
    const bloque = (et, tx, c) => { s += T(x + 24, y, et, { size: 14, w: 700, fill: c, ls: 1.2 }); y += 26; s += T(x + 24, y, tx, { size: 17, fill: C.ink, wrap: w - 48, lh: 1.35 }); y += hT(tx, { size: 17, wrap: w - 48, lh: 1.35 }) + 18; };
    bloque('QUÉ MIDE', que, col); bloque('CÓMO LA USAMOS', uso, col); bloque('QUÉ LA ENGAÑA', enga, C.red);
  });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- comparación contextual
function contexto() {
  const W = 1600, H = 900;
  let s = Head('Tecnología 4 · comparación contextual', '¿Esta cifra se parece a las demás cifras del mismo documento?', C.violet);
  const panel = (x, titulo, esc, total, mult) => {
    let o = R(x, 150, 758, 470, { fill: C.white, stroke: C.line, shadow: true });
    o += T(x + 28, 194, titulo, { size: 21, w: 700, fill: C.navy });
    const ax = x + 70, bx = x + 720, Y = v => 560 - (v / 10) * 320;
    for (let v = 0; v <= 10; v += 2) { o += L(ax, Y(v), bx, Y(v), { stroke: C.line, sw: 1 }); o += T(ax - 12, Y(v) + 5, String(v), { size: 14, fill: C.mute, anchor: 'end' }); }
    o += T(x + 26, 230, 'ruido residual de cada cifra', { size: 15, fill: C.slate });
    const pares = [['SUBTOTAL', 2.1], ['IGV', 2.3], ['CASH', 2.2], ['CHANGE', 2.0], ['ITEM 1', 2.25]];
    const med = 2.2 * mult;
    o += R(ax, Y(med + 0.35 * mult), bx - ax, Y(med - 0.35 * mult) - Y(med + 0.35 * mult), { fill: mix(C.violet, 0.12), r: 0 });
    o += L(ax, Y(med), bx, Y(med), { stroke: C.violet, sw: 3 });
    o += T(ax + 8, Y(med) + 44, `mediana de los pares ${String((med).toFixed(1)).replace('.', ',')} (banda: escala MAD)`, { size: 15, w: 700, fill: C.violet });
    pares.forEach(([n, v], k) => {
      const px = ax + 50 + k * 82;
      o += Circ(px, Y(v * mult), 11, { fill: C.violet });
      o += T(px, 590, n, { size: 13, fill: C.slate, anchor: 'middle' });
    });
    const tx = ax + 50 + 5 * 82 + 60;
    o += L(tx, Y(med), tx, Y(total * mult), { stroke: C.red, sw: 2, dash: '5 4' });
    o += Circ(tx, Y(total * mult), 14, { fill: C.red });
    o += T(tx, 590, 'TOTAL', { size: 14, w: 700, fill: C.red, anchor: 'middle' });
    o += R(tx - 140, Y(total * mult) - 20, 120, 40, { fill: C.red, r: 20 });
    o += T(tx - 80, Y(total * mult) + 7, esc, { size: 19, w: 700, fill: '#fff', anchor: 'middle' });
    return o;
  };
  s += panel(34, 'Recibo tal como llegó', 'z ≈ 21', 6.8, 1);
  s += panel(808, 'El mismo recibo reenviado por WhatsApp', 'z ≈ 21', 6.8, 1.35);
  s += T(800, 650, 'Todo el ruido sube por igual: la mediana sube con él y la distancia relativa (z) casi no cambia.', { size: 18, fill: C.slate, anchor: 'middle', italic: true });
  // piezas
  const piezas = [['Mediana', 'El valor del medio de los pares: una cifra alterada no la arrastra.'], ['MAD', 'La mediana de las distancias a la mediana: la «desviación» robusta.'], ['z robusto', 'Cuántas MAD se aleja la cifra de sus pares: 1 es normal, 6 o más es anomalía.'], ['12 pares', 'Se compara con cifras parecidas en tamaño de letra y fondo.']];
  piezas.forEach(([t, d], i) => {
    const x = 34 + i * 387, y = 690;
    s += R(x, y, 371, 170, { fill: C.bg, r: 14 }) + R(x, y, 8, 170, { fill: C.violet, r: 4 });
    s += T(x + 28, y + 42, t, { size: 21, w: 700, fill: C.violet });
    s += T(x + 28, y + 76, d, { size: 17, fill: C.ink, wrap: 320, lh: 1.35 });
  });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- tuberías B, C, D
function tuberias() {
  const W = 1600, H = 560;
  let s = Head('Dónde entra el contexto', 'Tres maneras de combinar la red con la comparación contextual', C.violet);
  const t = [
    ['B', 'Sin contexto', 'Solo la red FFDN. Es la referencia contra la que se miden las otras dos.', 'referencia', C.slate],
    ['C', 'Antes de la red', 'El mapa de z entra como un cuarto canal junto al RGB (fusión temprana).', 'descartada: resta 0,04–0,09 de IoU', C.red],
    ['D', 'Después de la red', 'El contexto solo reordena o filtra las regiones que la red ya señaló (fusión tardía).', 'elegida: rescore α = 0,5', C.green],
  ];
  t.forEach(([l, n, d, est, col], i) => {
    const x = 34 + i * 516, y = 150, w = 500;
    s += R(x, y, w, 360, { fill: C.white, stroke: i === 2 ? C.green : C.line, sw: i === 2 ? 3 : 2, shadow: true });
    s += Circ(x + 56, y + 60, 34, { fill: col }) + T(x + 56, y + 72, l, { size: 32, w: 700, fill: '#fff', anchor: 'middle' });
    s += T(x + 108, y + 70, n, { size: 26, w: 700, fill: C.navy });
    // mini diagrama
    const dy = y + 140, bw = 110;
    const caja = (bx, txt, c) => R(bx, dy, bw, 54, { fill: mix(c, 0.12), stroke: c, sw: 2, r: 10 }) + T(bx + bw / 2, dy + 34, txt, { size: 16, w: 700, fill: c, anchor: 'middle' });
    if (i === 0) s += caja(x + 40, 'RGB+DCT', C.c2) + A([[x + 154, dy + 27], [x + 188, dy + 27]], { sw: 2.5, head: 9 }) + caja(x + 192, 'FFDN', C.c4) + A([[x + 306, dy + 27], [x + 340, dy + 27]], { sw: 2.5, head: 9 }) + caja(x + 344, 'veredicto', C.c6);
    if (i === 1) s += caja(x + 40, 'RGB + z', C.violet) + A([[x + 154, dy + 27], [x + 188, dy + 27]], { sw: 2.5, head: 9 }) + caja(x + 192, 'FFDN', C.c4) + A([[x + 306, dy + 27], [x + 340, dy + 27]], { sw: 2.5, head: 9 }) + caja(x + 344, 'veredicto', C.c6);
    if (i === 2) s += caja(x + 40, 'FFDN', C.c4) + A([[x + 154, dy + 27], [x + 188, dy + 27]], { sw: 2.5, head: 9 }) + caja(x + 192, 'contexto', C.violet) + A([[x + 306, dy + 27], [x + 340, dy + 27]], { sw: 2.5, head: 9 }) + caja(x + 344, 'veredicto', C.c6);
    s += T(x + 32, y + 250, d, { size: 17, fill: C.slate, wrap: w - 64, lh: 1.35 });
    s += R(x + 24, y + 300, w - 48, 40, { fill: mix(col, 0.1), r: 20 });
    s += T(x + w / 2, y + 326, est, { size: 17, w: 700, fill: col, anchor: 'middle' });
  });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- FFDN
function ffdn() {
  const W = 1600, H = 860;
  let s = Head('Tecnología 5 · la red neuronal FFDN', 'Qué entra, dónde se mezcla y qué sale', C.c4);
  // entradas
  const ent = (y, t, sub, col, dib) => R(34, y, 230, 170, { fill: C.white, stroke: mix(col, 0.5), shadow: true }) + dib + T(149, y + 140, t, { size: 19, w: 700, fill: C.navy, anchor: 'middle' }) + T(149, y + 162, sub, { size: 14, fill: C.slate, anchor: 'middle' });
  let dibR = ''; [['#ef4444', 0], ['#22c55e', 14], ['#3b82f6', 28]].forEach(([c, d]) => { dibR += R(92 + d, 172 + d, 76, 76, { fill: c, op: 0.35, stroke: c, sw: 2, r: 6 }); });
  s += ent(160, 'Imagen RGB', 'lo que ve una persona', C.c2, dibR);
  let dibD = ''; for (let a = 0; a < 5; a++) for (let b = 0; b < 8; b++) dibD += R(74 + b * 19, 482 + a * 19, 17, 17, { fill: gris(120 + 110 * Math.cos(a * b * 0.9)), r: 2 });
  s += ent(460, 'DCT × tabla', 'la «partitura» del JPEG', C.c3, dibD);
  // carril superior: ConvNeXtV2 4 escalas
  const cx0 = 330, cy = 170;
  s += R(cx0, cy - 30, 520, 210, { fill: mix(C.c2, 0.05), stroke: mix(C.c2, 0.35), r: 16, dash: '6 5' });
  s += T(cx0 + 20, cy - 4, 'ConvNeXtV2 · red convolucional preentrenada (ImageNet)', { size: 16, w: 700, fill: C.c2 });
  ['H/4', 'H/8', 'H/16', 'H/32'].forEach((e, k) => {
    const hh = 130 - k * 22, x = cx0 + 30 + k * 122;
    s += R(x, cy + 30 + (130 - hh) / 2, 100, hh, { fill: mix(C.c2, 0.25 + k * 0.18), r: 10 });
    s += T(x + 50, cy + 100, e, { size: 17, w: 700, fill: k > 1 ? '#fff' : C.navy, anchor: 'middle' });
  });
  s += T(cx0 + 260, cy + 200, 'equipo de lupas, de fina a gruesa: trazos → letras → página', { size: 15, fill: C.slate, anchor: 'middle', italic: true });
  s += A([[266, 245], [cx0 - 4, 245]], { stroke: C.c2, sw: 3 });
  // FPH
  s += R(cx0, 470, 250, 150, { fill: C.white, stroke: C.c3, sw: 2.5, shadow: true });
  s += T(cx0 + 125, 512, 'FPH', { size: 24, w: 700, fill: C.c3, anchor: 'middle' });
  s += T(cx0 + 125, 540, 'conv. 8×8 de paso 8', { size: 16, fill: C.ink, anchor: 'middle' });
  s += T(cx0 + 125, 568, 'lee bloque a bloque,', { size: 15, fill: C.slate, anchor: 'middle', italic: true });
  s += T(cx0 + 125, 588, 'alineada con el JPEG', { size: 15, fill: C.slate, anchor: 'middle', italic: true });
  s += A([[266, 545], [cx0 - 4, 545]], { stroke: C.c3, sw: 3 });
  // VEM
  const vx = 920, vy = 330;
  s += R(vx, vy, 200, 170, { fill: 'url(#gOrange)', r: 18, shadow: true });
  s += T(vx + 100, vy + 52, 'VEM', { size: 28, w: 700, fill: '#fff', anchor: 'middle' });
  s += T(vx + 100, vy + 84, 'mezcla RGB + DCT', { size: 16, fill: '#ffedd5', anchor: 'middle' });
  s += T(vx + 100, vy + 116, 'conv. que empieza', { size: 15, fill: '#ffedd5', anchor: 'middle' });
  s += T(vx + 100, vy + 136, 'en cero: un «grifo»', { size: 15, fill: '#ffedd5', anchor: 'middle' });
  s += A([[cx0 + 520, 245], [vx + 60, 245], [vx + 60, vy - 4]], { stroke: C.c2, sw: 3 });
  s += A([[cx0 + 252, 545], [vx + 60, 545], [vx + 60, vy + 174]], { stroke: C.c3, sw: 3 });
  // WFE
  const wx = 1170;
  s += R(wx, vy, 170, 170, { fill: C.white, stroke: C.violet, sw: 2.5, shadow: true });
  s += T(wx + 85, vy + 52, 'WFE', { size: 26, w: 700, fill: C.violet, anchor: 'middle' });
  s += T(wx + 85, vy + 84, 'fino / grueso', { size: 16, fill: C.ink, anchor: 'middle' });
  s += T(wx + 85, vy + 116, 'agudos y graves,', { size: 15, fill: C.slate, anchor: 'middle', italic: true });
  s += T(wx + 85, vy + 136, 'como un ecualizador', { size: 15, fill: C.slate, anchor: 'middle', italic: true });
  s += A([[vx + 204, vy + 85], [wx - 4, vy + 85]], { stroke: C.slate, sw: 3 });
  // FPN + máscara
  const fx = 1390;
  s += R(fx, vy, 176, 170, { fill: C.white, stroke: C.c6, sw: 2.5, shadow: true });
  s += T(fx + 88, vy + 46, 'FPN', { size: 24, w: 700, fill: C.c6, anchor: 'middle' });
  s += R(fx + 28, vy + 66, 120, 72, { fill: '#1e3a8a', r: 6 });
  s += `<ellipse cx="${fx + 108}" cy="${vy + 108}" rx="34" ry="18" fill="url(#gBlob)"/>`;
  s += T(fx + 88, vy + 160, 'máscara', { size: 15, fill: C.slate, anchor: 'middle' });
  s += A([[wx + 174, vy + 85], [fx - 4, vy + 85]], { stroke: C.slate, sw: 3 });
  // salida
  s += R(920, 560, 646, 80, { fill: mix(C.c6, 0.08), stroke: mix(C.c6, 0.45) });
  s += T(944, 594, 'Salida: para cada píxel, una probabilidad de «alterado» (0 a 1)', { size: 18, w: 700, fill: C.c6 });
  s += T(944, 622, 'Luego la temperatura 0,9 la calibra y el umbral de píxel 0,65 dibuja la máscara.', { size: 16, fill: C.ink });
  s += A([[fx + 88, vy + 174], [fx + 88, 556]], { stroke: C.c6, sw: 3 });
  // pie
  const pie = [['Entrenamiento', 'Afinada 2 000 iteraciones sobre recibos reales (RTM). Aprende de ejemplos con su máscara correcta.'], ['En esta laptop', 'Inferencia en la RTX 5060: 1–3 s por boleta. Imágenes grandes por ventanas de 512 px con solape de 64.'], ['Alternativa evaluada', 'ASC-Former (dos transformers + DCT, SRM, ELA): menor recobrado (0,355 frente a 0,41–0,45); candidata a ensamble.']];
  pie.forEach(([t, d], i) => {
    const x = 34 + i * 516, y = 680;
    s += R(x, y, 500, 150, { fill: C.bg, r: 14 }) + R(x, y, 8, 150, { fill: C.c4, r: 4 });
    s += T(x + 28, y + 40, t, { size: 20, w: 700, fill: C.navy });
    s += T(x + 28, y + 72, d, { size: 16.5, fill: C.slate, wrap: 450, lh: 1.35 });
  });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- veredicto y métricas
function metricas() {
  const W = 1600, H = 960;
  let s = Head('Tecnología 6 · del mapa al veredicto', 'Umbral, regiones, veredicto y cómo se mide si acierta', C.c6);
  const y = 150, h = 230, w = 280, g = 33;
  const etapas = [
    ['Mapa de probabilidad', 'un número 0–1 por píxel', 'mapa'],
    ['Umbral de píxel 0,65', 'qué píxeles se marcan', 'bin'],
    ['Regiones', 'manchas ≥ 16 px con caja', 'reg'],
    ['doc_score', 'el máximo de la red', 'score'],
    ['Decisión', 'frente al umbral 0,849', 'dec'],
  ];
  etapas.forEach(([t, d, k], i) => {
    const x = 34 + i * (w + g);
    s += R(x, y, w, h, { fill: C.white, stroke: C.line, shadow: true });
    const ix = x + 40, iy = y + 22, iw = w - 80, ih = 120;
    if (k === 'mapa') { s += R(ix, iy, iw, ih, { fill: '#1e3a8a', r: 8 }) + `<ellipse cx="${ix + 140}" cy="${iy + 70}" rx="70" ry="34" fill="url(#gBlob)"/>` + `<ellipse cx="${ix + 50}" cy="${iy + 30}" rx="24" ry="12" fill="url(#gBlob)" opacity="0.5"/>`; }
    if (k === 'bin') { s += R(ix, iy, iw, ih, { fill: '#0f172a', r: 8 }) + `<ellipse cx="${ix + 140}" cy="${iy + 70}" rx="44" ry="20" fill="#ffffff"/>`; }
    if (k === 'reg') { s += R(ix, iy, iw, ih, { fill: '#f7f5ef', r: 8 }); for (let j = 0; j < 4; j++) s += R(ix + 14, iy + 14 + j * 26, 100 + (j % 2) * 30, 10, { fill: '#94a3b8', r: 4 }); s += R(ix + 92, iy + 46, 100, 46, { fill: mix(C.red, 0.15), stroke: C.red, sw: 3, r: 2 }) + T(ix + 104, iy + 42, '1', { size: 16, w: 700, fill: C.red }); }
    if (k === 'score') { s += T(x + w / 2, iy + 82, '0,887', { size: 54, w: 700, fill: C.navy, anchor: 'middle' }); }
    if (k === 'dec') { s += R(ix + 10, iy + 30, iw - 20, 60, { fill: C.red, r: 30 }) + T(x + w / 2, iy + 70, 'REVISAR', { size: 26, w: 700, fill: '#fff', anchor: 'middle', ls: 1.5 }); }
    s += T(x + 24, y + 180, t, { size: 20, w: 700, fill: C.navy });
    s += T(x + 24, y + 208, d, { size: 16, fill: C.slate });
    if (i < 4) s += A([[x + w + 3, y + h / 2], [x + w + g - 3, y + h / 2]], { stroke: C.slate, sw: 3, head: 11 });
  });
  s += T(48, 420, 'Ejemplo: boleta 005 (precio alterado), doc_score 0,887. Con el umbral calibrado 0,895 habría salido SIN_EVIDENCIA; con el operativo 0,849 va a revisión. La decisión final es de una persona.', { size: 17, fill: C.slate, italic: true });
  // matriz de confusión
  const mx = 34, my = 470, cw = 300, ch = 200;
  s += T(mx, my - 4, 'Ejemplo de medición: una boleta de 1 000 píxeles; 50 alterados; el sistema marca 60', { size: 18, w: 700, fill: C.navy });
  const celdas = [
    ['TP · 40', 'alterados y marcados', 'lo que acertó', C.green, 0, 0],
    ['FP · 20', 'intactos pero marcados', 'falsa alarma', C.amber, 1, 0],
    ['FN · 10', 'alterados no marcados', 'omisión', C.red, 0, 1],
    ['TN · 930', 'intactos y no marcados', 'el fondo: sin mérito', C.slate, 1, 1],
  ];
  s += T(mx + 160 + cw / 2, my + 40, 'en verdad alterado', { size: 15, w: 700, fill: C.slate, anchor: 'middle' });
  s += T(mx + 160 + cw + 12 + cw / 2, my + 40, 'en verdad intacto', { size: 15, w: 700, fill: C.slate, anchor: 'middle' });
  s += T(mx + 150, my + 52 + ch / 2 + 6, 'marcado', { size: 15, w: 700, fill: C.slate, anchor: 'end' });
  s += T(mx + 150, my + 64 + ch + ch / 2 + 6, 'no marcado', { size: 15, w: 700, fill: C.slate, anchor: 'end' });
  celdas.forEach(([t, d, a, col, cxi, cyi]) => {
    const x = mx + 160 + cxi * (cw + 12), yy = my + 52 + cyi * (ch + 12);
    s += R(x, yy, cw, ch, { fill: mix(col, 0.1), stroke: mix(col, 0.6), sw: 2 });
    s += T(x + cw / 2, yy + 78, t, { size: 34, w: 700, fill: col, anchor: 'middle' });
    s += T(x + cw / 2, yy + 120, d, { size: 17, fill: C.ink, anchor: 'middle' });
    s += T(x + cw / 2, yy + 148, a, { size: 16, fill: C.slate, anchor: 'middle', italic: true });
  });
  // fórmulas
  const fx = 820, fy = 520;
  const f = [
    ['Precisión', '40 / 60', '0,67', 'de lo marcado, cuánto era real', C.c2],
    ['Recobrado', '40 / 50', '0,80', 'de lo alterado, cuánto encontró', C.c2],
    ['IoU', '40 / (40 + 20 + 10)', '0,57', 'castiga exceso y omisión', C.c6],
    ['F1', '2·P·R / (P + R)', '0,73', 'equilibrio entre ambas', C.c6],
    ['Exactitud', '(40 + 930) / 1 000', '0,97', 'engaña: el fondo la infla', C.red],
  ];
  f.forEach(([n, fo, v, d, col], i) => {
    const yy = fy + i * 80;
    s += R(fx, yy - 40, 746, 68, { fill: i % 2 ? C.white : C.bg, r: 12, stroke: i === 4 ? mix(C.red, 0.5) : 'none' });
    s += T(fx + 24, yy - 10, n, { size: 21, w: 700, fill: col });
    s += T(fx + 24, yy + 16, d, { size: 14.5, fill: C.slate });
    s += T(fx + 300, yy + 2, fo, { size: 18, mono: true, fill: C.ink });
    s += T(fx + 722, yy + 2, '= ' + v, { size: 24, w: 700, fill: col, anchor: 'end' });
  });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- pila tecnológica
function pila() {
  const W = 1600, H = 1100;
  let s = Head('Mapa de tecnologías', 'Todo el sistema, de la pantalla a la tarjeta gráfica', C.navy);
  const filas = [
    ['Interfaz', 'la cara', C.c6, ['HTML5 + CSS', 'JavaScript sin frameworks', 'Navegador web', 'Portal público de clientes']],
    ['API y seguridad', 'la recepción', C.c2, ['FastAPI 0.167', 'Uvicorn', 'Pydantic', 'Tokens JWT (PyJWT)', 'Contraseñas PBKDF2']],
    ['Análisis · Capa 4', 'el perito', C.c4, ['PyTorch 2.7.1', 'CUDA 12.8', 'FFDN oficial (TDOC)', 'ConvNeXtV2 (timm)', 'jpeglib (DCT real)', 'OpenCV · NumPy · Pillow']],
    ['Apoyo al revisor', 'el asistente', C.violet, ['RapidOCR (ONNX Runtime)', 'Claude Opus 5.5 (API Anthropic)', 'Cuentas e IGV 18 %', 'Emisor simulado']],
    ['Datos', 'el archivo', C.c5, ['SQLAlchemy 2.1', 'SQLite', 'PostgreSQL 16 (psycopg)', 'Archivos por expediente']],
    ['Informes', 'el redactor', C.c3, ['Jinja2 → HTML', 'ReportLab → PDF', 'Zonas con lupa y auditoría']],
    ['Despliegue y calidad', 'la logística', C.tr, ['Python 3.11', 'Docker + compose', 'Windows nativo', 'pytest (27 pruebas)', 'ruff']],
    ['Equipo', 'el taller', '#0b1220', ['RTX 5060 Laptop · 8 GB', 'Intel i9-14900HX', '32 GB de RAM']],
  ];
  const y0 = 140, fh = 104, g = 10;
  filas.forEach(([n, ana, col, chips], i) => {
    const y = y0 + i * (fh + g);
    s += R(34, y, 1532, fh, { fill: mix(col, 0.06), stroke: mix(col, 0.3), r: 14 });
    s += R(34, y, 300, fh, { fill: col, r: 14 });
    s += T(58, y + 46, n, { size: 22, w: 700, fill: '#fff' });
    s += T(58, y + 76, '«' + ana + '»', { size: 17, fill: '#ffffff', op: 0.8, italic: true });
    let x = 360;
    chips.forEach(c => {
      const p = Pill(x, y + fh / 2 - 19, c, { size: 18, fill: '#ffffff', stroke: mix(col, 0.5), color: C.ink, h: 38, weight: 600 });
      s += p.svg; x += p.w + 14;
    });
  });
  s += T(48, 1080, 'Versiones instaladas en la laptop del proyecto el 10-dic-2026. La Capa 4 solo necesita su fila; el resto es la aplicación que la rodea.', { size: 17, fill: C.slate, italic: true });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- evidencia real
function evidencia() {
  const W = 1600, H = 1000;
  let s = Head('Resultado real del sistema', 'Boleta de demostración 010 «empalme»: el total fue alterado', C.red);
  const imgs = [['original.jpg', '1 · Foto analizada'], ['mapa_calor.jpg', '2 · Mapa de probabilidad'], ['superposicion.jpg', '3 · Regiones para el revisor']];
  const ih = 680, iw = Math.round(660 * ih / 1102), g = 30, x0 = 50;
  imgs.forEach(([f, t], i) => {
    const x = x0 + i * (iw + g), y = 160;
    s += R(x - 6, y - 6, iw + 12, ih + 12, { fill: '#fff', stroke: C.line, r: 10, shadow: true });
    s += `<image x="${x}" y="${y}" width="${iw}" height="${ih}" xlink:href="${dataUri(EV + f)}" preserveAspectRatio="xMidYMid slice"/>`;
    s += T(x + iw / 2, y + ih + 46, t, { size: 21, w: 700, fill: C.navy, anchor: 'middle' });
  });
  // panel lateral
  const px = x0 + 3 * (iw + g) + 4, pw = W - px - 34;
  s += R(px, 154, pw, 692, { fill: C.bg, r: 16 });
  const datos = [['doc_score', '0,964'], ['Decisión', 'REVISAR'], ['Región 1', 'TOTAL 261.33'], ['Región 2', 'débil (ítem)'], ['Cuentas', 'no cuadran'], ['Tiempo', '≈ 1 s en GPU']];
  s += T(px + 24, 196, 'EL REVISOR VE', { size: 15, w: 700, fill: C.red, ls: 1.2 });
  datos.forEach(([k, v], i) => {
    const y = 240 + i * 72;
    s += T(px + 24, y, k, { size: 15, fill: C.slate });
    s += T(px + 24, y + 28, v, { size: 20, w: 700, fill: i === 1 ? C.red : C.navy });
  });
  s += R(px + 24, 690, pw - 48, 18, { fill: 'url(#gHeat)', r: 9 });
  s += T(px + 24, 732, 'baja', { size: 14, fill: C.slate }) + T(px + pw - 24, 732, 'alta', { size: 14, fill: C.slate, anchor: 'end' });
  s += T(px + 24, 770, 'probabilidad de', { size: 14, fill: C.slate }) + T(px + 24, 790, 'alteración por píxel', { size: 14, fill: C.slate });
  s += T(48, 930, 'Boleta sintética del conjunto de demostración del equipo. La región principal cae sobre el TOTAL, que no cuadra con los productos ni con', { size: 17, fill: C.slate, italic: true });
  s += T(48, 958, 'op. gravada + IGV. El sistema lo señala; la persona revisa y decide.', { size: 17, fill: C.slate, italic: true });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- qué tecnología resuelve qué
function mapa() {
  const W = 1600, H = 690;
  let s = Head('Mapa final', 'Qué tecnología resuelve cada parte del problema', C.navy);
  const cols = [
    ['Saber cómo se capturó', 'Módulo 1', 'OpenCV, jpeglib, tabla de cuantización', 'Capturas sin JPEG (PNG, pantalla) no traen tabla ni rejilla', C.teal],
    ['Encontrar la zona alterada', 'Módulo 3', 'FFDN (ConvNeXtV2 + DCT), PyTorch, GPU', 'Omite manipulaciones manuales bien hechas; sufre con desenfoque', C.c4],
    ['Resistir el cambio de captura', 'Módulo 2', 'Mediana, MAD y z robusto, después de la red', 'Solo reordena regiones; regiones por palabra (OCR) pendientes', C.violet],
    ['Decidir y auditar', 'Módulo 4', 'Temperatura, umbral 0,849, JSON con SHA-256', 'Umbral por calibrar con boletas auténticas propias', C.c6],
    ['Ayudar al revisor', 'Capa 6', 'RapidOCR, cuentas, Claude, informes', 'Apoyo: nunca cambia el veredicto del modelo', C.c2],
  ];
  const w = 296, g = 13, y0 = 150, h = 470;
  cols.forEach(([p, m, t, f, col], i) => {
    const x = 34 + i * (w + g);
    s += R(x, y0, w, h, { fill: C.white, stroke: mix(col, 0.4), shadow: true });
    s += `<path d="M${x} ${y0 + 14} a14 14 0 0 1 14 -14 h${w - 28} a14 14 0 0 1 14 14 v110 h-${w} z" fill="${col}"/>`;
    s += T(x + 24, y0 + 44, m.toUpperCase(), { size: 15, w: 700, fill: '#fff', op: 0.85, ls: 1.5 });
    s += T(x + 24, y0 + 78, p, { size: 21, w: 700, fill: '#fff', wrap: w - 40, lh: 1.2 });
    s += T(x + 24, y0 + 166, 'TECNOLOGÍA', { size: 14, w: 700, fill: col, ls: 1.2 });
    s += T(x + 24, y0 + 194, t, { size: 18, fill: C.ink, wrap: w - 48, lh: 1.35 });
    s += R(x + 16, y0 + 270, w - 32, 180, { fill: mix(C.red, 0.05), r: 12 });
    s += T(x + 32, y0 + 306, 'QUÉ QUEDA ABIERTO', { size: 14, w: 700, fill: C.red, ls: 1.2 });
    s += T(x + 32, y0 + 336, f, { size: 17, fill: C.ink, wrap: w - 64, lh: 1.35 });
  });
  s += T(48, 664, 'OpenCV y jpeglib leen y miden, PyTorch aprende, la estadística robusta juzga en relativo, y una persona decide.', { size: 19, fill: C.slate, italic: true });
  return Svg(W, H, s);
}

module.exports = { portada, numeros, jpeg, huellas, contexto, tuberias, ffdn, metricas, pila, evidencia, mapa, render };

// Infografías del informe de arquitectura e interfaces.
const { C, mix, T, hT, R, Circ, L, A, Pill, Head, Svg, render } = require('./base');

// ---------------------------------------------------------------- portada
function portada() {
  const W = 1600, H = 620;
  let s = R(0, 0, W, H, { fill: 'url(#gNavy)', r: 0 });
  // rejilla técnica
  for (let x = 0; x <= W; x += 40) s += L(x, 0, x, H, { stroke: '#ffffff', sw: 1, op: 0.05 });
  for (let y = 0; y <= H; y += 40) s += L(0, y, W, y, { stroke: '#ffffff', sw: 1, op: 0.05 });
  // pila de seis capas en isométrico
  const cols = [C.c1, C.c2, C.c3, C.c4, C.c5, C.c6];
  const nom = ['Captura', 'Ingesta', 'Preproceso', 'Análisis', 'Persistencia', 'Presentación'];
  const cx = 1190, base = 530;
  for (let i = 0; i < 6; i++) {
    const y = base - i * 62, wv = 220, hv = 64;
    const top = `${cx},${y - hv} ${cx + wv},${y - hv / 2 - 10} ${cx},${y - 20} ${cx - wv},${y - hv / 2 - 10}`;
    const izq = `${cx - wv},${y - hv / 2 - 10} ${cx},${y - 20} ${cx},${y} ${cx - wv},${y - hv / 2 + 10}`;
    const der = `${cx},${y - 20} ${cx + wv},${y - hv / 2 - 10} ${cx + wv},${y - hv / 2 + 10} ${cx},${y}`;
    const c = cols[i], dest = i === 3;
    s += `<polygon points="${izq}" fill="${mix(c, 0.95, '#000000')}"/>`;
    s += `<polygon points="${der}" fill="${mix(c, 0.75, '#000000')}"/>`;
    s += `<polygon points="${top}" fill="${c}" fill-opacity="${dest ? 1 : 0.92}" stroke="#ffffff" stroke-opacity="${dest ? 0.9 : 0.25}" stroke-width="${dest ? 3 : 1.5}"/>`;
    s += T(cx + wv + 40, y - hv / 2 + 2, `${i + 1} · ${nom[i]}`, { size: 21, w: dest ? 700 : 400, fill: '#ffffff', op: dest ? 1 : 0.8 });
    s += L(cx + wv + 6, y - hv / 2 - 5, cx + wv + 32, y - hv / 2 - 5, { stroke: '#ffffff', sw: 1.5, op: 0.4 });
  }
  s += T(80, 150, 'FORENSEDOC 2.4', { size: 22, w: 700, fill: '#7dd3fc', ls: 4 });
  s += T(80, 225, 'Arquitectura de la aplicación', { size: 60, w: 700, fill: '#ffffff' });
  s += T(80, 295, 'e interfaces', { size: 60, w: 700, fill: '#ffffff' });
  s += T(80, 360, 'Seis capas · Capa 4 en siete pasos · contratos JSON', { size: 26, fill: '#cbd5e1' });
  s += R(80, 410, 420, 4, { fill: C.c4, r: 2 });
  s += T(80, 470, 'Localización de alteraciones en comprobantes', { size: 22, fill: '#e2e8f0' });
  s += T(80, 504, 'con revisión humana obligatoria', { size: 22, fill: '#e2e8f0' });
  return Svg(W, H, s, C.navy);
}

// ---------------------------------------------------------------- seis capas
function capas() {
  const W = 1600, H = 1010;
  let s = Head('Arquitectura · vista general', 'Seis capas del plan, seis lugares en el código', C.c4);
  const datos = [
    ['Captura', C.c1, ['Foto o escaneo del comprobante', 'Teléfono, escáner o WhatsApp', 'Ocurre fuera del sistema'], '(externa)'],
    ['Ingesta', C.c2, ['Subida web, portal o registro en tienda', 'SHA-256 del archivo original', 'Cola en memoria con un consumidor', 'Reencola lo pendiente al reiniciar'], 'capa2_ingesta/'],
    ['Preproceso', C.c3, ['PNG, WebP, TIFF y BMP pasan a JPEG 95', 'Reduce solo si supera 4 000 px', 'Declara lo hecho en «preproceso»'], 'capa3_preproceso/'],
    ['Análisis', C.c4, ['7 pasos y 4 módulos en orden fijo', 'Red FFDN en la GPU', 'doc_score, regiones y decisión', 'final_decision siempre HUMANA'], 'capa4/'],
    ['Persistencia', C.c5, ['JSON completo con model_version', 'Máscara PNG y figuras de evidencia', 'SQLite o PostgreSQL'], 'capa5_persistencia/'],
    ['Presentación', C.c6, ['Interpretación y certeza', 'Validación humana por otra persona', 'Informes HTML/PDF y reclamos', 'OCR y Claude como apoyo'], 'capa6_presentacion/ + frontend/'],
  ];
  const x0 = 34, w = 232, g = 28, y0 = 150, h = 600;
  datos.forEach(([nombre, col, items, carpeta], i) => {
    const x = x0 + i * (w + g);
    s += R(x, y0, w, h, { fill: C.white, stroke: i === 0 ? C.soft : mix(col, 0.35), sw: 2, dash: i === 0 ? '8 6' : null, shadow: i !== 0 });
    s += `<path d="M${x} ${y0 + 14} a14 14 0 0 1 14 -14 h${w - 28} a14 14 0 0 1 14 14 v86 h-${w} z" fill="${i === 0 ? mix(col, 0.7) : col}"/>`;
    s += T(x + 20, y0 + 36, `CAPA ${i + 1}`, { size: 17, w: 700, fill: '#ffffff', op: 0.85, ls: 2 });
    s += T(x + 20, y0 + 76, nombre, { size: 29, w: 700, fill: '#ffffff' });
    let y = y0 + 140;
    for (const it of items) {
      s += Circ(x + 26, y - 7, 5, { fill: col });
      s += T(x + 42, y, it, { size: 19, fill: C.ink, wrap: w - 58, lh: 1.28 });
      y += hT(it, { size: 19, wrap: w - 58, lh: 1.28 }) + 16;
    }
    const lineas = carpeta.length > 20 ? carpeta.split(' + ') : [carpeta];
    const fh = 18 + lineas.length * 24;
    s += R(x + 14, y0 + h - fh - 16, w - 28, fh, { fill: mix(col, 0.1), r: 10 });
    lineas.forEach((l, k) => { s += T(x + w / 2, y0 + h - fh - 16 + 30 + k * 24, (k ? '+ ' : '') + l, { size: 16, mono: true, fill: mix(col, 1, '#000000') === col ? col : col, anchor: 'middle', w: 700 }); });
    if (i < 5) s += A([[x + w + 3, y0 + 50], [x + w + g - 3, y0 + 50]], { stroke: C.slate, sw: 3, head: 11 });
  });
  // transversal
  const ty = 800;
  for (let i = 1; i < 6; i++) { if (i === 2 || i === 3) continue; const x = x0 + i * (w + g) + w / 2; s += L(x, y0 + h + 2, x, ty - 2, { stroke: C.tr, sw: 2, dash: '4 6', op: 0.6 }); }
  s += R(x0, ty, 1532, 110, { fill: mix(C.tr, 0.08), stroke: mix(C.tr, 0.35), sw: 2 });
  s += R(x0, ty, 250, 110, { fill: C.tr, r: 14 });
  s += T(x0 + 125, ty + 50, 'TRANSVERSAL', { size: 22, w: 700, fill: '#ffffff', anchor: 'middle', ls: 1.5 });
  s += T(x0 + 125, ty + 80, 'transversal/', { size: 17, mono: true, fill: '#cbd5e1', anchor: 'middle' });
  s += T(x0 + 280, ty + 46, 'Usuarios y perfiles · 13 permisos · contraseñas PBKDF2 · tokens con vencimiento · bloqueo tras 5 intentos', { size: 21, fill: C.ink, w: 600 });
  s += T(x0 + 280, ty + 80, 'Bitácora de auditoría de cada acceso, análisis, validación, descarga y lectura con IA · usada por las Capas 2, 5 y 6', { size: 19, fill: C.slate });
  s += T(48, 960, 'La Capa 4 es un paquete independiente: no importa nada del backend y se prueba sola. El único componente que recorre las capas', { size: 19, fill: C.slate, italic: true });
  s += T(48, 988, 'en orden es el consumidor de la cola (Capa 2): Capa 3 → Capa 4 → Capa 6 (interpretación) → Capa 5.', { size: 19, fill: C.slate, italic: true });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- Capa 4: siete pasos
function capa4() {
  const W = 1600, H = 1090;
  let s = Head('Capa 4 · núcleo de análisis', 'Siete pasos en orden fijo, cuatro módulos y una sola rama de error', C.c4);
  // entrada y salida
  s += R(34, 140, 560, 124, { fill: mix(C.c2, 0.08), stroke: mix(C.c2, 0.4) });
  s += T(56, 176, 'ENTRADA · Capa 3 → Capa 4', { size: 17, w: 700, fill: C.c2, ls: 1.5 });
  s += T(56, 210, 'POST /analizar  o  Capa4.analizar(jpeg, …)', { size: 18, mono: true, fill: C.ink });
  s += T(56, 240, '{ doc_id, image_jpeg_b64, sha256_original, opciones }', { size: 16, mono: true, fill: C.slate });
  s += R(1006, 140, 560, 124, { fill: mix(C.c6, 0.08), stroke: mix(C.c6, 0.4) });
  s += T(1028, 176, 'SALIDA · Capa 4 → Capas 5 y 6', { size: 17, w: 700, fill: C.c6, ls: 1.5 });
  s += T(1028, 210, 'JSON de veredicto (mismo esquema siempre)', { size: 18, mono: false, w: 600, fill: C.ink });
  s += T(1028, 240, '{ doc_score, decision, regions, capture, … }', { size: 16, mono: true, fill: C.slate });

  const pasos = [
    [1, 'Entrada', 'paso1_entrada.py', ['SHA-256 recalculado', '≤ 25 MB', '321 a 4 000 px', 'Antes de cargar la red'], '< 10 ms', null, C.c2],
    [2, 'Decodificar', 'paso2_decodificacion.py', ['RGB + DCT real', '|coef| ≤ 20', 'Tabla de cuantización', 'jpeglib en Windows'], '≈ 50 ms', null, C.c2],
    [3, 'Captura', 'modulo1_captura.py', ['Nitidez (Laplaciano)', '< 150 → degradada', 'Ruido y calidad JPEG', 'solo se informan'], '30–80 ms', 'MÓDULO 1', C.teal],
    [4, 'Detector FFDN', 'modulo3_detector.py', ['Ventanas 512 / 64', 'Temperatura 0,9', 'Sin memoria → 384', 'GPU RTX 5060'], '1–3 s', 'MÓDULO 3', C.c4],
    [5, 'Regiones', 'paso5_regiones.py', ['Píxel ≥ 0,65', 'Componentes ≥ 16 px', 'Máx. 20 regiones'], '< 50 ms', null, C.c2],
    [6, 'Contexto', 'modulo2_contexto.py', ['rescore α = 0,5', '12 vecinas', 'Ordena regiones', 'No toca la máscara'], '0,5–2 s', 'MÓDULO 2', C.violet],
    [7, 'Veredicto', 'modulo4_veredicto.py', ['doc_score = máx. red', 'Umbral 0,849 (op.)', 'REVISAR o', 'SIN_EVIDENCIA'], '< 10 ms', 'MÓDULO 4', C.c6],
  ];
  const x0 = 34, w = 200, g = 22, y0 = 330, h = 330;
  s += A([[160, 264], [160, y0 - 6]], { stroke: C.c2, sw: 3 });
  pasos.forEach(([n, tit, arch, pars, t, mod, col], i) => {
    const x = x0 + i * (w + g);
    s += R(x, y0, w, h, { fill: C.white, stroke: mod ? col : C.line, sw: mod ? 2.5 : 2, shadow: true });
    s += `<path d="M${x} ${y0 + 14} a14 14 0 0 1 14 -14 h${w - 28} a14 14 0 0 1 14 14 v-4 z" fill="${col}"/>`;
    s += R(x, y0, w, 10, { fill: col, r: 5 });
    s += Circ(x + 38, y0 + 50, 23, { fill: col });
    s += T(x + 38, y0 + 59, String(n), { size: 24, w: 700, fill: '#fff', anchor: 'middle' });
    if (mod) s += T(x + 72, y0 + 56, mod, { size: 15, w: 700, fill: col, ls: 1 });
    s += T(x + 18, y0 + 108, tit, { size: 23, w: 700, fill: C.navy });
    s += T(x + 18, y0 + 134, arch, { size: 12.5, mono: true, fill: C.mute });
    pars.forEach((p, k) => { s += T(x + 18, y0 + 172 + k * 27, p, { size: 17, fill: C.ink }); });
    s += R(x + 14, y0 + h - 48, w - 28, 34, { fill: mix(col, 0.1), r: 17 });
    s += T(x + w / 2, y0 + h - 25, t, { size: 16, w: 700, fill: col, anchor: 'middle' });
    if (i < 6) s += A([[x + w + 2, y0 + h / 2], [x + w + g - 2, y0 + h / 2]], { stroke: C.slate, sw: 3, head: 10 });
  });
  const xl = x0 + 6 * (w + g) + w / 2;
  s += A([[xl, y0 - 6], [xl, 264]], { stroke: C.c6, sw: 3 });
  // rama de error
  const ey = 730;
  [0, 1, 3].forEach(i => { const x = x0 + i * (w + g) + w / 2; s += A([[x, y0 + h + 4], [x, ey - 4]], { stroke: C.red, sw: 2.5, dash: '7 6', head: 10 }); });
  s += R(34, ey, 1532, 118, { fill: mix(C.red, 0.06), stroke: mix(C.red, 0.45), sw: 2 });
  s += T(60, ey + 42, 'Rama de error · el mismo esquema JSON con decision: "ERROR" y final_decision: "HUMANA"', { size: 21, w: 700, fill: C.red });
  let p = Pill(60, ey + 62, 'ERROR_ENTRADA · formato, tamaño, SHA, < 321 px → HTTP 422', { size: 17, fill: '#ffffff', stroke: mix(C.red, 0.5), color: C.ink });
  s += p.svg;
  s += Pill(60 + p.w + 18, ey + 62, 'ERROR_MODELO · sin pesos o segundo fallo de memoria → HTTP 500', { size: 17, fill: '#ffffff', stroke: mix(C.red, 0.5), color: C.ink }).svg;
  // notas
  const notas = [
    ['Orden obligatorio', 'El contexto (6) necesita la máscara del detector (4–5) y el veredicto (7) necesita las puntuaciones del 6. Solo la captura (3) podría ir en paralelo.', C.c4],
    ['doc_score sin mezclar', 'Es el máximo de la red entre las regiones. Mezclarlo con el contexto reordena mal los documentos (recobrado 0,355 → 0,228).', C.c6],
    ['Trazabilidad', 'Una línea de registro por petición: doc_id, sha256, model_version, decision, doc_score y tiempo_ms. También en los errores.', C.c5],
  ];
  notas.forEach(([t, d, col], i) => {
    const x = 34 + i * (496 + 22), y = 880;
    s += R(x, y, 496, 180, { fill: C.bg, r: 14 });
    s += R(x, y, 8, 180, { fill: col, r: 4 });
    s += T(x + 30, y + 44, t, { size: 21, w: 700, fill: C.navy });
    s += T(x + 30, y + 80, d, { size: 18, fill: C.slate, wrap: 440, lh: 1.35 });
  });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- contratos
function contratos() {
  const W = 1600, H = 1000;
  let s = Head('Interfaces · contrato JSON', 'Una entrada, una salida y el mismo esquema en éxito y en error', C.c2);
  const card = (x, y, w, h, titulo, col, lineas) => {
    let o = R(x, y, w, h, { fill: '#0f1b2d', r: 16, shadow: true });
    o += `<path d="M${x} ${y + 16} a16 16 0 0 1 16 -16 h${w - 32} a16 16 0 0 1 16 16 v40 h-${w} z" fill="${col}"/>`;
    o += Circ(x + 24, y + 28, 6, { fill: '#ffffff', op: 0.5 }) + Circ(x + 44, y + 28, 6, { fill: '#ffffff', op: 0.5 }) + Circ(x + 64, y + 28, 6, { fill: '#ffffff', op: 0.5 });
    o += T(x + 88, y + 35, titulo, { size: 19, w: 700, fill: '#ffffff' });
    lineas.forEach((l, i) => {
      const [txt, c] = Array.isArray(l) ? l : [l, '#cbd5e1'];
      o += T(x + 24, y + 92 + i * 27, txt, { size: 17, mono: true, fill: c });
    });
    return o;
  };
  const K = '#7dd3fc', V = '#fde68a', N = '#86efac', Hh = '#fca5a5';
  s += card(34, 150, 540, 560, 'Petición · Capa 3 → Capa 4', C.c2, [
    '{', ['  "doc_id": "FD-2026-00026",', K], ['  "image_jpeg_b64": "/9j/4AAQ…",', K], ['  "sha256_original": "49abcd09…",', K],
    ['  "preproceso": {', K], ['    "convertido_a_jpeg95": false,', V], ['    "reescalado": null },', V],
    ['  "opciones": {', K], ['    "modo_contexto": "rescore",', V], ['    "alpha": 0.5,', V], ['    "umbral_documental": 0.849 },', N],
    ['  "devolver_mascara": true', K], '}', '', ['  obligatorios: doc_id, image_jpeg_b64', '#94a3b8'], ['  JPEG (FF D8) · ≤ 25 MB · 321–4 000 px', '#94a3b8'],
  ]);
  s += card(1026, 150, 540, 560, 'Veredicto · Capa 4 → Capas 5 y 6', C.c6, [
    '{', ['  "doc_id": "FD-2026-00026",', K], ['  "model_version": "ffdn_oficial-B-…",', K],
    ['  "calibration": {', K], ['    "doc_threshold_fpr5": 0.895,', V], ['    "doc_threshold_aplicado": 0.849,', N], ['    "umbral_origen": "operativo" },', N],
    ['  "capture": { "captura_degradada": false },', K], ['  "doc_score": 0.887,', V], ['  "decision": "REVISAR",', Hh],
    ['  "regions": [{ "bbox": [412,1180,96,28],', K], ['     "score": 0.69, "ffdn": 0.89, "ctx": 0.48 }],', V],
    ['  "final_decision": "HUMANA",', N], ['  "tiempo_ms": 1015', K], '}',
  ]);
  // centro
  const cx = 620, cy = 250, cw = 360, ch = 360;
  s += R(cx, cy, cw, ch, { fill: 'url(#gOrange)', r: 22, shadow: true });
  s += T(cx + cw / 2, cy + 62, 'CAPA 4', { size: 40, w: 700, fill: '#fff', anchor: 'middle', ls: 3 });
  s += T(cx + cw / 2, cy + 96, 'servicio sin estado', { size: 20, fill: '#ffedd5', anchor: 'middle' });
  ['POST /analizar', 'GET /salud', 'GET /version'].forEach((e, i) => {
    s += R(cx + 40, cy + 128 + i * 56, cw - 80, 42, { fill: '#ffffff', op: 0.16, r: 21, stroke: '#ffffff', sw: 1.2 });
    s += T(cx + cw / 2, cy + 156 + i * 56, e, { size: 19, mono: true, w: 700, fill: '#fff', anchor: 'middle' });
  });
  s += T(cx + cw / 2, cy + 320, 'En ForenseDOC: llamada en el mismo', { size: 16, fill: '#ffedd5', anchor: 'middle' });
  s += T(cx + cw / 2, cy + 342, 'proceso · Capa4.analizar(…)', { size: 16, fill: '#ffedd5', anchor: 'middle' });
  s += A([[578, 430], [cx - 6, 430]], { stroke: C.c2, sw: 4 });
  s += A([[cx + cw + 4, 430], [1020, 430]], { stroke: C.c6, sw: 4 });
  s += T(cx + cw / 2, cy + ch + 36, ['ERROR_ENTRADA → HTTP 422', 'ERROR_MODELO → HTTP 500'], { size: 16, mono: true, fill: C.red, anchor: 'middle', w: 700 });
  // consumidores
  const cons = [
    [600, 'CAPA 5 · PERSISTENCIA', C.c5, 'Guarda el JSON completo, la máscara PNG y model_version. Sin model_version el veredicto no es auditable.'],
    [1106, 'CAPA 6 · PRESENTACIÓN', C.c6, 'Lee decision, doc_score, regions y capture. ERROR = «no analizable»; SIN_EVIDENCIA nunca es «auténtico».'],
  ];
  cons.forEach(([x, t, col, d]) => {
    s += R(x, 770, 460, 190, { fill: mix(col, 0.07), stroke: mix(col, 0.45), sw: 2 });
    s += T(x + 24, 810, t, { size: 18, w: 700, fill: col, ls: 1.2 });
    s += T(x + 24, 848, d, { size: 19, fill: C.ink, wrap: 412, lh: 1.35 });
  });
  s += A([[1296, 712], [1296, 742], [830, 742], [830, 766]], { stroke: C.c5, sw: 3 });
  s += A([[1336, 712], [1336, 766]], { stroke: C.c6, sw: 3 });
  s += R(34, 770, 540, 190, { fill: C.bg });
  s += T(58, 810, 'REGLAS DE LAS OPCIONES', { size: 18, w: 700, fill: C.c2, ls: 1.2 });
  ['modo_contexto: rescore, filter o none', 'alpha acotado a [0,3; 0,7]', 'umbral_documental acotado a [0,50; 0,99]', 'Cualquier otro campo se ignora'].forEach((t, i) => {
    s += Circ(64, 842 + i * 30, 5, { fill: C.c2 }) + T(80, 849 + i * 30, t, { size: 19, fill: C.ink });
  });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- despliegue
function despliegue() {
  const W = 1600, H = 1040;
  let s = Head('Despliegue', 'Cómo corre hoy en la laptop y su alternativa con Docker', C.c2);
  const actor = (y, t, d, col) => {
    let o = R(34, y, 300, 128, { fill: C.white, stroke: mix(col, 0.5), shadow: true });
    o += Circ(80, y + 46, 22, { fill: mix(col, 0.15), stroke: col }) + Circ(80, y + 40, 8, { fill: col }) + `<path d="M66 ${y + 62} q14 -16 28 0" fill="${col}"/>`;
    o += T(116, y + 46, t, { size: 20, w: 700, fill: C.navy });
    o += T(56, y + 88, d, { size: 16, fill: C.slate, wrap: 260, lh: 1.3 });
    return o;
  };
  s += actor(160, 'Revisor · analista', 'Navegador · inicio de sesión con token y permisos', C.c6);
  s += actor(318, 'Atención al cliente', 'Registra reclamos llegados por tienda, correo o WhatsApp', C.c2);
  s += actor(476, 'Cliente', 'Portal público /#/portal: presenta y consulta su reclamo', C.c3);
  // proceso
  s += R(390, 150, 790, 650, { fill: mix(C.navy, 0.04), stroke: C.navy, sw: 2.5, r: 20 });
  s += R(390, 150, 790, 56, { fill: C.navy, r: 20 }) + R(390, 180, 790, 26, { fill: C.navy, r: 0 });
  s += T(414, 187, 'Proceso uvicorn · FastAPI · http://127.0.0.1:8090', { size: 21, w: 700, fill: '#fff' });
  const caja = (x, y, w, h, t, d, col) => R(x, y, w, h, { fill: C.white, stroke: mix(col, 0.5), r: 12 }) + R(x, y, 7, h, { fill: col, r: 3 }) +
    T(x + 24, y + 36, t, { size: 19, w: 700, fill: C.navy }) + T(x + 24, y + 64, d, { size: 15.5, fill: C.slate, wrap: w - 40, lh: 1.3 });
  s += caja(416, 232, 360, 108, 'Interfaz web', 'frontend/ · HTML, CSS y JavaScript sin dependencias', C.c6);
  s += caja(796, 232, 360, 108, 'API REST', 'routers/ · /api/… · permisos y auditoría', C.c6);
  s += caja(416, 360, 360, 108, 'Cola + consumidor', 'capa2_ingesta/ · un hilo, en orden de llegada', C.c2);
  s += caja(796, 360, 360, 108, 'Preproceso', 'capa3_preproceso/ · formato y tamaño', C.c3);
  s += R(416, 488, 740, 116, { fill: 'url(#gOrange)', r: 12 });
  s += T(440, 528, 'Capa 4 en la GPU', { size: 22, w: 700, fill: '#fff' });
  s += T(440, 560, 'capa4/ · modelo cargado una sola vez (unos 10 s) · ≈ 2,5 GB de memoria de GPU', { size: 17, fill: '#ffedd5' });
  s += T(440, 586, 'Una petición a la vez; la cola ordena el resto', { size: 17, fill: '#ffedd5' });
  s += caja(416, 624, 740, 150, 'Capa 6 · apoyo al revisor', 'Interpretación y certeza · lectura OCR (RapidOCR en CPU) · cuentas y consulta al emisor simulada · resumen para el revisor · informes HTML y PDF (Jinja2, ReportLab)', C.c6);
  // GPU
  s += R(390, 830, 790, 92, { fill: '#0b1220', r: 16 });
  for (let i = 0; i < 18; i++) s += R(414 + i * 14, 846 + (i % 2) * 4, 8, 56, { fill: '#22c55e', op: 0.25 + (i % 3) * 0.2, r: 2 });
  s += T(680, 868, 'NVIDIA RTX 5060 Laptop · 8 GB · sm_120', { size: 19, w: 700, fill: '#e2e8f0' });
  s += T(680, 898, 'PyTorch 2.7.1 + CUDA 12.8 · en CPU: 20–40 s por documento', { size: 17, fill: '#94a3b8' });
  s += L(785, 800, 785, 830, { stroke: '#0b1220', sw: 4 });
  // almacenamiento
  const alm = (y, t, d, col, dash) => R(1230, y, 336, 136, { fill: C.white, stroke: mix(col, 0.55), dash, shadow: !dash }) +
    `<path d="M1258 ${y + 30} a22 8 0 0 0 44 0 a22 8 0 0 0 -44 0 v34 a22 8 0 0 0 44 0 v-34" fill="${mix(col, 0.15)}" stroke="${col}" stroke-width="2"/>` +
    T(1318, y + 46, t, { size: 19, w: 700, fill: C.navy }) + T(1258, y + 92, d, { size: 15.5, fill: C.slate, wrap: 290, lh: 1.3 });
  s += alm(160, 'Base de datos', 'SQLite en datos/forensedoc.db, o PostgreSQL 16 con Docker', C.c5);
  s += alm(318, 'Expedientes', 'datos/analisis/FD-…/ · original, resultado.json y evidencia/', C.c5);
  s += alm(476, 'Modelos', 'modelos/*.pth y calibracion_capa4.json (solo lectura)', C.c4);
  s += alm(634, 'API de Anthropic', 'Claude, opcional: solo la imagen de la boleta, con registro', C.violet, '8 6');
  // flechas
  s += A([[336, 224], [410, 280]], { stroke: C.c6, sw: 3 });
  s += A([[336, 382], [410, 300]], { stroke: C.c2, sw: 3 });
  s += A([[336, 540], [410, 316]], { stroke: C.c3, sw: 3 });
  s += A([[1158, 286], [1224, 228]], { stroke: C.c5, sw: 3 });
  s += A([[1158, 414], [1224, 386]], { stroke: C.c5, sw: 3 });
  s += A([[1158, 546], [1224, 544]], { stroke: C.c4, sw: 3 });
  s += A([[1158, 700], [1224, 700]], { stroke: C.violet, sw: 3, dash: '8 6' });
  s += R(34, 948, 1532, 72, { fill: C.bg, r: 14 });
  s += T(60, 978, 'Alternativa: docker compose con dos servicios, db (PostgreSQL 16) y app (FastAPI + Capa 4 con GPU), y los volúmenes pgdata, datos y modelos.', { size: 18, fill: C.ink });
  s += T(60, 1004, 'Los pesos nunca van dentro de la imagen: se montan como volumen y se verifican por SHA-256.', { size: 18, fill: C.slate });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- clases de parámetros
function parametros() {
  const W = 1600, H = 820;
  let s = Head('Parámetros de la Capa 4', 'Tres clases de parámetros y quién puede cambiar cada una', C.c5);
  const cols = [
    ['FIJOS', C.navy, 'capa4/config.py', [['Ventana / solape / lado máx.', '512 / 64 / 768 px'], ['Área mínima de región', '16 px'], ['Vecinas de contexto', '12'], ['Regiones reportadas', 'máx. 20'], ['Límites de entrada', '25 MB · 321–4 000 px']], 'Nadie, sin re-validar (regresión + aceptación)'],
    ['CALIBRADOS', C.c5, 'modelos/calibracion_capa4.json', [['temperature', '0,9'], ['pixel_threshold', '0,65'], ['doc_threshold_fpr5', '0,895'], ['doc_threshold_fpr3', 'sin calibrar'], ['Nitidez mínima (módulo 1)', '150'], ['checkpoint_sha256', 'pendiente']], 'Salen del cuaderno con el checkpoint; nunca a mano'],
    ['CONFIGURABLES', C.c4, 'por petición (Capa 6)', [['modo_contexto', 'rescore'], ['alpha', '0,5 · [0,3; 0,7]'], ['fpr_objetivo', '0,05'], ['umbral_documental', '0,849 ★']], 'La Capa 6 · ForenseDOC: 0,849 (10-dic-2026)'],
  ];
  cols.forEach(([t, col, src, filas, quien], i) => {
    const x = 34 + i * (500 + 16), y = 150, w = 500, h = 620;
    s += R(x, y, w, h, { fill: C.white, stroke: mix(col, 0.4), shadow: true });
    s += `<path d="M${x} ${y + 14} a14 14 0 0 1 14 -14 h${w - 28} a14 14 0 0 1 14 14 v76 h-${w} z" fill="${col}"/>`;
    s += T(x + 28, y + 46, t, { size: 26, w: 700, fill: '#fff', ls: 2 });
    s += T(x + 28, y + 74, src, { size: 15.5, mono: true, fill: '#ffffff', op: 0.8 });
    filas.forEach(([k, v], j) => {
      const yy = y + 130 + j * 66;
      const dest = v.includes('★');
      s += R(x + 18, yy - 30, w - 36, 54, { fill: dest ? mix(C.amber, 0.18) : (j % 2 ? C.white : C.bg), r: 10, stroke: dest ? C.amber : 'none' });
      s += T(x + 34, yy + 4, k, { size: 18.5, fill: C.ink, mono: /_/.test(k) });
      s += T(x + w - 34, yy + 4, v.replace(' ★', ''), { size: 19, w: 700, fill: dest ? '#b45309' : col, anchor: 'end' });
    });
    s += R(x + 18, y + h - 100, w - 36, 80, { fill: mix(col, 0.08), r: 10 });
    s += T(x + 34, y + h - 68, 'Quién lo cambia', { size: 15, w: 700, fill: col, ls: 1 });
    s += T(x + 34, y + h - 40, quien, { size: 17, fill: C.ink, wrap: w - 70 });
    if (i === 2) s += T(x + 34, y + 420, ['★ Umbral operativo nuevo. El calibrado 0,895', 'sigue en el JSON (doc_threshold_fpr5) y', 'umbral_origen indica cuál decidió.'], { size: 17, fill: '#b45309', lh: 1.45 });
  });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- umbral 0,849 frente a 0,895
function umbral() {
  const W = 1600, H = 880;
  let s = Head('Decisión documental', 'Umbral operativo 0,849 frente al calibrado 0,895', C.amber);
  const xa = 260, xb = 1500, v0 = 0.6, v1 = 1.0;
  const X = v => xa + (v - v0) / (v1 - v0) * (xb - xa);
  const yr = 330, ya = 500;
  // zona de revisión
  s += R(X(0.849), 160, xb - X(0.849), 470, { fill: mix(C.amber, 0.08), r: 0 });
  s += R(X(0.895), 160, xb - X(0.895), 470, { fill: mix(C.red, 0.05), r: 0 });
  s += T(X(0.849) - 14, 196, 'REVISAR si doc_score ≥ umbral →', { size: 17, w: 700, fill: '#b45309', anchor: 'end' });
  // eje
  s += L(xa, 600, xb, 600, { stroke: C.ink, sw: 2 });
  for (let v = 0.6; v <= 1.0001; v += 0.05) {
    s += L(X(v), 600, X(v), 610, { stroke: C.ink, sw: 2 });
    s += T(X(v), 640, v.toFixed(2).replace('.', ','), { size: 18, fill: C.slate, anchor: 'middle' });
  }
  s += T((xa + xb) / 2, 676, 'doc_score (puntuación del documento: máximo de la red entre sus regiones)', { size: 18, fill: C.slate, anchor: 'middle' });
  // columna «0 / sin regiones»
  s += R(60, 250, 150, 340, { fill: C.bg, r: 12 });
  s += T(135, 280, 'Sin regiones', { size: 16, w: 700, fill: C.slate, anchor: 'middle' });
  s += T(135, 302, 'doc_score = 0', { size: 15, fill: C.slate, anchor: 'middle' });
  // umbrales
  s += L(X(0.895), 160, X(0.895), 600, { stroke: C.slate, sw: 3, dash: '10 8' });
  s += L(X(0.849), 160, X(0.849), 600, { stroke: C.amber, sw: 5 });
  s += R(X(0.849) - 128, 120, 256, 34, { fill: C.amber, r: 17 });
  s += T(X(0.849), 143, 'OPERATIVO 0,849', { size: 17, w: 700, fill: '#fff', anchor: 'middle', ls: 1 });
  s += R(X(0.895) + 12, 210, 238, 56, { fill: '#fff', stroke: C.slate, r: 10, sw: 1.5 });
  s += T(X(0.895) + 26, 234, 'Calibrado 0,895', { size: 16, w: 700, fill: C.slate });
  s += T(X(0.895) + 26, 256, 'FPR 5 % en RTM', { size: 15, fill: C.slate });
  // filas
  s += T(xa, yr - 62, 'BOLETAS ALTERADAS (8)', { size: 16, w: 700, fill: C.red, ls: 1 });
  s += T(xa, ya - 62, 'BOLETAS AUTÉNTICAS (4)', { size: 16, w: 700, fill: C.green, ls: 1 });
  s += L(xa, yr, xb, yr, { stroke: C.line, sw: 1.5, dash: '3 6' }) + L(xa, ya, xb, ya, { stroke: C.line, sw: 1.5, dash: '3 6' });
  const alt = [[0.9643, '010 empalme', -1], [0.8872, '005 precio', -1, -40], [0.84896, '', 1], [0.8027, '', -1], [0.8006, '013 · 017 · 020', -1], [0.7987, '', -1], [0.6957, '018 cantidad', -1]];
  alt.forEach(([v, n, up, dx = 0]) => {
    const revisa = v >= 0.849;
    s += Circ(X(v), yr, 14, { fill: revisa ? C.red : '#fff', stroke: C.red, sw: 3 });
    if (n) s += T(X(v) + dx, yr + (up < 0 ? -26 : 44), n, { size: 15.5, fill: C.ink, anchor: 'middle', w: revisa ? 700 : 400 });
  });
  s += Circ(135, yr, 14, { fill: '#fff', stroke: C.red, sw: 3 }) + T(135, yr + 44, '016 mínima', { size: 15.5, anchor: 'middle', fill: C.ink });
  s += Circ(X(0.6763), ya, 14, { fill: '#fff', stroke: C.green, sw: 3 }) + T(X(0.6763), ya + 44, 'good_012', { size: 15.5, anchor: 'middle', fill: C.ink });
  [-26, 0, 26].forEach(d => { s += Circ(135 + d, ya, 12, { fill: '#fff', stroke: C.green, sw: 3 }); });
  s += T(135, ya + 44, '002 · 007 · 019', { size: 15.5, anchor: 'middle', fill: C.ink });
  s += T(X(0.849) - 14, yr + 50, ['006 cantidad · 0,84896', 'queda justo debajo del umbral'], { size: 15, fill: '#b45309', anchor: 'end', italic: true });
  // resumen
  const res = [
    ['Con 0,895 (calibrado)', '1 de 8 alteradas a revisión · 0 de 4 auténticas', C.slate],
    ['Con 0,849 (operativo)', '2 de 8 alteradas a revisión · 0 de 4 auténticas', '#b45309'],
    ['Aceptación CP-RTM (336 reales)', 'Umbral ≈ 0,85: ≈ 39 % de alteradas y 4,8 % de auténticas a revisión (frente a 29 % y 2,9 %)', C.c5],
  ];
  res.forEach(([t, d, col], i) => {
    const x = 34 + i * 516, y = 712;
    s += R(x, y, 500, 140, { fill: C.bg, r: 14 }) + R(x, y, 8, 140, { fill: col, r: 4 });
    s += T(x + 28, y + 40, t, { size: 19, w: 700, fill: col });
    s += T(x + 28, y + 74, d, { size: 17, fill: C.ink, wrap: 450, lh: 1.32 });
  });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- flujo de un reclamo
function flujo() {
  const W = 1600, H = 670;
  let s = Head('Caso de uso · reclamo de un cliente', 'De la foto de la boleta a la respuesta, capa por capa', C.c6);
  const pasos = [
    ['Cliente', 'Presenta el reclamo con la foto de la boleta en el portal o en tienda', C.c1, '1'],
    ['Ingesta', 'Códigos TK y FD, SHA-256 del original, entra a la cola', C.c2, '2'],
    ['Preproceso', 'JPEG 95 si hace falta; reducción solo si > 4 000 px', C.c3, '3'],
    ['Capa 4', 'FFDN en GPU: regiones, doc_score y decisión preliminar', C.c4, '4'],
    ['Persistencia', 'JSON completo, model_version, máscara y figuras', C.c5, '5'],
    ['Apoyo', 'OCR, cuentas, emisor simulado; Claude si el OCR falla', C.c6, '6'],
    ['Revisor', 'Otra persona dictamina y decide si el reclamo procede', C.c6, '7'],
    ['Respuesta', 'Correo simulado, informe HTML/PDF y consulta de estado', C.c6, '8'],
  ];
  const x0 = 34, w = 176, g = 18, y = 210;
  s += L(x0 + w / 2, y, x0 + 7 * (w + g) + w / 2, y, { stroke: C.line, sw: 6 });
  pasos.forEach(([t, d, col, n], i) => {
    const x = x0 + i * (w + g);
    s += Circ(x + w / 2, y, 34, { fill: col, stroke: '#fff', sw: 5 });
    s += T(x + w / 2, y + 11, n, { size: 30, w: 700, fill: '#fff', anchor: 'middle' });
    s += R(x, y + 62, w, 250, { fill: C.white, stroke: mix(col, 0.45), shadow: true });
    s += R(x, y + 62, w, 8, { fill: col, r: 4 });
    s += T(x + 18, y + 112, t, { size: 22, w: 700, fill: C.navy });
    s += T(x + 18, y + 150, d, { size: 17, fill: C.slate, wrap: w - 32, lh: 1.35 });
  });
  // bandas de capas
  const banda = (i0, i1, t, col) => {
    const xa = x0 + i0 * (w + g), xb = x0 + i1 * (w + g) + w;
    return R(xa, 548, xb - xa, 44, { fill: mix(col, 0.12), r: 22 }) + T((xa + xb) / 2, 576, t, { size: 17, w: 700, fill: col, anchor: 'middle' });
  };
  s += banda(0, 0, 'Capa 1', C.c1) + banda(1, 1, 'Capa 2', C.c2) + banda(2, 2, 'Capa 3', C.c3) + banda(3, 3, 'Capa 4', C.c4) + banda(4, 4, 'Capa 5', C.c5) + banda(5, 7, 'Capa 6 · decisión humana', C.c6);
  s += T(48, 640, 'La Capa 4 propone (REVISAR o SIN_EVIDENCIA); la persona decide. El cliente nunca recibe la palabra «auténtico», solo si su reclamo procede.', { size: 18, fill: C.slate, italic: true });
  return Svg(W, H, s);
}

// ---------------------------------------------------------------- mapa de pantallas e interfaces
function pantallas(iconos) {
  const W = 1600, H = 1110;
  let s = Head('Interfaces de usuario', 'Pantallas de ForenseDOC y el permiso que habilita cada una', C.c6);
  const t = [
    ['panel', 'Panel', 'Indicadores, cola de validación y actividad', 'panel.ver'],
    ['nuevo', 'Nuevo análisis', 'Carga del documento y máscara de referencia', 'analisis.crear'],
    ['historial', 'Historial', 'Búsqueda por código, archivo, caso o SHA-256', 'analisis.ver_*'],
    ['nuevo', 'Resultado', 'Término, certeza, zonas con lupa, evidencia', 'analisis.ver_*'],
    ['perfiles', 'Validación humana', 'Dictamen firmado por otra persona', 'analisis.validar'],
    ['auditoria', 'Informes', 'HTML autocontenido y PDF', 'reportes.descargar'],
    ['reclamos', 'Reclamos', 'Bandeja priorizada, atención y respuesta', 'reclamos.*'],
    ['reclamos', 'Portal de clientes', 'Presentar y consultar un reclamo', 'público'],
    ['usuarios', 'Usuarios', 'Alta, edición, activar, restablecer clave', 'usuarios.*'],
    ['perfiles', 'Perfiles y permisos', 'Matriz editable de 13 permisos', 'roles.gestionar'],
    ['auditoria', 'Auditoría', 'Bitácora de accesos y acciones', 'auditoria.ver'],
    ['sistema', 'Sistema y modelo', 'GPU, calibración, versión Capa 4, pesos', 'sistema.*'],
  ];
  const cols = 4, w = 371, h = 168, g = 16, x0 = 34, y0 = 146;
  t.forEach(([ic, n, d, p], i) => {
    const x = x0 + (i % cols) * (w + g), y = y0 + Math.floor(i / cols) * (h + g);
    const col = p === 'público' ? C.c3 : (/reclamo/.test(p) ? C.c2 : (/sistema|auditoria|usuarios|roles/.test(p) ? C.tr : C.c6));
    s += R(x, y, w, h, { fill: C.white, stroke: C.line, shadow: true });
    s += R(x + 20, y + 22, 56, 56, { fill: mix(col, 0.12), r: 14 });
    const svg = (iconos[ic] || '').replace('<svg ', `<svg x="${x + 32}" y="${y + 34}" width="32" height="32" `).replace(/currentColor/g, col);
    s += svg;
    s += T(x + 94, y + 48, n, { size: 21, w: 700, fill: C.navy });
    s += T(x + 94, y + 76, d, { size: 16, fill: C.slate, wrap: w - 110, lh: 1.3 });
    const pl = Pill(x + 20, y + h - 46, p, { size: 15, mono: true, fill: mix(col, 0.1), color: col });
    s += pl.svg;
  });
  // API
  const ay = 720;
  s += R(34, ay, 1532, 370, { fill: '#0f1b2d', r: 18 });
  s += T(64, ay + 46, 'API REST · /api/docs (OpenAPI)', { size: 21, w: 700, fill: '#fff' });
  const grupos = [
    ['/api/auth', 'login · yo · cambiar-clave · salir'],
    ['/api/analisis', 'crear · listar · detalle · imagen · validacion · reporte.html|pdf · asistente'],
    ['/api/reclamos', 'crear · listar · detalle · atender · reporte · asistente · reclamos-resumen'],
    ['/api/portal', 'info · reclamos (público) · consulta'],
    ['/api/usuarios · /api/roles', 'gestión de usuarios, perfiles y permisos'],
    ['/api/sistema', 'estado · capa4/version · cargar-modelo · descargar-pesos'],
    ['/api/panel · /api/auditoria', 'indicadores del panel · bitácora de auditoría'],
    ['/api/salud', 'monitor: {ok, version}, sin autenticación'],
  ];
  grupos.forEach(([r, d], i) => {
    const x = 64, y = ay + 92 + i * 34;
    s += T(x, y, r, { size: 18, mono: true, w: 700, fill: '#7dd3fc' });
    s += T(x + 400, y, d, { size: 17, fill: '#cbd5e1' });
  });
  return Svg(W, H, s);
}

module.exports = { portada, capas, capa4, contratos, despliegue, parametros, umbral, flujo, pantallas, render };

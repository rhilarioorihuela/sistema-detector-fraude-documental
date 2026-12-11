// Utilidades comunes para construir los informes Word con docx-js.
const fs = require('fs');
const path = require('path');
const D = require('docx');
const { Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell,
  WidthType, ShadingType, BorderStyle, ImageRun, LevelFormat, PageBreak, Footer, Header, PageNumber,
  TableOfContents, TabStopType, VerticalAlign } = D;

const IMG = path.join(__dirname, 'img');
const ANCHO = 9026;              // A4 con márgenes de 1": ancho útil en DXA
const NAVY = '0F1B2D', AZUL = '2563EB', GRIS = '475569', LINEA = 'CBD5E1', FONDO = 'F1F5F9';
const F_TXT = 'Calibri', F_TIT = 'Segoe UI', F_MONO = 'Consolas';

// --- texto con **negrita** y `código` ---
function runs(texto, base = {}) {
  const partes = String(texto).split(/(\*\*[^*]+\*\*|`[^`]+`)/g).filter(Boolean);
  return partes.map(p => {
    if (p.startsWith('**')) return new TextRun({ text: p.slice(2, -2), bold: true, ...base });
    if (p.startsWith('`')) return new TextRun({ text: p.slice(1, -1), font: F_MONO, size: 19, color: '0F4C81', ...base });
    return new TextRun({ text: p, ...base });
  });
}

const P = (t, o = {}) => new Paragraph({ children: runs(t, o.run), spacing: { after: 120, line: 288 }, alignment: o.align || AlignmentType.JUSTIFIED, ...(o.p || {}) });
const H1 = t => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = t => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const H3 = t => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(t)] });
const B = (t, nivel = 0) => new Paragraph({ numbering: { reference: 'vinetas', level: nivel }, children: runs(t), spacing: { after: 60, line: 276 } });
const N = (t, ref = 'pasos') => new Paragraph({ numbering: { reference: ref, level: 0 }, children: runs(t), spacing: { after: 60, line: 276 } });
const salto = () => new Paragraph({ children: [new PageBreak()] });

function celda(t, ancho, o = {}) {
  const lineas = Array.isArray(t) ? t : [t];
  return new TableCell({
    width: { size: ancho, type: WidthType.DXA },
    shading: o.fill ? { type: ShadingType.CLEAR, color: 'auto', fill: o.fill } : undefined,
    margins: { top: 70, bottom: 70, left: 110, right: 110 },
    verticalAlign: VerticalAlign.CENTER,
    children: lineas.map(l => new Paragraph({ children: runs(l, { size: o.size || 19, color: o.color, bold: o.bold }), spacing: { after: 0, line: 252 } })),
  });
}

function tabla(cabeceras, filas, pesos, o = {}) {
  const total = pesos.reduce((a, b) => a + b, 0);
  const anchos = pesos.map(p => Math.round(p / total * ANCHO));
  anchos[anchos.length - 1] += ANCHO - anchos.reduce((a, b) => a + b, 0);
  const borde = { style: BorderStyle.SINGLE, size: 4, color: LINEA };
  const filasT = [new TableRow({ tableHeader: true, children: cabeceras.map((c, i) => celda(c, anchos[i], { fill: o.cab || NAVY, color: 'FFFFFF', bold: true })) })];
  filas.forEach((f, k) => filasT.push(new TableRow({ cantSplit: true, children: f.map((c, i) => celda(c, anchos[i], { fill: k % 2 ? FONDO : 'FFFFFF', bold: o.primeraNegrita && i === 0 })) })));
  return [new Table({ width: { size: ANCHO, type: WidthType.DXA }, columnWidths: anchos, borders: { top: borde, bottom: borde, left: borde, right: borde, insideHorizontal: borde, insideVertical: borde }, rows: filasT }),
    new Paragraph({ children: [], spacing: { after: 120 } })];
}

// recuadro de nota con borde izquierdo de color
function nota(titulo, lineas, color = AZUL, fill = 'EFF6FF') {
  const sin = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  const hijos = [new Paragraph({ children: [new TextRun({ text: titulo, bold: true, color, size: 21 })], spacing: { after: 60 } })];
  (Array.isArray(lineas) ? lineas : [lineas]).forEach(l => hijos.push(new Paragraph({ children: runs(l, { size: 20 }), spacing: { after: 50, line: 264 } })));
  return [new Table({
    width: { size: ANCHO, type: WidthType.DXA }, columnWidths: [ANCHO],
    borders: { top: sin, bottom: sin, right: sin, insideHorizontal: sin, insideVertical: sin, left: { style: BorderStyle.SINGLE, size: 24, color } },
    rows: [new TableRow({ cantSplit: true, children: [new TableCell({ width: { size: ANCHO, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, color: 'auto', fill }, margins: { top: 120, bottom: 120, left: 200, right: 160 }, children: hijos })] })],
  }), new Paragraph({ children: [], spacing: { after: 120 } })];
}

function codigo(texto) {
  return texto.split('\n').map((l, i, arr) => new Paragraph({
    children: [new TextRun({ text: l || ' ', font: F_MONO, size: 17, color: '1E293B' })],
    shading: { type: ShadingType.CLEAR, color: 'auto', fill: 'F1F5F9' },
    spacing: { after: i === arr.length - 1 ? 160 : 0, line: 240 },
    indent: { left: 120, right: 120 },
  }));
}

function tamPNG(f) { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; }

function crearFiguras() {
  let n = 0;
  return function fig(nombre, pie, anchoPx = 600) {
    const f = path.join(IMG, nombre + '.png');
    const [w, h] = tamPNG(f);
    n += 1;
    return [
      new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60 },
        children: [new ImageRun({ type: 'png', data: fs.readFileSync(f), transformation: { width: anchoPx, height: Math.round(anchoPx * h / w) }, altText: { title: pie, description: pie, name: nombre } })] }),
      new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 220 }, children: [new TextRun({ text: `Figura ${n}. `, bold: true, italics: true, size: 18, color: GRIS }), ...runs(pie, { italics: true, size: 18, color: GRIS })] }),
    ];
  };
}

function portada(img, titulo, subtitulo, meta) {
  const f = path.join(IMG, img + '.png');
  const [w, h] = tamPNG(f);
  const filas = meta.map(([k, v]) => new TableRow({ children: [celda(k, 2600, { bold: true, color: GRIS }), celda(v, ANCHO - 2600)] }));
  const sin = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  const lin = { style: BorderStyle.SINGLE, size: 4, color: LINEA };
  return [
    new Paragraph({ children: [new ImageRun({ type: 'png', data: fs.readFileSync(f), transformation: { width: 602, height: Math.round(602 * h / w) }, altText: { title: titulo, description: titulo, name: img } })], spacing: { after: 480 } }),
    new Paragraph({ children: [new TextRun({ text: 'FORENSEDOC 2.4', font: F_TIT, size: 22, bold: true, color: AZUL, characterSpacing: 60 })], spacing: { after: 120 } }),
    new Paragraph({ children: [new TextRun({ text: titulo, font: F_TIT, size: 52, bold: true, color: NAVY })], spacing: { after: 160, line: 264 } }),
    new Paragraph({ children: [new TextRun({ text: subtitulo, font: F_TIT, size: 28, color: GRIS })], spacing: { after: 600 }, border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: 'F59E0B', space: 12 } } }),
    new Table({ width: { size: ANCHO, type: WidthType.DXA }, columnWidths: [2600, ANCHO - 2600], borders: { top: sin, bottom: sin, left: sin, right: sin, insideVertical: sin, insideHorizontal: lin }, rows: filas }),
  ];
}

function documento({ titulo, portadaHijos, cuerpo }) {
  const pie = new Footer({ children: [new Paragraph({
    border: { top: { style: BorderStyle.SINGLE, size: 4, color: LINEA, space: 6 } },
    tabStops: [{ type: TabStopType.RIGHT, position: ANCHO }],
    children: [new TextRun({ text: `ForenseDOC 2.4 · ${titulo}`, size: 16, color: GRIS }), new TextRun({ children: ['\tPágina ', PageNumber.CURRENT, ' de ', PageNumber.TOTAL_PAGES_IN_SECTION], size: 16, color: GRIS })],
  })] });
  const pagina = { size: { width: 11906, height: 16838 }, margin: { top: 1300, bottom: 1300, left: 1440, right: 1440, footer: 600 } };
  return new Document({
    creator: 'Equipo ForenseDOC', title: titulo, description: titulo,
    styles: {
      default: { document: { run: { font: F_TXT, size: 22, color: '1F2937' } } },
      paragraphStyles: [
        { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: F_TIT, size: 34, bold: true, color: NAVY }, paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, keepLines: true, outlineLevel: 0, border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: AZUL, space: 4 } } } },
        { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: F_TIT, size: 26, bold: true, color: '1D4ED8' }, paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, keepLines: true, outlineLevel: 1 } },
        { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: F_TIT, size: 22, bold: true, color: NAVY }, paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, keepLines: true, outlineLevel: 2 } },
      ],
    },
    numbering: { config: [
      { reference: 'vinetas', levels: [
        { level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } },
        { level: 1, format: LevelFormat.BULLET, text: '–', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 1000, hanging: 270 } } } } ] },
      ...['pasos', 'pasos2', 'pasos3', 'pasos4'].map(r => ({ reference: r, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] })),
    ] },
    sections: [
      { properties: { page: pagina }, children: portadaHijos },
      { properties: { page: { ...pagina, pageNumbers: { start: 1 } } }, footers: { default: pie }, children: [
        new Paragraph({ children: [new TextRun({ text: 'Contenido', font: F_TIT, size: 34, bold: true, color: NAVY })], spacing: { after: 200 } }),
        new TableOfContents('Contenido', { hyperlink: true, headingStyleRange: '1-2' }),
        salto(),
        ...cuerpo,
      ] },
    ],
  });
}

async function guardar(doc, destino) {
  const buf = await Packer.toBuffer(doc);
  fs.writeFileSync(destino, buf);
  return buf.length;
}

module.exports = { P, H1, H2, H3, B, N, salto, tabla, nota, codigo, crearFiguras, portada, documento, guardar, runs };

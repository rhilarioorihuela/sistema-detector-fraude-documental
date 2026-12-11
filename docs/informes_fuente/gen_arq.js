const fs = require('fs');
const F = require('./fig_arq');
const app = fs.readFileSync('C:/Claude_carpeta/ForenseDOC_Sistema/frontend/js/app.js', 'utf8');
const iconos = {};
for (const m of app.matchAll(/^\s*(\w+): '(<svg[^']+<\/svg>)',?$/gm)) iconos[m[1]] = m[2];
(async () => {
  const solo = process.argv.slice(2);
  const figs = { a0_portada: F.portada, a1_capas: F.capas, a2_capa4: F.capa4, a3_contratos: F.contratos, a4_despliegue: F.despliegue,
    a5_parametros: F.parametros, a6_umbral: F.umbral, a7_flujo: F.flujo, a8_pantallas: () => F.pantallas(iconos) };
  for (const [n, f] of Object.entries(figs)) {
    if (solo.length && !solo.includes(n)) continue;
    const b = await F.render(n, f());
    console.log(n, Math.round(b / 1024) + ' KB');
  }
})().catch(e => { console.error(e); process.exit(1); });

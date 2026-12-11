const F = require('./fig_tec');
(async () => {
  const solo = process.argv.slice(2);
  const figs = { t0_portada: F.portada, t1_numeros: F.numeros, t2_jpeg: F.jpeg, t3_huellas: F.huellas, t4_contexto: F.contexto,
    t5_tuberias: F.tuberias, t6_ffdn: F.ffdn, t7_metricas: F.metricas, t8_pila: F.pila, t9_evidencia: F.evidencia, t10_mapa: F.mapa };
  for (const [n, f] of Object.entries(figs)) {
    if (solo.length && !solo.includes(n)) continue;
    const b = await F.render(n, f());
    console.log(n, Math.round(b / 1024) + ' KB');
  }
})().catch(e => { console.error(e); process.exit(1); });

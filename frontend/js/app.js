/* CAPA: 6 · Presentación (interfaz) · también 1 (instrucciones de captura) y 2 (subida) */
/* ForenseDOC · interfaz (sin framework, sin compilación). */
(() => {
'use strict';

// ---------------------------------------------------------------- utilidades · CAPA Transversal
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pct = (v, d = 1) => v == null ? '—' : `${Number(v).toFixed(d)} %`;
const num = (v, d = 3) => v == null ? '—' : Number(v).toFixed(d);
const fecha = (iso, conHora = true) => {
  if (!iso) return '—';
  const f = new Date(iso);
  return f.toLocaleString('es-PE', conHora ? {day:'2-digit', month:'short', year:'numeric', hour:'2-digit', minute:'2-digit'}
                                          : {day:'2-digit', month:'short', year:'numeric'});
};
const relativo = (iso) => {
  if (!iso) return '';
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (s < 60) return 'hace un momento';
  if (s < 3600) return `hace ${Math.floor(s / 60)} min`;
  if (s < 86400) return `hace ${Math.floor(s / 3600)} h`;
  return fecha(iso, false);
};

const S = { token: sessionStorage.getItem('fd_token'), yo: null, timer: null, urls: [] };
const puede = (p) => !!S.yo && S.yo.permisos.includes(p);

const CAT = {
  INDICIOS_FRAUDE: { t: 'Indicios de fraude', n: 'alto' },
  CAMBIOS_SOSPECHOSOS: { t: 'Cambios sospechosos', n: 'medio' },
  CONSIDERACIONES: { t: 'Consideraciones', n: 'consideracion' },
  SIN_EVIDENCIA: { t: 'Sin evidencia', n: 'bajo' },
};
const DICT = {
  FRAUDE_CONFIRMADO: ['Fraude confirmado', 'Hay manipulación con intención de engaño.'],
  ALTERACION_NO_FRAUDULENTA: ['Alteración no fraudulenta', 'Hubo edición, pero legítima (corrección, sello, anotación).'],
  SIN_ALTERACION: ['Sin alteración', 'El documento es auténtico: falsa alarma del modelo.'],
  NO_CONCLUYENTE: ['No concluyente', 'Se requiere el original u otra evidencia.'],
};

const I = {
  panel: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/></svg>',
  nuevo: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M14 3H6v18h12V7z"/><path d="M14 3v4h4"/><circle cx="11.5" cy="13.5" r="3"/><path d="M13.7 15.7L16 18"/></svg>',
  historial: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5M12 7v5l3 2"/></svg>',
  usuarios: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.8-3.6 3.4-5.5 6.5-5.5s5.7 1.9 6.5 5.5"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7M18 14.6c1.8.8 3 2.6 3.5 5.4"/></svg>',
  perfiles: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/></svg>',
  auditoria: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M5 3h11l3 3v15H5z"/><path d="M9 8h6M9 12h6M9 16h4"/></svg>',
  sistema: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="4" y="4" width="16" height="16" rx="1"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/></svg>',
  reclamos: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M3 7h18v4a2 2 0 0 0 0 4v4H3v-4a2 2 0 0 0 0-4z"/><path d="M15 7v12" stroke-dasharray="2 2"/></svg>',
  correo: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="3" y="5" width="18" height="14" rx="1"/><path d="M3 7l9 6 9-6"/></svg>',
  externo: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M14 4h6v6M20 4l-9 9M18 14v6H4V6h6"/></svg>',
  salir: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M15 4h4v16h-4M10 8l-4 4 4 4M6 12h10"/></svg>',
  subir: '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M12 16V4M7 9l5-5 5 5M4 16v4h16v-4"/></svg>',
  bajar: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 4v12M7 11l5 5 5-5M4 20h16"/></svg>',
  menu: '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 6h18M3 12h18M3 18h18"/></svg>',
  cerrar: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M6 6l12 12M18 6L6 18"/></svg>',
};
const MARCA = '<svg width="34" height="34" viewBox="0 0 42 42" aria-hidden="true"><rect x="1" y="1" width="40" height="40" fill="none" stroke="currentColor" stroke-width="2"/><path d="M10 31V11h12M10 21h9" stroke="currentColor" stroke-width="3" fill="none"/><circle cx="28" cy="25" r="6.5" fill="none" stroke="#d2553c" stroke-width="2.5"/><path d="M32.6 29.6l4 4" stroke="#d2553c" stroke-width="2.5"/></svg>';

function toast(msg, tipo = 'ok') {
  const t = document.createElement('div');
  t.className = 'toast' + (tipo === 'error' ? ' error' : '');
  t.textContent = msg;
  $('#toasts').appendChild(t);
  setTimeout(() => t.remove(), tipo === 'error' ? 6500 : 3800);
}

async function api(ruta, { metodo = 'GET', cuerpo, form, blob } = {}) {
  const headers = {};
  if (S.token) headers.Authorization = 'Bearer ' + S.token;
  let body;
  if (form) body = form;
  else if (cuerpo !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(cuerpo); }
  let r;
  try { r = await fetch(ruta, { method: metodo, headers, body }); }
  catch { throw new Error('No hay conexión con el servidor.'); }
  if (r.status === 401 && !ruta.endsWith('/login')) { cerrarSesion(true); throw new Error('Su sesión expiró. Ingrese nuevamente.'); }
  if (!r.ok) {
    let d = `Error ${r.status}`;
    try { const j = await r.json(); d = typeof j.detail === 'string' ? j.detail : (j.detail?.[0]?.msg || d); } catch {}
    const e = new Error(d); e.status = r.status;
    if (r.status === 403 && /cambiar su contraseña/.test(d)) { S.yo.debe_cambiar_clave = true; location.hash = '#/cuenta'; }
    throw e;
  }
  return blob ? r.blob() : r.json();
}

async function imagenAutenticada(img, url) {
  try {
    const b = await api(url, { blob: true });
    const u = URL.createObjectURL(b); S.urls.push(u); img.src = u;
  } catch { img.alt = 'No disponible'; }
}
// Abre el informe (PDF o HTML) en una pestaña nueva del navegador, sin descargarlo.
// La pestaña se abre en el mismo clic (antes del fetch) para que el bloqueador de ventanas no la frene;
// el informe se pide con el token y se muestra como blob. Desde el visor se puede imprimir o guardar.
async function verInforme(url, nombre) {
  const w = window.open('', '_blank');
  if (w) {
    w.document.title = nombre;
    w.document.body.innerHTML = '<p style="font:15px system-ui,sans-serif;color:#5b6270;margin:40px">Generando el informe ' +
      nombre.replace(/[<>&]/g, '') + '…</p>';
  }
  try {
    const b = await api(url, { blob: true });
    const u = URL.createObjectURL(b);
    if (w && !w.closed) w.location.replace(u);
    else { toast('El navegador bloqueó la pestaña nueva: se abrirá aquí mismo.'); location.assign(u); }
    setTimeout(() => URL.revokeObjectURL(u), 10 * 60 * 1000);
  } catch (e) { if (w) w.close(); toast(e.message, 'error'); }
}
function liberarUrls() { S.urls.forEach(u => URL.revokeObjectURL(u)); S.urls = []; }

function abrirCapa(html, { centro = false } = {}) {
  const v = document.createElement('div');
  v.className = 'velo' + (centro ? ' centro' : '');
  v.innerHTML = html;
  const cerrar = () => { v.remove(); document.removeEventListener('keydown', tecla); };
  const tecla = (e) => { if (e.key === 'Escape') cerrar(); };
  v.addEventListener('mousedown', (e) => { if (e.target === v) cerrar(); });
  document.addEventListener('keydown', tecla);
  document.body.appendChild(v);
  $$('[data-cerrar]', v).forEach(b => b.addEventListener('click', cerrar));
  const f = $('input,select,textarea', v); if (f) setTimeout(() => f.focus(), 30);
  return { v, cerrar };
}
function confirmar(titulo, texto, accion = 'Confirmar', peligro = false) {
  return new Promise((ok) => {
    const { v, cerrar } = abrirCapa(`<div class="modal" role="dialog" aria-modal="true"><header><h2>${esc(titulo)}</h2></header>
      <div class="cuerpo">${texto}</div><footer><button class="btn fantasma" data-no>Cancelar</button>
      <button class="btn ${peligro ? 'peligro' : 'primario'}" data-si>${esc(accion)}</button></footer></div>`, { centro: true });
    $('[data-no]', v).onclick = () => { cerrar(); ok(false); };
    $('[data-si]', v).onclick = () => { cerrar(); ok(true); };
  });
}
function mostrarClave(usuario, clave) {
  abrirCapa(`<div class="modal" role="dialog" aria-modal="true"><header><h2>Contraseña temporal</h2></header>
    <div class="cuerpo"><p>Entregue esta contraseña a <b>${esc(usuario)}</b> por un canal seguro. Solo se muestra una vez;
    el sistema pedirá cambiarla en el primer ingreso.</p><div class="clave-temporal">${esc(clave)}</div></div>
    <footer><button class="btn" data-copiar>Copiar</button><button class="btn primario" data-cerrar>Entendido</button></footer></div>`, { centro: true });
  $('[data-copiar]').onclick = () => navigator.clipboard?.writeText(clave).then(() => toast('Copiada al portapapeles.'));
}

// ---------------------------------------------------------------- sesión · CAPA Transversal (autenticación)
function guardarSesion(token, yo) { S.token = token; S.yo = yo; sessionStorage.setItem('fd_token', token); }
async function cerrarSesion(silencioso = false) {
  if (!silencioso && S.token) { try { await api('/api/auth/salir', { metodo: 'POST' }); } catch {} }
  S.token = null; S.yo = null; sessionStorage.removeItem('fd_token');
  clearInterval(S.timer); location.hash = '#/ingreso'; vistaIngreso();
}

function vistaIngreso() {
  $('#app').innerHTML = `
  <div class="acceso">
    <section class="acceso-escena" aria-hidden="false">
      <div class="marca">${MARCA}<div><b>ForenseDOC</b><small>Laboratorio de documentos</small></div></div>
      <div>
        <div class="recibo" aria-hidden="true">
          <div style="text-align:center;font-weight:600;letter-spacing:.12em">BOLETA DE VENTA</div>
          <div class="l" style="width:70%;margin:10px auto"></div>
          <div class="fila"><span>Servicio técnico</span><span>120.00</span></div>
          <div class="fila"><span>Repuestos</span><span>85.50</span></div>
          <div class="fila marcada"><span>Total S/</span><b>2<span style="color:#b4361f">9</span>5.50</b><span class="etq">R-01</span></div>
          <div class="l"></div><div class="l" style="width:60%"></div>
          <div class="lupa"></div>
        </div>
        <h1>Cada cifra alterada deja una huella.</h1>
        <p>Localización de alteraciones en comprobantes y documentos financieros mediante la red FFDN, con evidencia trazable y dictamen humano.</p>
      </div>
      <div class="acceso-pie"><span>UNMSM · Tópicos avanzados en computación</span><span>Inferencia local · una boleta solo sale hacia Claude (IA) si el OCR no la lee o si el revisor lo pide</span></div>
    </section>
    <section class="acceso-form">
      <form id="f-ingreso" novalidate>
        <h2>Ingreso al laboratorio</h2>
        <p class="sub">Use las credenciales asignadas por el administrador.</p>
        <div id="err" class="error-form oculto" role="alert"></div>
        <label class="campo"><span>Usuario</span><input class="entrada" name="usuario" autocomplete="username" required autofocus></label>
        <label class="campo"><span>Contraseña</span><div class="con-boton"><input class="entrada" name="clave" type="password" autocomplete="current-password" required>
          <button type="button" data-ver>Mostrar</button></div></label>
        <button class="btn primario ancho" type="submit">Ingresar</button>
        <div class="nota-seg"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" style="flex:none;margin-top:2px"><rect x="5" y="11" width="14" height="10" rx="1"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>
          <span>Acceso restringido. Tras 5 intentos fallidos la cuenta se bloquea 15 minutos. Toda actividad queda registrada en la bitácora.</span></div>
        <a class="enlace-portal" href="#/portal">${I.reclamos}<span><b>¿Es cliente?</b> Presente o consulte su reclamo</span><span aria-hidden="true">→</span></a>
      </form>
    </section>
  </div>`;
  const f = $('#f-ingreso');
  $('[data-ver]', f).onclick = (e) => { const i = f.clave; i.type = i.type === 'password' ? 'text' : 'password'; e.target.textContent = i.type === 'password' ? 'Mostrar' : 'Ocultar'; };
  f.onsubmit = async (e) => {
    e.preventDefault();
    const err = $('#err'); err.classList.add('oculto');
    if (!f.usuario.value.trim() || !f.clave.value) { err.textContent = 'Ingrese usuario y contraseña.'; err.classList.remove('oculto'); return; }
    const b = $('button[type=submit]', f); b.disabled = true; b.innerHTML = '<span class="cargando"></span> Verificando…';
    try {
      const r = await api('/api/auth/login', { metodo: 'POST', cuerpo: { usuario: f.usuario.value.trim(), clave: f.clave.value } });
      guardarSesion(r.token, r.usuario);
      location.hash = r.usuario.debe_cambiar_clave ? '#/cuenta' : '#/panel';
      enrutar();
    } catch (ex) {
      err.textContent = ex.message; err.classList.remove('oculto'); f.clave.value = ''; f.clave.focus();
      b.disabled = false; b.textContent = 'Ingresar';
    }
  };
}

// ---------------------------------------------------------------- marco · CAPA 6
const RUTAS = [
  { id: 'panel', t: 'Panel', g: 'Trabajo', p: 'panel.ver' },
  { id: 'nuevo', t: 'Nuevo análisis', g: 'Trabajo', p: 'analisis.crear' },
  { id: 'historial', t: 'Historial de revisiones', g: 'Trabajo', p: ['analisis.ver_propios', 'analisis.ver_todos'] },
  { id: 'reclamos', t: 'Reclamos de clientes', g: 'Atención', p: 'reclamos.ver' },
  { id: 'usuarios', t: 'Usuarios', g: 'Administración', p: 'usuarios.ver' },
  { id: 'perfiles', t: 'Perfiles y permisos', g: 'Administración', p: 'usuarios.ver' },
  { id: 'auditoria', t: 'Auditoría', g: 'Administración', p: 'auditoria.ver' },
  { id: 'sistema', t: 'Sistema y modelo', g: 'Administración', p: 'sistema.ver' },
];
const permitido = (r) => Array.isArray(r.p) ? r.p.some(puede) : puede(r.p);

function marco(activo, miga, titulo, acciones = '') {
  const grupos = {};
  RUTAS.filter(permitido).forEach(r => (grupos[r.g] ||= []).push(r));
  const nav = Object.entries(grupos).map(([g, rs]) => `<div class="grupo">${g}</div>` +
    rs.map(r => `<a href="#/${r.id}" class="${r.id === activo ? 'activo' : ''}" ${r.id === activo ? 'aria-current="page"' : ''}>${I[r.id]}<span>${r.t}</span>${r.id === 'historial' ? '<span class="cuenta oculto" id="n-pend"></span>' : ''}${r.id === 'reclamos' ? '<span class="cuenta oculto" id="n-rec"></span>' : ''}</a>`).join('')).join('');
  const ini = (S.yo.nombre || S.yo.usuario).split(/\s+/).map(x => x[0]).slice(0, 2).join('').toUpperCase();
  $('#app').innerHTML = `
  <div class="marco">
    <aside class="riel" id="riel">
      <div class="marca">${MARCA}<div><b>ForenseDOC</b><small>UNMSM · Capa 4</small></div></div>
      <nav class="nav" aria-label="Principal">${nav}</nav>
      <div class="yo"><a href="#/cuenta" class="inicial" title="Mi cuenta" style="text-decoration:none">${esc(ini)}</a>
        <div style="min-width:0"><b>${esc(S.yo.nombre)}</b><small>${esc(S.yo.rol)}</small></div>
        <button title="Cerrar sesión" aria-label="Cerrar sesión" id="b-salir">${I.salir}</button></div>
    </aside>
    <div class="principal">
      <header class="barra">
        <button class="menu-movil" id="b-menu" aria-label="Abrir menú">${I.menu}</button>
        <div><div class="miga">${esc(miga)}</div><h1>${titulo}</h1></div>
        <div class="acciones">${acciones}</div>
      </header>
      <main class="contenido" id="vista"></main>
    </div>
  </div>`;
  $('#b-salir').onclick = () => cerrarSesion();
  $('#b-menu').onclick = () => $('#riel').classList.toggle('abierto');
  if (puede('reclamos.ver')) api('/api/reclamos-resumen').then(x => {
    const n = $('#n-rec'); if (n && x.abiertos) { n.textContent = x.abiertos; n.classList.remove('oculto'); }
  }).catch(() => {});
  $$('.nav a').forEach(a => a.addEventListener('click', () => $('#riel').classList.remove('abierto')));
  return $('#vista');
}

function botonNuevo() { return puede('analisis.crear') ? `<a class="btn primario" href="#/nuevo">${I.nuevo.replace('<svg', '<svg width="16" height="16"')}Nuevo análisis</a>` : ''; }
function pastillaCat(c) { const k = CAT[c]; return k ? `<span class="pastilla n-${k.n}">${k.t}</span>` : '<span class="pastilla n-neutro">—</span>'; }
function estadoAnalisis(a) {
  if (a.estado === 'COMPLETADO') return a.estado_validacion === 'VALIDADO' ? '<span class="est ok">Validado</span>' : '<span class="est pend">Por validar</span>';
  if (a.estado === 'ERROR') return '<span class="est err">Error</span>';
  return `<span class="est proc">${a.estado === 'EN_COLA' ? 'En cola' : 'Procesando'}</span>`;
}

// ---------------------------------------------------------------- panel · CAPA 6
async function vistaPanel() {
  const v = marco('panel', 'Trabajo', 'Panel', botonNuevo());
  v.innerHTML = '<div class="esqueleto" style="height:110px"></div>';
  let d;
  try { d = await api('/api/panel'); } catch (e) { v.innerHTML = `<div class="vacio"><b>No se pudo cargar el panel</b>${esc(e.message)}</div>`; return; }
  const indicios = d.por_categoria.INDICIOS_FRAUDE || 0;
  const max = Math.max(1, ...d.serie_14_dias.map(x => x.n));
  const totalCat = Object.values(d.por_categoria).reduce((a, b) => a + b, 0);
  const colores = { INDICIOS_FRAUDE: 'var(--sello)', CAMBIOS_SOSPECHOSOS: 'var(--ambar)', CONSIDERACIONES: 'var(--pizarra)', SIN_EVIDENCIA: 'var(--bosque)' };
  const fila = (a) => `<li data-id="${a.id}"><div><div class="cod">${esc(a.codigo)}</div><div class="sec">${esc(a.nombre_archivo)} · ${relativo(a.creado)}</div></div>
     <div class="der">${a.estado === 'COMPLETADO' ? pastillaCat(a.categoria) : estadoAnalisis(a)}<div class="sec mono" style="margin-top:4px">${a.doc_score != null ? 'puntuación ' + num(a.doc_score, 2) : ''}</div></div></li>`;
  v.innerHTML = `
    <section class="libro" aria-label="Indicadores">
      <div><i class="acento" style="background:var(--tinta)"></i><span>Análisis</span><b>${d.total}</b><small>${d.en_proceso} en proceso · ${d.errores} con error</small></div>
      <div><i class="acento" style="background:var(--ambar)"></i><span>Por validar</span><b>${d.pendientes_validacion}</b><small>esperan dictamen humano</small></div>
      <div><i class="acento" style="background:var(--sello)"></i><span>Indicios de fraude</span><b>${indicios}</b><small>sobre el umbral calibrado</small></div>
      <div><i class="acento" style="background:var(--bosque)"></i><span>Validados</span><b>${d.validados}</b><small>con dictamen firmado</small></div>
    </section>
    <div class="rejilla g-7-5" style="margin-top:20px">
      <section class="hoja"><div class="hoja-cab"><h3>Cola de validación · mayor puntuación primero</h3>
        ${puede('analisis.ver_todos') || puede('analisis.ver_propios') ? '<div class="acciones"><a class="btn chico fantasma" href="#/historial?validacion=PENDIENTE">Ver todo</a></div>' : ''}</div>
        ${d.por_validar.length ? `<ul class="lista-mini">${d.por_validar.map(fila).join('')}</ul>` : '<div class="vacio"><b>Nada pendiente</b>Todos los análisis completados tienen dictamen.</div>'}
      </section>
      <section class="hoja"><div class="hoja-cab"><h3>Actividad · 14 días</h3></div><div class="hoja-cuerpo">
        <div class="barras" role="img" aria-label="Análisis por día">${d.serie_14_dias.map(x => `<div title="${x.dia}: ${x.n}"><i class="${x.n ? '' : 'cero'}" style="height:${Math.max(2, 100 * x.n / max)}%"></i><small>${x.dia.slice(8)}</small></div>`).join('')}</div>
        <h3 style="font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--grafito);margin:24px 0 0">Resultado del modelo</h3>
        <div class="reparto">${Object.entries(colores).map(([k, c]) => `<i style="width:${totalCat ? 100 * (d.por_categoria[k] || 0) / totalCat : 0}%;background:${c}"></i>`).join('')}</div>
        <div class="leyenda">${Object.entries(CAT).map(([k, c]) => `<span style="color:${colores[k]}"><em style="color:var(--tinta);font-style:normal">${c.t}</em></span><b>${d.por_categoria[k] || 0}</b>`).join('')}</div>
      </div></section>
    </div>
    <section class="hoja" style="margin-top:20px"><div class="hoja-cab"><h3>Recientes</h3></div>
      ${d.recientes.length ? `<ul class="lista-mini">${d.recientes.map(fila).join('')}</ul>` : `<div class="vacio"><b>Aún no hay análisis</b>${puede('analisis.crear') ? 'Empiece con <a href="#/nuevo">un nuevo análisis</a>.' : ''}</div>`}
    </section>`;
  $$('.lista-mini li', v).forEach(li => li.onclick = () => location.hash = '#/analisis/' + li.dataset.id);
  if (puede('reclamos.ver')) {
    try {
      const x = await api('/api/reclamos-resumen');
      const sec = document.createElement('section');
      sec.className = 'hoja'; sec.style.marginTop = '20px';
      sec.innerHTML = `<div class="hoja-cab"><h3>Reclamos por atender · plazo más cercano primero</h3><div class="acciones">
          <span class="sec" style="font-size:12.5px;color:var(--grafito)">${x.abiertos} abiertos${x.vencidos ? ` · <b style="color:var(--sello)">${x.vencidos} vencidos</b>` : ''}</span>
          <a class="btn chico fantasma" href="#/reclamos">Ver bandeja</a></div></div>
        ${x.proximos.length ? `<ul class="lista-mini">${x.proximos.map(r => `<li data-rec="${r.id}"><span class="prio p-${r.prioridad}" title="Prioridad ${r.prioridad}"></span>
          <div><div class="cod">${esc(r.codigo)}</div><div class="sec">${esc(r.cliente_nombre)} · ${esc(r.tipo_reclamo_texto)}</div></div>
          <div class="der">${pastillaComprobante(r.analisis)}<div class="sec" style="margin-top:4px">${plazo(r)}</div></div></li>`).join('')}</ul>`
          : '<div class="vacio"><b>Bandeja al día</b>No hay reclamos pendientes.</div>'}`;
      v.appendChild(sec);
      $$('[data-rec]', sec).forEach(li => li.onclick = () => location.hash = '#/reclamo/' + li.dataset.rec);
    } catch {}
  }
  if (d.pendientes_validacion && puede('analisis.validar')) { const n = $('#n-pend'); n.textContent = d.pendientes_validacion; n.classList.remove('oculto'); }
}

// ---------------------------------------------------------------- nuevo análisis · CAPA 1 (instrucciones de captura) y 2 (subida)
async function vistaNuevo() {
  const v = marco('nuevo', 'Trabajo', 'Nuevo análisis');
  let op, est;
  try { [op, est] = await Promise.all([api('/api/analisis/opciones'), puede('sistema.ver') ? api('/api/sistema') : Promise.resolve(null)]); }
  catch (e) { v.innerHTML = `<div class="vacio"><b>No disponible</b>${esc(e.message)}</div>`; return; }
  const chip = est ? (() => {
    const d = est.dispositivo || {};
    const sinPesos = !est.pesos_base_presentes;
    const cls = sinPesos ? 'mal' : (est.perfil === 'tdoc_base' || d.aviso ? 'aviso' : '');
    const txt = sinPesos ? 'Sin pesos del modelo: un administrador debe descargarlos en <a href="#/sistema">Sistema</a>.'
      : `<b>${est.perfil === 'capa4_afinado' ? 'FFDN afinada (Capa 4)' : 'FFDN base TDOC · sin calibrar'}</b> · ${d.dispositivo === 'cuda' ? esc(d.gpu) : 'CPU'}${d.aviso ? `<br><span style="color:var(--ambar)">${esc(d.aviso)}</span>` : ''}`;
    return `<div class="chip-modelo"><span class="punto ${cls}"></span><div>${txt}</div></div>`;
  })() : '';
  v.innerHTML = `
  <form id="f-nuevo" class="rejilla g-8-4" novalidate>
    <div>
      <label class="zona" id="zona" tabindex="0">
        <input type="file" name="imagen" accept="${op.extensiones.join(',')}" class="sr" required>
        <div id="zona-vacia"><div class="icono">${I.subir}</div><b>Arrastre aquí la imagen del documento</b>
          <small>o haga clic para elegirla · ${op.extensiones.map(x => x.slice(1).toUpperCase()).join(', ')} · hasta ${op.max_mb} MB</small></div>
        <div id="zona-previa" class="vista-previa oculto"></div>
      </label>
      <section class="hoja" style="margin-top:20px"><div class="hoja-cuerpo">
        <div class="rejilla g2">
          <label class="campo"><span>Tipo de documento</span><select class="entrada" name="tipo_documento">${op.tipos_documento.map(t => `<option>${esc(t)}</option>`).join('')}</select></label>
          <label class="campo"><span>Referencia del caso</span><input class="entrada" name="referencia_caso" maxlength="120" placeholder="p. ej. Reembolso 2026-118"></label>
        </div>
        <label class="campo"><span>Observaciones</span><textarea class="entrada" name="observaciones" maxlength="4000" placeholder="Origen del documento, quién lo presentó, motivo de la revisión…"></textarea></label>
        <details class="plegable"><summary>Tengo la máscara de la alteración real (para medir IoU y F1)</summary>
          <label class="campo"><span>Máscara de referencia</span><input class="entrada" type="file" name="mascara" accept=".png,.jpg,.jpeg,.bmp,.tif,.tiff">
          <small>Imagen binaria del mismo tamaño: blanco = alterado, negro = intacto. Sin máscara, la certeza se estima con la validación del modelo.</small></label>
        </details>
      </div></section>
    </div>
    <aside>
      <section class="hoja"><div class="hoja-cab"><h3>Protocolo</h3></div><div class="hoja-cuerpo">
        <ol class="pasos">
          <li><div><b>Preservación</b><span>Se registra el SHA-256 del original y se revisan sus metadatos; un JPEG pasa a la red byte a byte, sin regrabar.</span></div></li>
          <li><div><b>Decodificación</b><span>RGB, coeficientes DCT del JPEG y tabla de cuantización.</span></div></li>
          <li><div><b>Captura</b><span>Nitidez, ruido y compresión: ¿la imagen es fiable?</span></div></li>
          <li><div><b>Red FFDN</b><span>Mapa por píxel en ventanas de 512 px alineadas a la rejilla JPEG.</span></div></li>
          <li><div><b>Regiones</b><span>Zonas sobre el umbral calibrado, ordenadas por puntuación.</span></div></li>
          <li><div><b>Contexto</b><span>Cada región se compara con texto similar del mismo documento.</span></div></li>
          <li><div><b>Veredicto</b><span>Término, certeza y recomendación. El dictamen final es humano.</span></div></li>
        </ol>
      </div></section>
      <div class="aviso-caja" style="margin-top:16px;font-size:13px"><b>Use el archivo original de la cámara</b>: de frente, completo y sin filtros. No una captura de pantalla ni un reenvío por mensajería: la recompresión borra las huellas de edición (el acierto baja de 0,90 a 0,53).</div>
      <div style="margin-top:16px">${chip}</div>
      <button class="btn primario ancho" style="margin-top:16px" type="submit" id="b-enviar" disabled>Analizar documento</button>
      <p style="font-size:12.5px;color:var(--grafito);margin:10px 2px">El documento se procesa en este servidor. No se envía a servicios externos.</p>
    </aside>
  </form>`;
  const f = $('#f-nuevo'), zona = $('#zona'), input = f.imagen;
  const mostrar = (file) => {
    if (!file) return;
    const ext = '.' + (file.name.split('.').pop() || '').toLowerCase();
    if (!op.extensiones.includes(ext)) { toast('Formato no permitido.', 'error'); input.value = ''; return; }
    if (file.size > op.max_mb * 1048576) { toast(`El archivo supera ${op.max_mb} MB.`, 'error'); input.value = ''; return; }
    const u = URL.createObjectURL(file); S.urls.push(u);
    $('#zona-vacia').classList.add('oculto');
    const p = $('#zona-previa'); p.classList.remove('oculto');
    p.innerHTML = `<img src="${u}" alt="Vista previa"><div class="ficha-archivo"><span class="mono">${esc(file.name)}</span><span>${(file.size / 1048576).toFixed(2)} MB · <u>cambiar</u></span></div>`;
    $('img', p).onerror = () => { $('img', p).replaceWith(Object.assign(document.createElement('div'), { className: 'vacio', textContent: 'Vista previa no disponible para este formato (se analizará igual).' })); };
    $('#b-enviar').disabled = false;
  };
  input.onchange = () => mostrar(input.files[0]);
  zona.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); input.click(); } });
  ['dragenter', 'dragover'].forEach(ev => zona.addEventListener(ev, (e) => { e.preventDefault(); zona.classList.add('arrastre'); }));
  ['dragleave', 'drop'].forEach(ev => zona.addEventListener(ev, (e) => { e.preventDefault(); zona.classList.remove('arrastre'); }));
  zona.addEventListener('drop', (e) => { const fl = e.dataTransfer.files; if (fl.length) { input.files = fl; mostrar(fl[0]); } });
  f.onsubmit = async (e) => {
    e.preventDefault();
    if (!input.files[0]) return;
    const b = $('#b-enviar'); b.disabled = true; b.innerHTML = '<span class="cargando"></span> Enviando…';
    const fd = new FormData();
    fd.append('imagen', input.files[0]);
    if (f.mascara.files[0]) fd.append('mascara', f.mascara.files[0]);
    ['tipo_documento', 'referencia_caso', 'observaciones'].forEach(k => fd.append(k, f[k].value));
    try { const r = await api('/api/analisis', { metodo: 'POST', form: fd }); location.hash = '#/analisis/' + r.id; }
    catch (ex) { toast(ex.message, 'error'); b.disabled = false; b.textContent = 'Analizar documento'; }
  };
}

// ---------------------------------------------------------------- revisión de origen (Capa 3) · CAPA 3 (mostrada en la 6)
function bloqueOrigen(o, margen = 20) {
  if (!o || o.estado === 'no_legible') return '';
  const ex = o.exif || {}, cam = [ex.fabricante, ex.modelo].filter(Boolean).join(' ');
  const avisos = (o.indicios || []).filter(x => x.nivel === 'aviso'), info = (o.indicios || []).filter(x => x.nivel !== 'aviso');
  const cab = avisos.length
    ? `<div class="aviso-caja"><b>Archivo con señales de haber pasado por otras manos.</b> Son indicios de los metadatos y la compresión: no deciden el veredicto.</div>`
    : `<div class="aviso-caja ok" style="border-color:var(--bosque)"><b>Sin señales en los metadatos.</b> Calidad JPEG y tamaño compatibles con un archivo original.</div>`;
  return `<section class="hoja" style="margin-top:${margen}px"><div class="hoja-cab"><h3>Revisión del archivo</h3><span class="mono" style="font-size:12px;color:var(--grafito)">Capa 3 · metadatos</span></div><div class="hoja-cuerpo">
    ${cab}
    <dl class="kv" style="margin-top:10px">
      <dt>Formato</dt><dd>${esc(o.formato || '—')} · ${o.ancho}×${o.alto} px</dd>
      <dt>Calidad JPEG</dt><dd>${o.calidad_jpeg_est != null ? '≈ ' + num(o.calidad_jpeg_est, 0) : '—'}${o.canal_mensajeria ? ' · <b style="color:var(--ambar)">regrabado o mensajería</b>' : ''}</dd>
      <dt>Cámara</dt><dd>${esc(cam || 'sin datos')}</dd>
      <dt>Programa</dt><dd>${esc(ex.software || 'sin datos')}</dd>
      <dt>Fechas</dt><dd>captura ${esc(ex.fecha_captura || '—')} · modificación ${esc(ex.fecha_modificacion || '—')}</dd>
    </dl>
    ${avisos.length ? `<ul class="lista-puntos aviso">${avisos.map(x => `<li>${esc(x.texto)}</li>`).join('')}</ul>` : ''}
    ${info.length ? `<ul class="lista-puntos">${info.map(x => `<li>${esc(x.texto)}</li>`).join('')}</ul>` : ''}
  </div></section>`;
}

// ---------------------------------------------------------------- resultado · CAPA 6 (veredicto de la Capa 4)
async function vistaAnalisis(id) {
  const v = marco('historial', 'Expediente', 'Cargando…');
  let a;
  try { a = await api('/api/analisis/' + id); } catch (e) { v.innerHTML = `<div class="vacio"><b>No encontrado</b>${esc(e.message)}</div>`; return; }
  $('.barra h1').innerHTML = `<span class="mono" style="font-size:.82em">${esc(a.codigo)}</span>`;
  const acc = $('.barra .acciones');
  if (a.estado === 'COMPLETADO' && puede('reportes.descargar')) {
    acc.innerHTML = `<button class="btn" data-rep="html">${I.bajar}HTML</button><button class="btn primario" data-rep="pdf">${I.bajar}PDF</button>`;
    $$('[data-rep]', acc).forEach(b => b.onclick = () => verInforme(`/api/analisis/${a.id}/reporte.${b.dataset.rep}`, `ForenseDOC_${a.codigo}.${b.dataset.rep}`));
  }
  const meta = `<div class="cabecera-exp"><div style="flex:1;min-width:0">
      <div class="meta"><span>Archivo <b class="mono">${esc(a.nombre_archivo)}</b></span><span>Tipo <b>${esc(a.tipo_documento)}</b></span>
      ${a.referencia_caso ? `<span>Caso <b>${esc(a.referencia_caso)}</b></span>` : ''}<span>Solicitó <b>${esc(a.usuario)}</b></span><span>${fecha(a.creado)}</span>
      <span>${estadoAnalisis(a)}</span></div></div></div>`;

  if (a.estado === 'EN_COLA' || a.estado === 'PROCESANDO') {
    v.innerHTML = meta + `<section class="hoja proceso"><div class="escaner">${'<div class="l"></div>'.repeat(9)}</div>
      <h3>${a.estado === 'EN_COLA' ? 'En cola de análisis' : 'Analizando el documento'}</h3>
      <p style="color:var(--grafito);margin:0">Red FFDN, regiones, contexto y lectura del texto del comprobante. ${a.en_cola > 1 ? `Hay ${a.en_cola} documentos en cola.` : 'Suele tardar unos segundos con GPU.'}</p></section>
      ${bloqueOrigen(a.revision_origen)}`;
    clearInterval(S.timer);
    S.timer = setInterval(async () => {
      try { const n = await api('/api/analisis/' + id); if (n.estado !== a.estado) { clearInterval(S.timer); vistaAnalisis(id); } } catch { clearInterval(S.timer); }
    }, 1500);
    return;
  }
  if (a.estado === 'ERROR') {
    v.innerHTML = meta + `<section class="hoja"><div class="hoja-cuerpo"><div class="aviso-caja mal"><b>No analizable.</b> ${esc(a.error)}</div>
      <p>El documento no se procesó; esto no equivale a «sin evidencia». Revise el archivo y vuelva a intentarlo.</p>
      ${puede('analisis.crear') ? '<a class="btn" href="#/nuevo">Nuevo análisis</a>' : ''}</div></section>
      ${bloqueOrigen(a.revision_origen)}`;
    return;
  }
  const r = a.resultado, i = a.interpretacion, c = i.certeza, n = CAT[i.categoria]?.n || 'neutro';
  const umbral = (r.calibracion.doc_threshold_aplicado ?? r.calibracion.doc_threshold_fpr5) * 100, punt = r.doc_score * 100;
  const vistas = vistasEvidencia(a.imagenes);
  const enlaceRec = a.reclamo ? `<a class="aviso-caja enlace-rec" href="#/reclamo/${a.reclamo.id}">${I.reclamos}<span>Este comprobante es la evidencia del reclamo <b class="mono">${esc(a.reclamo.codigo)}</b> · ${a.reclamo.estado === 'ABIERTO' ? 'por atender' : 'respondido'}. Ir al reclamo →</span></a>` : '';
  v.innerHTML = meta + enlaceRec + `
  <section class="hoja f-${n}" style="overflow:hidden">
    <div class="veredicto n-${n}">
      <div><div class="etq">Dictamen preliminar del modelo</div><div class="termino">${esc(i.termino)}</div><p>${esc(i.resumen)}</p>
        <div class="escala" aria-label="Puntuación ${pct(punt)} frente a umbral ${pct(umbral)}">
          <div class="pista"></div><div class="marca-umbral" style="left:${umbral}%"><span>umbral ${pct(umbral, 1)}</span></div>
          <div class="aguja" style="left:${Math.min(100, Math.max(0, punt))}%"></div>
          <div class="ejes"><span>0</span><span>50</span><span>100</span></div></div>
      </div>
      <div class="sello">${r.decision === 'REVISAR' ? 'Revisar' : 'Sin evidencia'}<small>decisión final humana</small></div>
    </div>
    <div class="certeza" style="background:var(--hoja)">
      <div><span>Certeza · F1</span><b>${pct(c.certeza_pct)}</b><small>${c.fuente === 'IMAGEN' ? 'medida en esta imagen' : 'estimada con la validación del modelo'}</small></div>
      <div><span>IoU</span><b>${pct(c.IoU_pct)}</b><small>${c.fuente === 'IMAGEN' ? 'superposición con la referencia' : 'superposición media en validación'}</small></div>
      <div><span>Puntuación del documento</span><b>${pct(c.puntuacion_documento_pct)}</b><small>${r.n_regions} región(es) · no es probabilidad de fraude</small></div>
    </div>
  </section>

  <div class="rejilla g-8-4" style="margin-top:20px">
    <div>
      <section class="hoja"><div class="hoja-cab"><h3>Evidencia</h3><div class="acciones"><div class="segmentos" role="group" aria-label="Vista">
        ${vistas.map(([k, t], j) => `<button type="button" data-img="${k}" aria-pressed="${j === 0}">${t}</button>`).join('')}</div></div></div>
        <div class="visor"><img id="visor" alt="Evidencia del análisis"></div>
        ${c.fuente === 'IMAGEN' ? '<div class="hoja-cuerpo" style="font-size:12.5px;color:var(--grafito)">En «Contra referencia»: verde = acierto · rojo = marca sin alteración · azul = alteración omitida.</div>' : ''}
      </section>
      ${bloqueZonas(a.zonas, '', r)}
      ${r.metricas_referencia_imagen ? (() => { const m = r.metricas_referencia_imagen; return `<section class="hoja" style="margin-top:20px"><div class="hoja-cab"><h3>Métricas contra la referencia</h3></div>
        <table class="tabla"><thead><tr><th>IoU</th><th>F1</th><th>Precisión</th><th>Recall</th><th>Región principal</th><th>TP / FP / FN</th></tr></thead>
        <tbody><tr><td class="num">${pct(c.IoU_pct)}</td><td class="num">${pct(c.F1_pct)}</td><td class="num">${pct(c.precision_pct)}</td><td class="num">${pct(c.recall_pct)}</td>
        <td>${m.region_principal_acierta == null ? '—' : m.region_principal_acierta ? 'acierta' : 'no acierta'}</td><td class="num">${m.TP} / ${m.FP} / ${m.FN}</td></tr></tbody></table></section>`; })() : ''}
      ${bloqueLectura(a.lectura_vista || a.lectura)}
      ${bloqueAuditoria(a.auditoria)}
    </div>
    <aside>
      ${bloqueRevisor(a.revision)}
      <section class="hoja" style="margin-top:${a.revision ? 20 : 0}px"><div class="hoja-cab"><h3>Validación humana</h3></div><div class="hoja-cuerpo" id="val"></div></section>
      ${bloqueAsistente(a)}
      <section class="hoja" style="margin-top:20px"><div class="hoja-cab"><h3>Recomendaciones</h3></div><div class="hoja-cuerpo" style="padding-top:6px">
        <ul class="lista-puntos">${i.recomendaciones.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div></section>
      ${i.consideraciones.length ? `<section class="hoja" style="margin-top:20px"><div class="hoja-cab"><h3>Consideraciones</h3></div><div class="hoja-cuerpo" style="padding-top:6px">
        <ul class="lista-puntos aviso">${i.consideraciones.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div></section>` : ''}
      ${bloqueOrigen(a.revision_origen)}
      <section class="hoja" style="margin-top:20px"><details class="plegable hoja-cuerpo" style="padding-top:4px;padding-bottom:4px"><summary>Anexo técnico</summary>
        <dl class="kv" style="grid-template-columns:1fr;padding-bottom:14px">
          <dt>SHA-256 original</dt><dd>${esc(r.sha256_original)}</dd><dt>SHA-256 analizado</dt><dd>${esc(r.sha256_analizado)}</dd>
          <dt>Imagen</dt><dd>${r.ancho}×${r.alto} px · ${esc(r.preproceso.formato_original)}${r.preproceso.convertido_a_jpeg95 ? ' → JPEG 95' : ''}${r.preproceso.reescalado ? ' · reducida ×' + r.preproceso.reescalado : ''}</dd>
          <dt>Modelo</dt><dd>${esc(r.model_version)}</dd>
          <dt>Calibración</dt><dd>T ${r.calibracion.temperature} · píxel ${r.calibracion.pixel_threshold} · documento ${r.calibracion.umbral_origen === 'operativo' ? r.calibracion.doc_threshold_aplicado + ' (operativo; calibrado ' + r.calibracion.doc_threshold_fpr5 + ')' : r.calibracion.doc_threshold_fpr5}${r.calibracion.calibrada ? '' : ' · SIN CALIBRAR'}</dd>
          <dt>Captura</dt><dd>nitidez ${num(r.capture.sharpness_lapvar, 0)} · ruido ${num(r.capture.noise_std, 1)} · JPEG≈${num(r.capture.jpeg_quality_est, 0)} · BAG ${num(r.capture.bag_residual, 2)}${r.capture.canal_mensajeria ? ' · MENSAJERÍA/REGRABADO' : ''}${r.capture.captura_degradada ? ' · DEGRADADA' : ''}</dd>
          <dt>Ejecución</dt><dd>${esc(r.dispositivo)}${r.pico_gpu_gib ? ' · ' + r.pico_gpu_gib + ' GiB pico' : ''} · ${r.geometria.ventanas} ventana(s) de ${r.geometria.tile} px · ${r.tiempo_ms} ms · DCT ${r.dct_real_jpeg ? 'del flujo JPEG' : 'recalculada'}</dd>
          ${a.observaciones ? `<dt>Observaciones</dt><dd style="font-family:var(--sans)">${esc(a.observaciones)}</dd>` : ''}
        </dl></details></section>
      ${puede('analisis.eliminar') ? '<button class="btn peligro chico" id="b-borrar" style="margin-top:16px">Eliminar análisis</button>' : ''}
    </aside>
  </div>`;
  const visor = $('#visor');
  const ver = (k) => { $$('[data-img]', v).forEach(b => b.setAttribute('aria-pressed', b.dataset.img === k)); imagenAutenticada(visor, `/api/analisis/${a.id}/imagen/${k}`); };
  $$('[data-img]', v).forEach(b => b.onclick = () => ver(b.dataset.img));
  ver(vistas[0][0]);
  $$('img[data-src]', v).forEach(img => imagenAutenticada(img, `/api/analisis/${a.id}/imagen/${img.dataset.src}`));
  activarZonas(v, a.zonas, r);
  activarAsistente(`/api/analisis/${a.id}/asistente`, `/api/analisis/${a.id}`, a);
  pintarValidacion(a);
  const bb = $('#b-borrar');
  if (bb) bb.onclick = async () => {
    if (!await confirmar('Eliminar análisis', `<p>Se borrará <b class="mono">${esc(a.codigo)}</b> con su evidencia y validación. La acción queda en la bitácora y no se puede deshacer.</p>`, 'Eliminar', true)) return;
    try { await api('/api/analisis/' + a.id, { metodo: 'DELETE' }); toast('Análisis eliminado.'); location.hash = '#/historial'; } catch (e) { toast(e.message, 'error'); }
  };
}

function pintarValidacion(a) {
  const box = $('#val');
  if (a.validacion) {
    const x = a.validacion;
    box.innerHTML = `<div class="validado"><div style="font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--grafito);font-weight:600">Dictamen firmado</div>
      <div class="dic">${esc(x.dictamen_texto)}</div><p style="margin:0 0 10px">${esc(x.comentario || 'Sin comentarios.')}</p>
      <div style="font-size:12.5px;color:var(--grafito)">${esc(x.revisor)} <span class="mono">(${esc(x.revisor_login)})</span> · ${fecha(x.creado)}</div></div>`;
    return;
  }
  if (!a.puede_validar) {
    box.innerHTML = `<div class="pendiente-val"><div><b>Pendiente de validación humana.</b><br>${esc(a.motivo_no_validar || 'Un revisor autorizado debe emitir el dictamen antes de usar este resultado.')}</div></div>`;
    return;
  }
  box.innerHTML = `<form id="f-val"><p style="margin:0 0 12px;font-size:13.5px;color:var(--grafito)">Revise la evidencia y emita su dictamen. Quedará firmado con su usuario y no podrá modificarse.</p>
    <div class="dictamenes" style="grid-template-columns:1fr">${Object.entries(DICT).map(([k, [t, d]]) => `<label class="dictamen"><input type="radio" name="dictamen" value="${k}" required><div><b>${t}</b><span>${d}</span></div></label>`).join('')}</div>
    <label class="campo"><span>Fundamento</span><textarea class="entrada" name="comentario" maxlength="4000" placeholder="Qué observó, con qué contrastó (original, emisor, aritmética)…"></textarea>
    <small>Obligatorio para «Fraude confirmado» y «No concluyente».</small></label>
    <button class="btn primario ancho" type="submit">Firmar dictamen</button></form>`;
  $('#f-val').onsubmit = async (e) => {
    e.preventDefault();
    const f = e.target, d = f.dictamen.value;
    if (!d) { toast('Elija un dictamen.', 'error'); return; }
    if (!await confirmar('Firmar dictamen', `<p>Dictamen: <b>${esc(DICT[d][0])}</b> para <span class="mono">${esc(a.codigo)}</span>.</p><p>Quedará registrado con su usuario y fecha.</p>`, 'Firmar')) return;
    try { await api(`/api/analisis/${a.id}/validacion`, { metodo: 'POST', cuerpo: { dictamen: d, comentario: f.comentario.value } }); toast('Dictamen registrado.'); vistaAnalisis(a.id); }
    catch (ex) { toast(ex.message, 'error'); }
  };
}

// ---------------------------------------------------------------- historial · CAPA 6
async function vistaHistorial(params) {
  const v = marco('historial', 'Trabajo', 'Historial de revisiones', botonNuevo());
  const q = Object.assign({ pagina: 1 }, params);
  v.innerHTML = `<section class="hoja">
    <form class="filtros" id="f-fil">
      <label class="campo" style="flex:1;min-width:200px"><span>Buscar</span><input class="entrada" name="q" placeholder="Código, archivo, caso o SHA-256" value="${esc(q.q || '')}"></label>
      <label class="campo"><span>Resultado</span><select class="entrada" name="categoria"><option value="">Todos</option>${Object.entries(CAT).map(([k, c]) => `<option value="${k}" ${q.categoria === k ? 'selected' : ''}>${c.t}</option>`).join('')}</select></label>
      <label class="campo"><span>Validación</span><select class="entrada" name="validacion"><option value="">Todas</option><option value="PENDIENTE" ${q.validacion === 'PENDIENTE' ? 'selected' : ''}>Por validar</option><option value="VALIDADO" ${q.validacion === 'VALIDADO' ? 'selected' : ''}>Validados</option></select></label>
      <label class="campo"><span>Desde</span><input class="entrada" type="date" name="desde" value="${esc(q.desde || '')}"></label>
      <label class="campo"><span>Hasta</span><input class="entrada" type="date" name="hasta" value="${esc(q.hasta || '')}"></label>
      <button class="btn" type="submit">Filtrar</button>
    </form><div id="tabla"><div class="hoja-cuerpo"><div class="esqueleto"></div></div></div></section>`;
  const f = $('#f-fil');
  f.onsubmit = (e) => { e.preventDefault(); const p = new URLSearchParams(); ['q', 'categoria', 'validacion', 'desde', 'hasta'].forEach(k => f[k].value && p.set(k, f[k].value)); location.hash = '#/historial' + (p.toString() ? '?' + p : ''); };
  const p = new URLSearchParams(); Object.entries(q).forEach(([k, x]) => x && p.set(k, x));
  let d;
  try { d = await api('/api/analisis?' + p); } catch (e) { $('#tabla').innerHTML = `<div class="vacio"><b>Error</b>${esc(e.message)}</div>`; return; }
  if (!d.items.length) { $('#tabla').innerHTML = '<div class="vacio"><b>Sin resultados</b>Pruebe con otros filtros.</div>'; return; }
  const paginas = Math.ceil(d.total / d.por_pagina);
  $('#tabla').innerHTML = `<div style="overflow-x:auto"><table class="tabla tabla-movil"><thead><tr><th>Expediente</th><th>Documento</th><th>Resultado del modelo</th><th style="text-align:right">Certeza</th><th style="text-align:right">Puntuación</th><th>Estado</th><th>Dictamen</th><th>Solicitó</th><th>Fecha</th></tr></thead><tbody>
    ${d.items.map(a => `<tr class="clic" data-id="${a.id}"><td data-t="Expediente" class="cod">${esc(a.codigo)}</td>
      <td data-t="Documento"><div>${esc(a.nombre_archivo)}</div><div class="sec">${esc(a.tipo_documento)}${a.referencia_caso ? ' · ' + esc(a.referencia_caso) : ''}</div></td>
      <td data-t="Resultado">${a.estado === 'COMPLETADO' ? pastillaCat(a.categoria) : '—'}</td>
      <td data-t="Certeza" class="num">${pct(a.certeza_pct)}<div class="sec">${a.certeza_fuente === 'IMAGEN' ? 'medida' : a.certeza_fuente ? 'estimada' : ''}</div></td>
      <td data-t="Puntuación" class="num">${num(a.doc_score, 2)}</td><td data-t="Estado">${estadoAnalisis(a)}</td>
      <td data-t="Dictamen">${a.dictamen ? esc(DICT[a.dictamen]?.[0] || a.dictamen) : '<span class="sec">—</span>'}</td>
      <td data-t="Solicitó" class="sec">${esc(a.usuario)}</td><td data-t="Fecha" class="sec">${fecha(a.creado)}</td></tr>`).join('')}
    </tbody></table></div>
    <div class="paginas"><span>${d.total} análisis · página ${d.pagina} de ${paginas}</span><span>
      <button class="btn chico" data-p="${d.pagina - 1}" ${d.pagina <= 1 ? 'disabled' : ''}>Anterior</button>
      <button class="btn chico" data-p="${d.pagina + 1}" ${d.pagina >= paginas ? 'disabled' : ''}>Siguiente</button></span></div>`;
  $$('tr.clic', v).forEach(tr => tr.onclick = () => location.hash = '#/analisis/' + tr.dataset.id);
  $$('[data-p]', v).forEach(b => b.onclick = () => { p.set('pagina', b.dataset.p); location.hash = '#/historial?' + p; });
}

// ---------------------------------------------------------------- piezas comunes de evidencia · CAPA 6
const RES = { PROCEDE: { t: 'Procede', n: 'bajo' }, NO_PROCEDE: { t: 'No procede', n: 'alto' }, FALTA_INFO: { t: 'Falta información', n: 'medio' } };
const RES_AYUDA = {
  PROCEDE: 'El comprobante sustenta el reclamo: no está alterado o la alteración no cambia su contenido.',
  NO_PROCEDE: 'El comprobante fue adulterado en lo que importa (monto, fecha, productos).',
  FALTA_INFO: 'No se puede verificar con esta imagen: se pide el original u otra foto.',
};
const PRIO = { alta: 'Alta', media: 'Media', baja: 'Baja', cerrado: 'Cerrado' };

function vistasEvidencia(imgs) {
  const v = [['superposicion.jpg', 'Regiones'], ['mapa_calor.jpg', 'Mapa de calor']];
  if (imgs.includes('ela.png')) v.push(['ela.png', 'Nivel de error']);
  if (imgs.includes('ruido.png')) v.push(['ruido.png', 'Ruido']);
  v.push(['original.jpg', 'Original']);
  if (imgs.includes('comparacion_referencia.png')) v.push(['comparacion_referencia.png', 'Contra referencia']);
  return v.filter(([k]) => imgs.includes(k));
}
const AYUDA_VISTA = {
  'ela.png': 'Nivel de error (ELA): la imagen se recomprime y se muestra cuánto cambia cada píxel. Lo pegado o reescrito después de la foto suele brillar distinto.',
  'ruido.png': 'Ruido local: gris = ruido normal de la cámara; oscuro = zona demasiado lisa, típica de un parche tapado con un editor.',
  'mapa_calor.jpg': 'Salida por píxel de la red FFDN (escala fija 0–1).',
  'superposicion.jpg': 'Regiones que el modelo propone revisar, numeradas por puntuación.',
};
function pastillaComprobante(an) {
  if (!an) return '';
  if (an.estado === 'COMPLETADO') return pastillaCat(an.categoria);
  return estadoAnalisis({ ...an, estado_validacion: an.estado_validacion });
}
function plazo(r) {
  if (r.estado !== 'ABIERTO') return `respondido ${relativo(r.respondido)}`;
  const dias = (new Date(r.vence) - Date.now()) / 86400000;
  if (dias < 0) return `<span class="vencido">vencido hace ${Math.max(1, Math.round(-dias))} d</span>`;
  if (dias < 1) return `<span class="vencido">vence hoy</span>`;
  return `vence en ${Math.round(dias)} d`;
}
// «IA»: dato que el OCR no leyó y que leyó Claude en la imagen (sugerencia, a confirmar).
const IA = '<span class="ia-tag" title="Lo leyó Claude (IA) porque el OCR no pudo: confírmelo en la imagen">IA</span>';
function bloqueLectura(lec, { titulo = 'Lectura del comprobante' } = {}) {
  if (!lec) return '';
  const cab = `<div class="hoja-cab"><h3>${titulo}</h3><div class="acciones"><span class="sec" style="font-size:12px;color:var(--niebla)">${esc(lec.motor || '')}${lec.segundos ? ' · ' + lec.segundos + ' s' : ''}${(lec.ia_sugerido || []).length ? ' · completada por Claude' : ''}</span></div></div>`;
  if (lec.error) return `<section class="hoja" style="margin-top:20px" id="caja-lec">${cab}<div class="hoja-cuerpo"><div class="aviso-caja">${esc(lec.error)}</div></div></section>`;
  const c = lec.campos || {};
  const dato = (k, f) => c[k] ? `<b>${esc(f ? f(c[k].valor) : c[k].valor)}</b>${c[k].ia ? IA : ''}` : '<em>no leído</em>';
  const cuentas = lec.cuentas || [];
  const e = lec.emisor;
  const regs = (lec.regiones || []).filter(g => (g.datos && g.datos.length) || g.dato_ia);
  const conIA = (lec.ia_sugerido || []).length > 0;
  return `<section class="hoja" style="margin-top:20px" id="caja-lec">${cab}<div class="hoja-cuerpo">
    ${lec.error_ocr ? `<div class="aviso-caja" style="margin:0 0 12px">OCR: ${esc(lec.error_ocr)}</div>` : ''}
    ${conIA ? `<p class="nota-ia-lec">${IA} El OCR no leyó estos datos y Claude los leyó en la imagen. Son una sugerencia: confírmelos antes de decidir.</p>` : ''}
    <div class="datos-boleta">
      <div><span>RUC emisor</span>${dato('ruc')}</div><div><span>Serie y número</span>${dato('serie')}</div>
      <div><span>Fecha</span>${dato('fecha')}</div><div><span>Total</span>${dato('total', x => 'S/ ' + Number(x).toFixed(2))}</div>
      <div><span>Productos</span><b>${(c.items || []).length}</b>${(c.items || []).some(it => it.ia) ? IA : ''}</div>
    </div>
    ${cuentas.length ? `<h4 class="sub-h">Cuentas del comprobante${cuentas.some(x => x.ia) ? ' · con datos leídos por Claude ' + IA : ''}</h4><ul class="cuentas">${cuentas.map(x => `<li class="${x.ok ? 'ok' : 'mal'}"><i>${x.ok ? '✓' : '✗'}</i><span>${esc(x.texto)}</span></li>`).join('')}</ul>`
      : '<p class="sec" style="margin:12px 0 0;color:var(--grafito);font-size:13px">No se leyeron importes suficientes para comprobar las cuentas.</p>'}
    ${(c.items || []).length ? `<h4 class="sub-h">Productos leídos</h4><div style="overflow-x:auto"><table class="items-boleta">
      <thead><tr><th>Cant.</th><th>Descripción</th><th class="num">Importe</th></tr></thead>
      <tbody>${c.items.map(it => `<tr><td class="mono">${it.cantidad ?? '—'}</td><td>${esc(it.descripcion)}${it.ia ? IA : ''}</td><td class="num">${Number(it.importe).toFixed(2)}</td></tr>`).join('')}</tbody>
      <tfoot>${c.gravada ? `<tr><td></td><td>Op. gravada${c.gravada.ia ? IA : ''}</td><td class="num">${Number(c.gravada.valor).toFixed(2)}</td></tr>` : ''}${c.igv ? `<tr><td></td><td>IGV${c.igv.ia ? IA : ''}</td><td class="num">${Number(c.igv.valor).toFixed(2)}</td></tr>` : ''}${c.total ? `<tr class="total"><td></td><td>Total${c.total.ia ? IA : ''}</td><td class="num">${Number(c.total.valor).toFixed(2)}</td></tr>` : ''}</tfoot>
    </table></div>` : ''}
    ${e ? `<div class="aviso-caja ${e.consultado ? (e.coincide ? 'ok' : 'mal') : ''}" style="margin-top:14px"><b>Consulta al emisor</b> <span class="etq-sim">simulada</span>${e.ia ? ' ' + IA : ''}<br>${esc(e.texto)}</div>` : ''}
    ${regs.length ? `<h4 class="sub-h">Qué dato hay bajo cada región</h4><ul class="lista-puntos">${regs.map(g => `<li><b class="mono">R-${String(g.n).padStart(2, '0')}</b> ${g.datos && g.datos.length ? 'cae sobre ' + esc(g.datos.join(', ')) : 'según Claude, ' + esc(g.dato_ia) + ' ' + IA}</li>`).join('')}</ul>` : ''}
    <p style="font-size:12px;color:var(--niebla);margin:12px 0 0">Lectura automática (OCR): puede confundir un 0 con una O o perder un punto. Confirme los números en la imagen.</p>
  </div></section>`;
}
function visorEvidencia(v, imgs, base) {
  const vistas = vistasEvidencia(imgs);
  if (!vistas.length) return;
  const visor = $('#visor', v), ayuda = $('#ayuda-vista', v);
  const ver = (k) => {
    $$('[data-img]', v).forEach(b => b.setAttribute('aria-pressed', b.dataset.img === k));
    imagenAutenticada(visor, base + k);
    if (ayuda) ayuda.textContent = AYUDA_VISTA[k] || '';
  };
  $$('[data-img]', v).forEach(b => b.onclick = () => ver(b.dataset.img));
  ver(vistas[0][0]);
}

// ---------------------------------------------------------------- ayuda al revisor (lógica del sistema del equipo) · CAPA 6
// Lo que encontró el sistema, dicho en palabras: no decide, indica qué mirar.
function bloqueRevisor(rv) {
  if (!rv) return '';
  return `<section class="hoja resumen-rev t-${rv.tono}" id="caja-rev" aria-label="Resumen para el revisor"><div class="hoja-cab"><h3>Resumen para el revisor</h3></div>
    <div class="hoja-cuerpo"><p class="texto-rev">${esc(rv.texto)}</p>
    ${rv.puntos.length ? `<ul class="lista-puntos">${rv.puntos.map(p => `<li>${esc(p)}</li>`).join('')}</ul>` : ''}
    ${rv.pruebas.length ? `<ul class="cuentas">${rv.pruebas.map(p => `<li class="${p.ok ? 'ok' : 'mal'}"><i>${p.ok ? '✓' : '✗'}</i><span>${esc(p.texto)}</span></li>`).join('')}</ul>` : ''}
    ${rv.avisos.map(x => `<p class="aviso-rev">${esc(x)}</p>`).join('')}</div></section>`;
}

// Regiones con lo que hay debajo; al elegir una se ve de cerca en la vista actual del visor.
function datoZona(z) {
  if (z.datos.length) return esc(z.datos[0]);
  if (z.dato_ia) return esc(z.dato_ia) + IA;
  return z.sobre_texto == null ? '' : z.sobre_texto ? 'texto impreso · ' + z.zona : 'papel en blanco · ' + z.zona;
}
function bloqueZonas(zs, base, res) {
  if (!zs || !zs.length) return '';
  return `<section class="hoja" style="margin-top:20px"><div class="hoja-cab"><h3>Regiones para revisión <span class="sec" style="font-weight:400">${zs.length}</span></h3></div>
    <div class="hoja-cuerpo"><div class="regiones">
    ${zs.slice(0, 8).map((z, j) => `<button type="button" class="region zona-btn ${j === 0 ? 'activa' : ''}" data-zona="${j}" aria-pressed="${j === 0}">
      <div class="img"><img data-src="region_${String(z.n).padStart(2, '0')}.jpg" alt="Región ${z.n}"></div>
      <span class="pie"><b>R-${String(z.n).padStart(2, '0')}</b><span class="mono" style="text-align:right">${num(z.score, 2)}</span>
      <span class="dato-zona">${datoZona(z)}</span>
      ${z.debil && res.decision === 'REVISAR' ? '<span class="debil">débil · puede ser falsa alarma</span>' : ''}
      <span class="medidor"><i style="width:${Math.round(z.score * 100)}%"></i></span></span></button>`).join('')}
    </div>
    <figure class="lupa-zona"><div class="lupa-marco" id="lupa"><span class="lupa-caja"></span></div><figcaption id="lupa-pie"></figcaption></figure>
    </div></section>`;
}
function activarZonas(v, zs, res) {
  const lupa = $('#lupa', v);
  if (!lupa || !zs.length) return;
  let activa = 0;
  lupa.zonas = zs;   // la lectura de Claude puede llegar después y completar «qué hay debajo»
  const pintar = () => {
    const visor = $('#visor', v), z = lupa.zonas[activa];
    if (!visor || !visor.src) return;
    const [x, y, w, h] = z.bbox, m = Math.max(12, Math.round(Math.max(w, h) * 0.25));
    const ancho = Math.min(lupa.parentElement.clientWidth || 520, 560), altoMax = 220;
    const k = Math.min(ancho / (w + 2 * m), altoMax / (h + 2 * m), 8);
    Object.assign(lupa.style, { width: Math.round((w + 2 * m) * k) + 'px', height: Math.round((h + 2 * m) * k) + 'px',
      backgroundImage: `url("${visor.src}")`, backgroundSize: `${res.ancho * k}px ${res.alto * k}px`,
      backgroundPosition: `${-(x - m) * k}px ${-(y - m) * k}px` });
    Object.assign($('.lupa-caja', lupa).style, { left: m * k + 'px', top: m * k + 'px', width: w * k + 'px', height: h * k + 'px' });
    const vista = $('[data-img][aria-pressed=true]', v);
    $('#lupa-pie', v).textContent = `Zona ${z.n} de cerca${vista ? ' · ' + vista.textContent.toLowerCase() : ''}${z.datos.length ? ' · ' + z.datos.join(', ') : z.dato_ia ? ' · según Claude: ' + z.dato_ia : ''}`;
  };
  $$('[data-zona]', v).forEach(b => b.onclick = () => {
    activa = +b.dataset.zona;
    $$('[data-zona]', v).forEach(x => { x.classList.toggle('activa', x === b); x.setAttribute('aria-pressed', x === b); });
    pintar();
  });
  const visor = $('#visor', v);
  if (visor) visor.addEventListener('load', pintar);
  pintar();
}

// El recorrido técnico, paso a paso (informe de auditoría).
function bloqueAuditoria(pasos) {
  if (!pasos || !pasos.length) return '';
  const est = { ok: 'correcto', aviso: 'con avisos', error: 'falló', pendiente: 'pendiente' };
  return `<section class="hoja" style="margin-top:20px"><details class="plegable hoja-cuerpo" style="padding-top:4px;padding-bottom:4px">
    <summary>Auditoría técnica · paso a paso</summary>
    <ol class="pasos-aud">${pasos.map(p => `<li class="e-${p.estado}"><i title="${est[p.estado]}"></i><div>
      <div class="cab-paso"><b>${esc(p.titulo)}</b><span>${esc(p.modulo)}${p.ms != null ? ' · ' + p.ms + ' ms' : ''}</span></div>
      ${p.detalle.map(d => `<div class="det">${esc(d)}</div>`).join('')}</div></li>`).join('')}</ol></details></section>`;
}

// Segunda lectura OPCIONAL con Claude: la pide un revisor; la imagen sale del equipo hacia Anthropic.
const NIVEL_IA = { bajo: ['Atención baja', 'bajo'], medio: ['Atención media', 'medio'], alto: ['Atención alta', 'alto'] };
function bloqueAsistente(x) {
  const e = x.asistente_estado || {}, s = x.asistente;
  if (!s && !x.asistente_puede) return '';
  let cuerpo;
  if (s && s.estado === 'PENDIENTE') {
    cuerpo = `<p class="sec" style="margin:0"><span class="cargando"></span> ${s.automatico ? 'El OCR no leyó los datos clave: Claude está leyendo la boleta' : 'Claude está revisando el comprobante'}… (suele tardar entre 20 y 60 s). La lectura y el resumen se completarán solos.</p>`;
  } else if (s && s.estado === 'LISTO') {
    const o = s.resultado, n = NIVEL_IA[o.nivel_atencion] || ['', 'neutro'];
    cuerpo = `<div class="nota-ia"><span class="pastilla n-${n[1]}">${n[0]}</span><p>${esc(o.resumen)}</p></div>
      ${o.datos_verificados.length ? `<h4 class="sub-h">Datos: OCR frente a la imagen</h4><table class="items-boleta"><thead><tr><th>Dato</th><th>OCR</th><th>En la imagen</th><th></th></tr></thead><tbody>
        ${o.datos_verificados.map(d => `<tr class="${d.coincide ? '' : 'difiere'}"><td>${esc(d.campo)}</td><td class="mono">${esc(d.lectura_ocr)}</td><td class="mono">${esc(d.en_imagen)}</td><td>${d.coincide ? '✓' : '✗'}</td></tr>`).join('')}</tbody></table>` : ''}
      ${o.observaciones.length ? `<h4 class="sub-h">Lo que observa en las zonas</h4><ul class="lista-puntos">${o.observaciones.map(b => `<li><b>${esc(b.zona)}:</b> ${esc(b.observacion)}</li>`).join('')}</ul>` : ''}
      ${o.que_revisar.length ? `<h4 class="sub-h">Qué comprobar antes de dictaminar</h4><ul class="lista-puntos">${o.que_revisar.map(b => `<li>${esc(b)}</li>`).join('')}</ul>` : ''}
      ${o.limitaciones ? `<p class="sec" style="font-size:12.5px;margin:10px 0 0">Limitaciones: ${esc(o.limitaciones)}</p>` : ''}
      <p class="pie-ia">${esc(s.modelo_respondio || s.modelo)} · ${s.ms ? (s.ms / 1000).toFixed(0) + ' s · ' : ''}${s.automatico ? 'automática: el OCR no leyó los datos' : 'pedida por ' + esc(s.solicitado_por)} · ${fecha(s.solicitado)}</p>`;
  } else if (s && s.estado === 'ERROR') {
    cuerpo = `<div class="aviso-caja mal" style="margin:0">${esc(s.error)}</div>`;
  } else {
    cuerpo = `<p class="sec" style="margin:0;font-size:13.5px">Claude lee la boleta en la foto, la compara con lo que leyó el OCR, dice qué dato hay bajo cada zona y qué comprobar. Se pide sola cuando el OCR no lee los datos. Es una nota de apoyo: el dictamen lo pone usted.</p>`;
  }
  const puedePedir = x.asistente_puede && e.disponible && !(s && s.estado === 'PENDIENTE');
  const pie = !x.asistente_puede ? '' : e.disponible
    ? `${puedePedir ? `<button type="button" class="btn ${s ? 'fantasma chico' : 'ancho'}" id="b-ia" style="margin-top:12px">${s ? 'Volver a pedir' : 'Pedir segunda lectura a Claude'}</button>` : ''}
       <p class="privacidad-ia">La imagen del comprobante se envía a Anthropic (Claude). No se envían el nombre, el correo, el documento ni el motivo del cliente. Queda en la bitácora.</p>`
    : `<p class="privacidad-ia">No disponible: ${esc(e.motivo || '')}</p>`;
  return `<section class="hoja asistente-ia" style="margin-top:20px" id="caja-ia"><div class="hoja-cab"><h3>Segunda lectura · asistente IA</h3><div class="acciones"><span class="etq-sim">${s && s.automatico ? 'automática' : 'apoyo'}</span></div></div>
    <div class="hoja-cuerpo">${cuerpo}${pie}</div></section>`;
}
// Cuando llega la lectura de Claude se repintan el resumen, la lectura y «qué hay debajo» de cada zona,
// sin tocar el resto de la vista (el formulario de atención no pierde lo escrito).
function completarConIA(n) {
  const rev = $('#caja-rev'), lec = $('#caja-lec'), lupa = $('#lupa');
  if (rev && n.revision) rev.outerHTML = bloqueRevisor(n.revision);
  if (lec && n.lectura_vista) lec.outerHTML = bloqueLectura(n.lectura_vista, { titulo: lec.querySelector('h3').textContent });
  (n.zonas || []).slice(0, 8).forEach((z, j) => { const s = $(`[data-zona="${j}"] .dato-zona`); if (s) s.innerHTML = datoZona(z); });
  if (lupa && n.zonas) lupa.zonas = n.zonas;
}
// Solo se repinta esta caja (no la vista): el formulario de atención no pierde lo escrito.
function activarAsistente(urlPedir, urlDetalle, x) {
  const caja = $('#caja-ia');
  if (!caja) return;
  caja.dataset.url = urlDetalle;
  const refrescar = async () => {
    const actual = $('#caja-ia');
    if (!actual || actual.dataset.url !== urlDetalle) return;   // el usuario ya cambió de vista
    let n; try { n = await api(urlDetalle); } catch { return; }
    if (!$('#caja-ia') || $('#caja-ia').dataset.url !== urlDetalle) return;
    $('#caja-ia').outerHTML = bloqueAsistente(n);
    if (n.asistente && n.asistente.estado !== 'PENDIENTE') completarConIA(n);
    activarAsistente(urlPedir, urlDetalle, n);
  };
  const b = $('#b-ia', caja);
  if (b) b.onclick = async () => {
    if (!await confirmar('Lectura con Claude', `<p>Se enviará la imagen del comprobante y los datos técnicos del análisis a la API de Anthropic. No se envían el nombre, el correo, el documento ni el motivo del cliente.</p><p>El resultado es una nota de apoyo; el dictamen sigue siendo suyo.</p>`, 'Enviar a Claude')) return;
    try { await api(urlPedir, { metodo: 'POST' }); toast('Segunda lectura en curso.'); refrescar(); } catch (e) { toast(e.message, 'error'); }
  };
  if (x.asistente && x.asistente.estado === 'PENDIENTE') setTimeout(refrescar, 3000);
}

// ---------------------------------------------------------------- reclamos · bandeja · CAPA 6
async function vistaReclamos(params) {
  const acciones = (puede('reclamos.registrar') ? `<button class="btn primario" id="b-reg">${I.reclamos.replace('<svg', '<svg width="16" height="16"')}Registrar reclamo</button>` : '')
    + `<a class="btn fantasma" href="#/portal" target="_blank" rel="noopener">${I.externo}Portal de clientes</a>`;
  const v = marco('reclamos', 'Atención', 'Reclamos de clientes', acciones);
  const q = Object.assign({ estado: 'ABIERTO', pagina: 1 }, params);
  if ($('#b-reg')) $('#b-reg').onclick = abrirRegistro;
  let op;
  try { op = await api('/api/reclamos/opciones'); } catch (e) { v.innerHTML = `<div class="vacio"><b>No disponible</b>${esc(e.message)}</div>`; return; }
  v.innerHTML = `<section class="libro" id="cifras-rec"><div><div class="esqueleto" style="height:60px"></div></div><div></div><div></div><div></div></section>
    <section class="hoja" style="margin-top:20px">
      <form class="filtros" id="f-rec">
        <div class="segmentos" role="group" aria-label="Estado" style="align-self:flex-end">
          ${[['ABIERTO', 'Por atender'], ['RESPONDIDO', 'Respondidos'], ['', 'Todos']].map(([k, t]) => `<button type="button" data-est="${k}" aria-pressed="${(q.estado || '') === k}">${t}</button>`).join('')}</div>
        <label class="campo" style="flex:1;min-width:200px"><span>Buscar</span><input class="entrada" name="q" placeholder="Código, cliente, correo, DNI o motivo" value="${esc(q.q || '')}"></label>
        <label class="campo"><span>Tipo</span><select class="entrada" name="tipo"><option value="">Todos</option>${Object.entries(op.tipos).map(([k, t]) => `<option value="${k}" ${q.tipo === k ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select></label>
        ${q.estado !== 'ABIERTO' ? `<label class="campo"><span>Resolución</span><select class="entrada" name="resolucion"><option value="">Todas</option>${Object.entries(RES).map(([k, x]) => `<option value="${k}" ${q.resolucion === k ? 'selected' : ''}>${x.t}</option>`).join('')}</select></label>` : ''}
        <button class="btn" type="submit">Filtrar</button>
      </form><div id="tabla-rec"><div class="hoja-cuerpo"><div class="esqueleto"></div></div></div></section>`;
  const f = $('#f-rec');
  const ir = (cambios) => { const p = new URLSearchParams(); const x = { ...q, ...cambios, pagina: cambios.pagina || 1 };
    ['estado', 'q', 'tipo', 'resolucion', 'pagina'].forEach(k => x[k] !== undefined && x[k] !== '' && p.set(k, x[k]));
    if (x.estado === '') p.set('estado', ''); location.hash = '#/reclamos?' + p; };
  $$('[data-est]', f).forEach(b => b.onclick = () => ir({ estado: b.dataset.est, resolucion: '' }));
  f.onsubmit = (e) => { e.preventDefault(); ir({ q: f.q.value, tipo: f.tipo.value, resolucion: f.resolucion ? f.resolucion.value : '' }); };
  const p = new URLSearchParams(); Object.entries(q).forEach(([k, x]) => x && p.set(k, x));
  let d;
  try { d = await api('/api/reclamos?' + p); } catch (e) { $('#tabla-rec').innerHTML = `<div class="vacio"><b>Error</b>${esc(e.message)}</div>`; return; }
  const k = d.conteos, pr = k.por_resolucion || {};
  $('#cifras-rec').innerHTML = `
    <div><i class="acento" style="background:var(--pizarra)"></i><span>Por atender</span><b>${k.abiertos}</b><small>reclamos abiertos</small></div>
    <div><i class="acento" style="background:var(--sello)"></i><span>Vencidos</span><b>${k.vencidos}</b><small>fuera del plazo de ${op.plazo_dias} días</small></div>
    <div><i class="acento" style="background:var(--bosque)"></i><span>Procedentes</span><b>${pr.PROCEDE || 0}</b><small>de ${k.respondidos} respondidos</small></div>
    <div><i class="acento" style="background:var(--ambar)"></i><span>No procede · falta info</span><b>${(pr.NO_PROCEDE || 0)} · ${(pr.FALTA_INFO || 0)}</b><small>comprobante alterado o sin verificar</small></div>`;
  if (!d.items.length) {
    $('#tabla-rec').innerHTML = `<div class="vacio"><b>${q.estado === 'ABIERTO' ? 'No hay reclamos por atender' : 'Sin resultados'}</b>${q.estado === 'ABIERTO' ? 'Los reclamos llegan desde el <a href="#/portal" target="_blank" rel="noopener">portal de clientes</a> o los registra Atención al cliente.' : 'Pruebe con otros filtros.'}</div>`;
    return;
  }
  const paginas = Math.ceil(d.total / d.por_pagina);
  $('#tabla-rec').innerHTML = `<div style="overflow-x:auto"><table class="tabla tabla-movil"><thead><tr><th></th><th>Reclamo</th><th>Cliente</th><th>Motivo</th><th>Comprobante · modelo</th><th style="text-align:right">Puntuación</th><th>Plazo</th><th>Estado</th></tr></thead><tbody>
    ${d.items.map(r => `<tr class="clic" data-id="${r.id}">
      <td data-t="Prioridad" style="width:18px;padding-right:0"><span class="prio p-${r.prioridad}" title="Prioridad ${PRIO[r.prioridad]}"></span></td>
      <td data-t="Reclamo"><div class="cod">${esc(r.codigo)}</div><div class="sec">${esc(r.canal_texto)} · ${relativo(r.creado)}</div></td>
      <td data-t="Cliente"><div>${esc(r.cliente_nombre)}</div><div class="sec">${esc(r.cliente_correo)}</div></td>
      <td data-t="Motivo" style="max-width:300px"><div>${esc(r.tipo_reclamo_texto)}${r.monto_reclamado != null ? ` · <span class="mono">S/ ${Number(r.monto_reclamado).toFixed(2)}</span>` : ''}</div><div class="sec recorte">${esc(r.motivo)}</div></td>
      <td data-t="Comprobante">${pastillaComprobante(r.analisis)}</td>
      <td data-t="Puntuación" class="num">${num(r.analisis.doc_score, 2)}</td>
      <td data-t="Plazo" class="sec">${plazo(r)}</td>
      <td data-t="Estado">${r.estado === 'ABIERTO' ? '<span class="est proc">Por atender</span>' : `<span class="pastilla n-${RES[r.resolucion]?.n || 'neutro'}">${esc(r.resolucion_texto)}</span>`}</td></tr>`).join('')}
    </tbody></table></div>
    <div class="paginas"><span>${d.total} reclamo(s) · página ${d.pagina} de ${paginas}</span><span>
      <button class="btn chico" data-p="${d.pagina - 1}" ${d.pagina <= 1 ? 'disabled' : ''}>Anterior</button>
      <button class="btn chico" data-p="${d.pagina + 1}" ${d.pagina >= paginas ? 'disabled' : ''}>Siguiente</button></span></div>`;
  $$('tr.clic', v).forEach(tr => tr.onclick = () => location.hash = '#/reclamo/' + tr.dataset.id);
  $$('[data-p]', v).forEach(b => b.onclick = () => ir({ pagina: +b.dataset.p }));
}

function camposReclamo(op, { conCanal }) {
  return `
    <label class="campo"><span>${conCanal ? 'Comprobante del cliente' : 'Foto de su comprobante'}</span><input class="entrada" type="file" name="comprobante" accept="${op.extensiones.join(',')}" required>
      <small>Foto o escaneo de la boleta o factura · ${op.extensiones.map(x => x.slice(1).toUpperCase()).join(', ')} · hasta ${op.max_mb} MB</small></label>
    <div class="rejilla g2" style="gap:0 14px">
      <label class="campo"><span>Nombre completo</span><input class="entrada" name="cliente_nombre" maxlength="160" required autocomplete="name"></label>
      <label class="campo"><span>DNI / RUC (opcional)</span><input class="entrada" name="cliente_documento" maxlength="12" inputmode="numeric"></label>
    </div>
    <label class="campo"><span>Correo para la respuesta</span><input class="entrada" type="email" name="cliente_correo" maxlength="254" required autocomplete="email"></label>
    <div class="rejilla g2" style="gap:0 14px">
      <label class="campo"><span>Tipo de reclamo</span><select class="entrada" name="tipo_reclamo">${Object.entries(op.tipos).map(([k, t]) => `<option value="${k}">${esc(t)}</option>`).join('')}</select></label>
      <label class="campo"><span>Monto reclamado S/ (opcional)</span><input class="entrada" name="monto_reclamado" inputmode="decimal" placeholder="0.00"></label>
    </div>
    ${conCanal ? `<label class="campo"><span>Canal por el que llegó</span><select class="entrada" name="canal">${Object.entries(op.canales).filter(([k]) => k !== 'web').map(([k, t]) => `<option value="${k}">${esc(t)}</option>`).join('')}</select></label>` : ''}
    <label class="campo"><span>Motivo del reclamo</span><textarea class="entrada" name="motivo" maxlength="4000" required placeholder="Qué pasó, qué solicita y, si corresponde, el monto que figura en el comprobante."></textarea></label>`;
}

async function abrirRegistro() {
  let op;
  try { op = await api('/api/reclamos/opciones'); } catch (e) { toast(e.message, 'error'); return; }
  const { v, cerrar } = abrirCapa(`<aside class="cajon" role="dialog" aria-modal="true" aria-label="Registrar reclamo">
    <header><h2>Registrar reclamo</h2><button class="btn fantasma chico" data-cerrar aria-label="Cerrar">${I.cerrar}</button></header>
    <form class="cuerpo" id="f-reg" novalidate>
      <p style="margin:0 0 16px;color:var(--grafito);font-size:13.5px">Para reclamos recibidos en tienda, por correo o por WhatsApp. El comprobante se analiza al instante y el reclamo pasa a la bandeja de los revisores.</p>
      ${camposReclamo(op, { conCanal: true })}
      <button class="btn primario ancho" type="submit">Registrar y analizar comprobante</button></form></aside>`);
  const f = $('#f-reg', v);
  f.onsubmit = async (e) => {
    e.preventDefault();
    if (!f.comprobante.files[0]) { toast('Adjunte el comprobante.', 'error'); return; }
    const b = $('button[type=submit]', f); b.disabled = true; b.innerHTML = '<span class="cargando"></span> Registrando…';
    const fd = new FormData(f);
    try { const r = await api('/api/reclamos', { metodo: 'POST', form: fd }); cerrar(); toast(`Reclamo ${r.codigo} registrado.`); location.hash = '#/reclamo/' + r.id; }
    catch (ex) { toast(ex.message, 'error'); b.disabled = false; b.textContent = 'Registrar y analizar comprobante'; }
  };
}

// ---------------------------------------------------------------- reclamos · atención · CAPA 6
async function vistaReclamo(id) {
  const v = marco('reclamos', 'Reclamo de cliente', 'Cargando…');
  let r;
  try { r = await api('/api/reclamos/' + id); } catch (e) { v.innerHTML = `<div class="vacio"><b>No encontrado</b>${esc(e.message)}</div>`; return; }
  const a = r.analisis_detalle;
  $('.barra h1').innerHTML = `<span class="mono" style="font-size:.82em">${esc(r.codigo)}</span>`;
  const acc = $('.barra .acciones');
  const listo = !['EN_COLA', 'PROCESANDO'].includes(a.estado);
  if (listo && puede('reportes.descargar')) {
    acc.innerHTML = `<button class="btn" data-rep="html">${I.bajar}Informe HTML</button><button class="btn primario" data-rep="pdf">${I.bajar}Informe PDF</button>`;
    $$('[data-rep]', acc).forEach(b => b.onclick = () => verInforme(`/api/reclamos/${r.id}/reporte.${b.dataset.rep}`, `ForenseDOC_${r.codigo}.${b.dataset.rep}`));
  }
  const sello = r.estado === 'RESPONDIDO'
    ? `<div class="sello n-${RES[r.resolucion].n}">${esc(r.resolucion_texto)}<small>resolución · ${fecha(r.respondido, false)}</small></div>`
    : `<div class="sello n-consideracion">En revisión<small>${r.vencido ? 'plazo vencido' : 'vence ' + fecha(r.vence, false)}</small></div>`;
  const total = new Date(r.vence) - new Date(r.creado), usado = Math.min(1, Math.max(0, ((r.respondido ? new Date(r.respondido) : Date.now()) - new Date(r.creado)) / total));
  const ficha = `<section class="hoja ficha-rec">
    <div class="ficha-cuerpo">
      <div>
        <div class="etq-rec">${esc(r.tipo_reclamo_texto)}${r.monto_reclamado != null ? ` · <span class="mono">S/ ${Number(r.monto_reclamado).toFixed(2)}</span>` : ''}</div>
        <h2 class="cliente">${esc(r.cliente_nombre)}</h2>
        <blockquote>${esc(r.motivo)}</blockquote>
        <div class="meta"><span>${I.correo}<b class="mono">${esc(r.cliente_correo)}</b></span>${r.cliente_documento ? `<span>Doc. <b class="mono">${esc(r.cliente_documento)}</b></span>` : ''}
          <span>Canal <b>${esc(r.canal_texto)}</b></span><span>Registró <b>${esc(r.registrado_por)}</b></span><span>Recibido <b>${fecha(r.creado)}</b></span></div>
      </div>
      ${sello}
    </div>
    <div class="sla ${r.vencido ? 'vencida' : ''}" title="Plazo de atención"><i style="width:${(usado * 100).toFixed(1)}%"></i></div>
    <div class="sla-pie"><span>Recibido ${fecha(r.creado, false)}</span><span>${plazo(r)}</span><span>Vence ${fecha(r.vence, false)}</span></div>
  </section>`;

  if (!listo) {
    v.innerHTML = ficha + `<section class="hoja proceso" style="margin-top:20px"><div class="escaner">${'<div class="l"></div>'.repeat(9)}</div>
      <h3>Verificando el comprobante</h3><p style="color:var(--grafito);margin:0">Red FFDN en GPU, lectura del texto, cuentas y consulta al emisor.</p></section>`;
    clearInterval(S.timer);
    S.timer = setInterval(async () => {
      try { const n = await api('/api/reclamos/' + id); if (!['EN_COLA', 'PROCESANDO'].includes(n.analisis_detalle.estado)) { clearInterval(S.timer); vistaReclamo(id); } } catch { clearInterval(S.timer); }
    }, 1500);
    return;
  }
  const i = a.interpretacion, res = a.resultado;
  const nivel = i ? (CAT[i.categoria]?.n || 'neutro') : 'alto';
  const veredicto = a.estado === 'ERROR'
    ? `<div class="hoja-cuerpo"><div class="aviso-caja mal"><b>El comprobante no se pudo analizar.</b> ${esc(a.error || '')}</div><p style="margin:0">Solo cabe pedir al cliente otra imagen o el original (resolución «Falta información»).</p></div>`
    : `<div class="mini-veredicto f-${nivel}"><div><div class="etq n-${nivel}">Modelo FFDN · preliminar</div><div class="termino n-${nivel}">${esc(i.termino)}</div><p>${esc(i.resumen)}</p></div>
        <dl><dt>Certeza (F1)</dt><dd>${pct(i.certeza.certeza_pct)}</dd><dt>IoU</dt><dd>${pct(i.certeza.IoU_pct)}</dd><dt>Puntuación</dt><dd>${pct(i.certeza.puntuacion_documento_pct)}</dd><dt>Regiones</dt><dd>${res.n_regions}</dd></dl></div>`;
  const vistas = vistasEvidencia(r.imagenes);
  v.innerHTML = ficha + `
  <div class="rejilla g-8-4" style="margin-top:20px">
    <div>
      <section class="hoja" style="overflow:hidden"><div class="hoja-cab"><h3>Comprobante · ${esc(a.codigo)}</h3>
        <div class="acciones">${puede('analisis.ver_todos') || (puede('analisis.ver_propios') && a.usuario_login === S.yo.usuario) ? `<a class="btn chico fantasma" href="#/analisis/${a.id}">Ver expediente técnico</a>` : ''}</div></div>
        ${veredicto}
        ${vistas.length ? `<div class="hoja-cab" style="border-top:1px solid var(--linea-suave)"><div class="segmentos" role="group" aria-label="Vista">${vistas.map(([k, t], j) => `<button type="button" data-img="${k}" aria-pressed="${j === 0}">${t}</button>`).join('')}</div></div>
        <div class="visor"><img id="visor" alt="Comprobante del reclamo"></div><div class="hoja-cuerpo ayuda-vista" id="ayuda-vista"></div>` : ''}
      </section>
      ${res ? bloqueZonas(r.zonas, '', res) : ''}
      ${bloqueLectura(r.lectura_vista || a.lectura, { titulo: 'Lectura de la boleta' })}
      ${bloqueAuditoria(r.auditoria)}
    </div>
    <aside>
      ${bloqueRevisor(r.revision)}
      <section class="hoja" style="margin-top:${r.revision ? 20 : 0}px"><div class="hoja-cab"><h3>${r.estado === 'ABIERTO' ? 'Atender el reclamo' : 'Respuesta al cliente'}</h3></div><div class="hoja-cuerpo" id="atencion"></div></section>
      ${bloqueAsistente(r)}
      ${i ? `<section class="hoja" style="margin-top:20px"><details class="plegable hoja-cuerpo" style="padding-top:4px;padding-bottom:4px"><summary>Recomendaciones del sistema</summary>
        <ul class="lista-puntos" style="padding-bottom:10px">${[...i.consideraciones, ...i.recomendaciones].map(x => `<li>${esc(x)}</li>`).join('')}</ul></details></section>` : ''}
      <section class="hoja" style="margin-top:20px"><div class="hoja-cab"><h3>Trazabilidad</h3></div><div class="hoja-cuerpo">
        <ol class="linea-tiempo">${r.historial.map(h => `<li><b>${esc(EVENTO[h.accion] || h.accion)}</b><span>${esc(h.usuario)} · ${fecha(h.creado)}</span></li>`).join('')}</ol></div></section>
    </aside>
  </div>`;
  visorEvidencia(v, r.imagenes, `/api/reclamos/${r.id}/imagen/`);
  $$('img[data-src]', v).forEach(img => imagenAutenticada(img, `/api/reclamos/${r.id}/imagen/${img.dataset.src}`));
  if (res) activarZonas(v, r.zonas, res);
  activarAsistente(`/api/reclamos/${r.id}/asistente`, `/api/reclamos/${r.id}`, r);
  pintarAtencion(r);
}
const EVENTO = {
  RECLAMO_RECIBIDO: 'Reclamo recibido en el portal', RECLAMO_REGISTRADO: 'Reclamo registrado', ANALISIS_SOLICITADO: 'Análisis solicitado',
  ANALISIS_VALIDADO: 'Dictamen sobre el comprobante', RECLAMO_ATENDIDO: 'Reclamo respondido · correo simulado', REPORTE_DESCARGADO: 'Informe generado',
  ASISTENTE_IA_SOLICITADO: 'Segunda lectura con IA pedida',
};

function pintarAtencion(r) {
  const box = $('#atencion');
  const a = r.analisis_detalle;
  if (r.estado !== 'ABIERTO') {
    const sig = puede('reclamos.atender') ? (r.siguiente_id
      ? `<div class="siguiente"><span>Reclamo atendido.</span><a class="btn primario chico" href="#/reclamo/${r.siguiente_id}">Siguiente ticket pendiente →</a></div>`
      : '<div class="siguiente"><span>Reclamo atendido. No quedan tickets pendientes.</span></div>') : '';
    box.innerHTML = sig + `<div class="validado" style="margin-bottom:14px"><div class="etq-mini">Resolución</div><div class="dic n-${RES[r.resolucion].n}">${esc(r.resolucion_texto)}</div>
      <div style="font-size:12.5px;color:var(--grafito)">${esc(r.revisor || '')} · ${fecha(r.respondido)}</div>
      ${r.validacion ? `<div style="margin-top:10px;font-size:13.5px">Dictamen del comprobante: <b>${esc(r.validacion.dictamen_texto)}</b></div>` : ''}</div>
      ${r.correos.map(c => `<article class="correo-sim"><div class="cab">${I.correo}<div><b>${esc(c.asunto)}</b><span>Para <span class="mono">${esc(c.para)}</span> · ${fecha(c.enviado)}</span></div></div>
        <pre>${esc(c.cuerpo)}</pre><div class="pie">${c.modo === 'SIMULADO' ? 'Correo simulado: se registra tal como saldría, no se envía.' : 'Correo enviado.'}</div></article>`).join('')}`;
    return;
  }
  if (!r.puede_atender) {
    box.innerHTML = `<div class="pendiente-val"><div><b>Pendiente de atención.</b><br>${esc(r.motivo_no_atender || (puede('reclamos.atender') ? '' : 'Un revisor autorizado debe dictaminar el comprobante y responder al cliente.'))}</div></div>`;
    return;
  }
  const requiereDictamen = a.estado === 'COMPLETADO' && !r.validacion;
  const soloFalta = a.estado === 'ERROR';
  box.innerHTML = `<form id="f-at" novalidate>
    <fieldset class="paso"><legend><i>1</i>¿Qué concluye del comprobante?</legend>
      ${r.validacion ? `<div class="validado"><div class="etq-mini">Ya dictaminado</div><div class="dic" style="font-size:17px">${esc(r.validacion.dictamen_texto)}</div><div style="font-size:12.5px;color:var(--grafito)">${esc(r.validacion.revisor)} · ${fecha(r.validacion.creado)}</div></div>`
        : soloFalta ? '<p class="sec" style="margin:0;font-size:13.5px;color:var(--grafito)">Sin análisis no hay dictamen: corresponde pedir más información.</p>'
        : `<div class="dictamenes" style="grid-template-columns:1fr">${Object.entries(DICT).map(([k, [t, d]]) => `<label class="dictamen"><input type="radio" name="dictamen" value="${k}"><div><b>${t}</b><span>${d}</span></div></label>`).join('')}</div>
        <label class="campo" style="margin-bottom:0"><span>Fundamento</span><textarea class="entrada" name="comentario" maxlength="4000" placeholder="Qué vio en la evidencia, las cuentas o la consulta al emisor…"></textarea><small>Obligatorio para «Fraude confirmado» y «No concluyente».</small></label>`}
    </fieldset>
    <fieldset class="paso"><legend><i>2</i>¿El reclamo procede?</legend>
      <div class="resoluciones">${Object.entries(RES).map(([k, x]) => `<label class="res n-${x.n}" title="${esc(RES_AYUDA[k])}"><input type="radio" name="resolucion" value="${k}" ${soloFalta && k !== 'FALTA_INFO' ? 'disabled' : ''}><span>${x.t}</span></label>`).join('')}</div>
      <p class="nota-res" id="nota-res"></p>
    </fieldset>
    <fieldset class="paso"><legend><i>3</i>Respuesta para <span class="mono" style="text-transform:none;letter-spacing:0">${esc(r.cliente_correo)}</span></legend>
      <textarea class="entrada" name="respuesta" rows="10" maxlength="8000" placeholder="Elija una resolución para cargar la plantilla."></textarea>
      <button type="button" class="btn fantasma chico oculto" id="b-plantilla" style="margin-top:6px">Volver a la plantilla</button>
    </fieldset>
    <button class="btn primario ancho" type="submit">${I.correo}Responder y registrar correo</button>
    <p style="font-size:12px;color:var(--niebla);margin:8px 2px 0">El correo es simulado: queda registrado en el reclamo y en el informe, no se envía.</p></form>`;
  const f = $('#f-at'); let editado = false;
  const cargar = (k) => { if (!editado && r.plantillas[k]) f.respuesta.value = r.plantillas[k]; };
  const marcarRes = (k) => { const el = f.querySelector(`input[name=resolucion][value=${k}]`); if (el && !el.disabled) { el.checked = true; nota(); cargar(k); } };
  const nota = () => { const d = f.dictamen ? (f.querySelector('input[name=dictamen]:checked') || {}).value : r.validacion?.dictamen;
    const k = (f.querySelector('input[name=resolucion]:checked') || {}).value;
    $('#nota-res').textContent = k ? RES_AYUDA[k] + (d === 'FRAUDE_CONFIRMADO' && k === 'PROCEDE' ? ' Atención: dictaminó fraude y aun así procede; explíquelo en la respuesta.' : '') : ''; };
  f.respuesta.addEventListener('input', () => { editado = true; $('#b-plantilla').classList.remove('oculto'); });
  $('#b-plantilla').onclick = () => { editado = false; $('#b-plantilla').classList.add('oculto'); const k = (f.querySelector('input[name=resolucion]:checked') || {}).value; if (k) cargar(k); };
  $$('input[name=resolucion]', f).forEach(x => x.onchange = () => { nota(); cargar(x.value); });
  $$('input[name=dictamen]', f).forEach(x => x.onchange = () => marcarRes(SUGERIDA[x.value]));
  if (soloFalta) marcarRes('FALTA_INFO');
  else if (r.validacion) marcarRes(SUGERIDA[r.validacion.dictamen]);
  f.onsubmit = async (e) => {
    e.preventDefault();
    const dictamen = requiereDictamen ? (f.querySelector('input[name=dictamen]:checked') || {}).value : null;
    const resolucion = (f.querySelector('input[name=resolucion]:checked') || {}).value;
    if (requiereDictamen && !dictamen) { toast('Emita su dictamen sobre el comprobante.', 'error'); return; }
    if (!resolucion) { toast('Elija si el reclamo procede.', 'error'); return; }
    if (f.respuesta.value.trim().length < 20) { toast('Escriba la respuesta al cliente.', 'error'); return; }
    if (!await confirmar('Responder al cliente', `<p>Reclamo <b class="mono">${esc(r.codigo)}</b>: <b>${esc(RES[resolucion].t)}</b>.</p>${dictamen ? `<p>Dictamen del comprobante: <b>${esc(DICT[dictamen][0])}</b>.</p>` : ''}<p>Quedará firmado con su usuario y no podrá modificarse. El correo a ${esc(r.cliente_correo)} se registra como simulado.</p>`, 'Responder')) return;
    try {
      await api(`/api/reclamos/${r.id}/atender`, { metodo: 'POST', cuerpo: { dictamen, comentario: f.comentario ? f.comentario.value : '', resolucion, respuesta: f.respuesta.value } });
      toast('Reclamo respondido.'); vistaReclamo(r.id);
    } catch (ex) { toast(ex.message, 'error'); }
  };
}
const SUGERIDA = { FRAUDE_CONFIRMADO: 'NO_PROCEDE', ALTERACION_NO_FRAUDULENTA: 'PROCEDE', SIN_ALTERACION: 'PROCEDE', NO_CONCLUYENTE: 'FALTA_INFO' };

// ---------------------------------------------------------------- portal de clientes (público) · CAPA 1 y 2 (el cliente envía su comprobante)
async function vistaPortal(modo) {
  document.title = 'Reclamos · ForenseDOC';
  let op;
  try { op = await api('/api/portal/info'); } catch (e) { op = null; }
  $('#app').innerHTML = `
  <div class="acceso portal">
    <section class="acceso-escena">
      <div class="marca">${MARCA}<div><b>ForenseDOC</b><small>Atención de reclamos</small></div></div>
      <div>
        <h1>Presente su reclamo con su comprobante.</h1>
        <p>Adjunte la foto de su boleta o factura y cuéntenos qué pasó. Verificamos el comprobante y le respondemos por correo${op ? ` en un plazo máximo de ${op.plazo_dias} días` : ''}.</p>
        <ol class="pasos-portal"><li><span><b>Adjunte</b> la foto del comprobante completo, de frente y sin filtros. Envíe el archivo original de la cámara: no una captura de pantalla ni un reenvío por mensajería.</span></li>
          <li><span><b>Guarde</b> el código de su reclamo.</span></li><li><span><b>Consulte</b> el estado aquí con su código y su correo.</span></li></ol>
      </div>
      <div class="acceso-pie"><span>¿Es personal? <a href="#/ingreso" style="color:#e9e4d8">Ingresar al laboratorio</a></span><span>Sus datos se usan solo para atender este reclamo.</span></div>
    </section>
    <section class="acceso-form" style="align-items:flex-start;overflow:auto">
      <div style="width:100%;max-width:460px">
        <div class="segmentos" role="tablist" style="margin-bottom:22px"><button type="button" data-m="nuevo" aria-pressed="${modo !== 'consulta'}">Presentar reclamo</button><button type="button" data-m="consulta" aria-pressed="${modo === 'consulta'}">Consultar estado</button></div>
        <div id="portal-cuerpo"></div>
      </div>
    </section>
  </div>`;
  $$('[data-m]').forEach(b => b.onclick = () => { location.hash = b.dataset.m === 'consulta' ? '#/portal/consulta' : '#/portal'; });
  const c = $('#portal-cuerpo');
  if (!op || !op.activo) { c.innerHTML = '<div class="vacio"><b>Portal no disponible</b>Comuníquese con atención al cliente.</div>'; return; }
  if (modo === 'consulta') {
    c.innerHTML = `<form id="f-con" novalidate><h2>Consultar mi reclamo</h2><p class="sub">Ingrese el código que recibió y el correo con que lo registró.</p>
      <label class="campo"><span>Código</span><input class="entrada mono" name="codigo" placeholder="TK-2026-00001" required></label>
      <label class="campo"><span>Correo</span><input class="entrada" type="email" name="correo" required autocomplete="email"></label>
      <button class="btn primario ancho" type="submit">Consultar</button></form><div id="con-res" style="margin-top:20px"></div>`;
    $('#f-con').onsubmit = async (e) => {
      e.preventDefault(); const f = e.target;
      try {
        const x = await api('/api/portal/consulta', { metodo: 'POST', cuerpo: { codigo: f.codigo.value, correo: f.correo.value } });
        $('#con-res').innerHTML = `<div class="hoja hoja-cuerpo"><div class="etq-mini">${esc(x.codigo)} · ${esc(x.tipo || '')}</div>
          <div style="font:600 22px/1.2 var(--serif);margin:6px 0">${esc(x.estado)}${x.resolucion ? ` · <span class="n-${RES[Object.keys(RES).find(k => RES[k].t === x.resolucion)]?.n || 'neutro'}">${esc(x.resolucion)}</span>` : ''}</div>
          <p class="sec" style="color:var(--grafito);font-size:13px;margin:0">Recibido ${fecha(x.creado)}${x.respondido ? ' · respondido ' + fecha(x.respondido) : ' · plazo hasta ' + fecha(x.vence, false)}</p>
          ${x.respuesta ? `<pre class="respuesta-cliente">${esc(x.respuesta)}</pre>` : ''}</div>`;
      } catch (ex) { $('#con-res').innerHTML = `<div class="error-form">${esc(ex.message)}</div>`; }
    };
    return;
  }
  c.innerHTML = `<form id="f-portal" novalidate><h2>Nuevo reclamo</h2><p class="sub">Todos los campos son obligatorios salvo los indicados.</p>
    ${camposReclamo(op, { conCanal: false })}
    <label class="permiso" style="padding:4px 0 14px"><input type="checkbox" name="acepta" value="1"><span style="font-size:13px">Acepto que mis datos y el comprobante se usen para atender este reclamo.</span></label>
    <button class="btn primario ancho" type="submit">Enviar reclamo</button></form>`;
  const f = $('#f-portal');
  f.onsubmit = async (e) => {
    e.preventDefault();
    if (!f.comprobante.files[0]) { toast('Adjunte la foto de su comprobante.', 'error'); return; }
    if (!f.acepta.checked) { toast('Debe aceptar el uso de sus datos para registrar el reclamo.', 'error'); return; }
    const b = $('button[type=submit]', f); b.disabled = true; b.innerHTML = '<span class="cargando"></span> Enviando…';
    try {
      const x = await api('/api/portal/reclamos', { metodo: 'POST', form: new FormData(f) });
      c.innerHTML = `<div class="recibido"><div class="etq-mini">Reclamo registrado</div><div class="codigo-grande">${esc(x.codigo)}</div>
        <p>${esc(x.mensaje)}</p><button class="btn" id="b-copiar">Copiar código</button> <a class="btn fantasma" href="#/portal/consulta">Consultar estado</a></div>`;
      $('#b-copiar').onclick = () => navigator.clipboard?.writeText(x.codigo).then(() => toast('Código copiado.'));
    } catch (ex) { toast(ex.message, 'error'); b.disabled = false; b.textContent = 'Enviar reclamo'; }
  };
}

// ---------------------------------------------------------------- usuarios · CAPA Transversal
async function vistaUsuarios() {
  const v = marco('usuarios', 'Administración', 'Usuarios', puede('usuarios.gestionar') ? '<button class="btn primario" id="b-nuevo-u">Nuevo usuario</button>' : '');
  let us, roles;
  try { [us, roles] = await Promise.all([api('/api/usuarios'), api('/api/roles')]); } catch (e) { v.innerHTML = `<div class="vacio"><b>Error</b>${esc(e.message)}</div>`; return; }
  const gest = puede('usuarios.gestionar');
  v.innerHTML = `<section class="hoja"><div style="overflow-x:auto"><table class="tabla tabla-movil"><thead><tr><th>Nombre</th><th>Usuario</th><th>Perfil</th><th>Estado</th><th>Último acceso</th>${gest ? '<th></th>' : ''}</tr></thead><tbody>
    ${us.map(u => `<tr><td data-t="Nombre"><b style="font-weight:600">${esc(u.nombre)}</b><div class="sec">${esc(u.cargo || u.correo || '')}</div></td>
      <td data-t="Usuario" class="mono">${esc(u.usuario)}</td><td data-t="Perfil">${esc(u.rol)}</td>
      <td data-t="Estado">${!u.activo ? '<span class="est err">Inactivo</span>' : u.bloqueado ? '<span class="est pend">Bloqueado</span>' : u.debe_cambiar_clave ? '<span class="est proc">Clave temporal</span>' : '<span class="est ok">Activo</span>'}</td>
      <td data-t="Último acceso" class="sec">${u.ultimo_acceso ? fecha(u.ultimo_acceso) : 'nunca'}</td>
      ${gest ? `<td style="text-align:right;white-space:nowrap"><button class="btn chico fantasma" data-ed="${u.id}">Editar</button><button class="btn chico fantasma" data-rc="${u.id}">Restablecer clave</button></td>` : ''}</tr>`).join('')}
    </tbody></table></div></section>`;
  const formU = (u) => {
    const { v: capa, cerrar } = abrirCapa(`<div class="cajon" role="dialog" aria-modal="true"><header><h2>${u ? 'Editar usuario' : 'Nuevo usuario'}</h2><button class="btn fantasma chico" data-cerrar aria-label="Cerrar">${I.cerrar}</button></header>
      <form class="cuerpo" id="f-u" novalidate>
        <label class="campo"><span>Nombre completo</span><input class="entrada" name="nombre" required maxlength="120" value="${esc(u?.nombre || '')}"></label>
        ${u ? `<div class="campo"><span>Usuario</span><div class="mono">${esc(u.usuario)}</div></div>` : '<label class="campo"><span>Usuario</span><input class="entrada" name="usuario" required maxlength="60" pattern="[a-z0-9._\\-]{3,60}" autocomplete="off"><small>Minúsculas, números, punto o guion. Ej.: mcosme</small></label>'}
        <label class="campo"><span>Correo</span><input class="entrada" name="correo" type="email" maxlength="160" value="${esc(u?.correo || '')}"></label>
        <label class="campo"><span>Cargo</span><input class="entrada" name="cargo" maxlength="120" value="${esc(u?.cargo || '')}"></label>
        <label class="campo"><span>Perfil</span><select class="entrada" name="rol_id">${roles.map(r => `<option value="${r.id}" ${u?.rol_id === r.id ? 'selected' : ''}>${esc(r.nombre)}</option>`).join('')}</select>
          <small id="desc-rol"></small></label>
        ${u ? `<label class="permiso" style="padding-left:0"><input type="checkbox" name="activo" ${u.activo ? 'checked' : ''}><div><b>Cuenta activa</b><span>Desactivar impide el ingreso y cierra sus sesiones.</span></div></label>` :
          '<p style="font-size:13px;color:var(--grafito)">Se generará una contraseña temporal que el usuario cambiará en su primer ingreso.</p>'}
        <div style="display:flex;gap:10px;margin-top:20px"><button class="btn primario" type="submit">${u ? 'Guardar cambios' : 'Crear usuario'}</button><button class="btn fantasma" type="button" data-cerrar>Cancelar</button></div>
      </form></div>`);
    const f = $('#f-u', capa);
    const desc = () => { const r = roles.find(x => x.id === +f.rol_id.value); $('#desc-rol', capa).textContent = r ? r.descripcion : ''; };
    f.rol_id.onchange = desc; desc();
    f.onsubmit = async (e) => {
      e.preventDefault();
      const datos = { nombre: f.nombre.value.trim(), correo: f.correo.value.trim(), cargo: f.cargo.value.trim(), rol_id: +f.rol_id.value };
      try {
        if (u) { datos.activo = f.activo.checked; await api('/api/usuarios/' + u.id, { metodo: 'PUT', cuerpo: datos }); toast('Usuario actualizado.'); cerrar(); }
        else { datos.usuario = f.usuario.value.trim().toLowerCase(); const r = await api('/api/usuarios', { metodo: 'POST', cuerpo: datos }); cerrar(); mostrarClave(r.usuario.usuario, r.clave_temporal); }
        vistaUsuarios();
      } catch (ex) { toast(ex.message, 'error'); }
    };
  };
  const bn = $('#b-nuevo-u'); if (bn) bn.onclick = () => formU(null);
  $$('[data-ed]', v).forEach(b => b.onclick = () => formU(us.find(u => u.id === +b.dataset.ed)));
  $$('[data-rc]', v).forEach(b => b.onclick = async () => {
    const u = us.find(x => x.id === +b.dataset.rc);
    if (!await confirmar('Restablecer contraseña', `<p>Se generará una contraseña temporal para <b>${esc(u.nombre)}</b> y se cerrarán sus sesiones abiertas.</p>`, 'Restablecer')) return;
    try { const r = await api(`/api/usuarios/${u.id}/restablecer-clave`, { metodo: 'POST' }); mostrarClave(u.usuario, r.clave_temporal); vistaUsuarios(); } catch (e) { toast(e.message, 'error'); }
  });
}

// ---------------------------------------------------------------- perfiles · CAPA Transversal
async function vistaPerfiles(selId) {
  const gest = puede('roles.gestionar');
  const v = marco('perfiles', 'Administración', 'Perfiles y permisos', gest ? '<button class="btn primario" id="b-nuevo-r">Nuevo perfil</button>' : '');
  let roles, permisos;
  try { [roles, permisos] = await Promise.all([api('/api/roles'), api('/api/permisos')]); } catch (e) { v.innerHTML = `<div class="vacio"><b>Error</b>${esc(e.message)}</div>`; return; }
  let sel = roles.find(r => r.id === selId) || roles[0];
  const modulos = {};
  permisos.forEach(p => (modulos[p.modulo] ||= []).push(p));
  const pintar = (nuevo = false) => {
    const r = nuevo ? { id: null, nombre: '', descripcion: '', permisos: [], es_sistema: false, usuarios: 0 } : sel;
    const bloqueado = !gest || r.nombre === 'Administrador';
    v.innerHTML = `<div class="rejilla" style="grid-template-columns:minmax(220px,300px) 1fr">
      <section class="hoja" style="align-self:start"><ul class="roles">${roles.map(x => `<li data-r="${x.id}" class="${!nuevo && x.id === r.id ? 'activo' : ''}"><div><b>${esc(x.nombre)}</b><small>${x.permisos.length} permisos</small></div><span class="n">${x.usuarios} usr</span></li>`).join('')}
        ${nuevo ? '<li class="activo"><div><b>Perfil nuevo</b><small>sin guardar</small></div></li>' : ''}</ul></section>
      <form class="hoja" id="f-r"><div class="hoja-cuerpo">
        <div class="rejilla g2"><label class="campo"><span>Nombre del perfil</span><input class="entrada" name="nombre" required maxlength="80" value="${esc(r.nombre)}" ${bloqueado ? 'disabled' : ''}></label>
        <label class="campo"><span>Descripción</span><input class="entrada" name="descripcion" maxlength="300" value="${esc(r.descripcion)}" ${bloqueado ? 'disabled' : ''}></label></div>
        ${r.nombre === 'Administrador' ? '<div class="aviso-caja">El perfil Administrador conserva siempre todos los permisos.</div>' : ''}
        <div class="matriz">${Object.entries(modulos).map(([m, ps]) => `<h4>${esc(m)}</h4>${ps.map(p => `<label class="permiso"><input type="checkbox" name="p" value="${p.codigo}" ${r.permisos.includes(p.codigo) ? 'checked' : ''} ${bloqueado ? 'disabled' : ''}>
          <div><b>${esc(p.nombre)}<code>${p.codigo}</code></b><span>${esc(p.descripcion)}</span></div></label>`).join('')}`).join('')}</div>
      </div>${bloqueado ? '' : `<div class="paginas" style="border-top:1px solid var(--linea-suave)"><span>${r.usuarios ? `Afecta a ${r.usuarios} usuario(s); sus sesiones se renovarán.` : ''}</span>
        <span style="display:flex;gap:8px">${r.id && !r.es_sistema ? '<button type="button" class="btn peligro chico" id="b-del-r">Eliminar</button>' : ''}<button class="btn primario" type="submit">Guardar perfil</button></span></div>`}</form></div>`;
    $$('[data-r]', v).forEach(li => li.onclick = () => { sel = roles.find(x => x.id === +li.dataset.r); pintar(); });
    const f = $('#f-r');
    f.onsubmit = async (e) => {
      e.preventDefault();
      const datos = { nombre: f.nombre.value.trim(), descripcion: f.descripcion.value.trim(), permisos: $$('input[name=p]:checked', f).map(x => x.value) };
      if (!datos.nombre) { toast('Indique el nombre del perfil.', 'error'); return; }
      try {
        const res = r.id ? await api('/api/roles/' + r.id, { metodo: 'PUT', cuerpo: datos }) : await api('/api/roles', { metodo: 'POST', cuerpo: datos });
        toast('Perfil guardado.'); vistaPerfiles(res.id);
      } catch (ex) { toast(ex.message, 'error'); }
    };
    const del = $('#b-del-r');
    if (del) del.onclick = async () => {
      if (!await confirmar('Eliminar perfil', `<p>Se eliminará el perfil <b>${esc(r.nombre)}</b>.</p>`, 'Eliminar', true)) return;
      try { await api('/api/roles/' + r.id, { metodo: 'DELETE' }); toast('Perfil eliminado.'); vistaPerfiles(); } catch (ex) { toast(ex.message, 'error'); }
    };
  };
  pintar();
  const bn = $('#b-nuevo-r'); if (bn) bn.onclick = () => pintar(true);
}

// ---------------------------------------------------------------- auditoría · CAPA Transversal
async function vistaAuditoria(params) {
  const v = marco('auditoria', 'Administración', 'Auditoría');
  const q = Object.assign({ pagina: 1 }, params);
  const p = new URLSearchParams(); Object.entries(q).forEach(([k, x]) => x && p.set(k, x));
  let d;
  try { d = await api('/api/auditoria?' + p); } catch (e) { v.innerHTML = `<div class="vacio"><b>Error</b>${esc(e.message)}</div>`; return; }
  const paginas = Math.max(1, Math.ceil(d.total / d.por_pagina));
  v.innerHTML = `<section class="hoja"><form class="filtros" id="f-a">
    <label class="campo" style="flex:1;min-width:200px"><span>Buscar</span><input class="entrada" name="q" value="${esc(q.q || '')}" placeholder="Usuario o detalle"></label>
    <label class="campo"><span>Acción</span><select class="entrada" name="accion"><option value="">Todas</option>${d.acciones.map(a => `<option ${q.accion === a ? 'selected' : ''}>${esc(a)}</option>`).join('')}</select></label>
    <button class="btn">Filtrar</button></form>
    <div style="overflow-x:auto"><table class="tabla tabla-movil"><thead><tr><th>Fecha</th><th>Usuario</th><th>Acción</th><th>Detalle</th><th>IP</th></tr></thead><tbody>
    ${d.items.map(x => `<tr><td data-t="Fecha" class="sec mono" style="white-space:nowrap">${fecha(x.creado)}</td><td data-t="Usuario" class="mono">${esc(x.usuario)}</td>
      <td data-t="Acción"><span class="est ${/FALLIDO|RECHAZ|ELIMIN/.test(x.accion) ? 'err' : /VALIDADO|LOGIN$/.test(x.accion) ? 'ok' : ''}">${esc(x.accion)}</span></td>
      <td data-t="Detalle">${esc(x.detalle)}</td><td data-t="IP" class="sec mono">${esc(x.ip)}</td></tr>`).join('') || '<tr><td colspan="5"><div class="vacio">Sin registros.</div></td></tr>'}
    </tbody></table></div>
    <div class="paginas"><span>${d.total} registros · página ${d.pagina} de ${paginas}</span><span>
      <button class="btn chico" data-p="${d.pagina - 1}" ${d.pagina <= 1 ? 'disabled' : ''}>Anterior</button>
      <button class="btn chico" data-p="${d.pagina + 1}" ${d.pagina >= paginas ? 'disabled' : ''}>Siguiente</button></span></div></section>`;
  const f = $('#f-a');
  f.onsubmit = (e) => { e.preventDefault(); const n = new URLSearchParams(); if (f.q.value) n.set('q', f.q.value); if (f.accion.value) n.set('accion', f.accion.value); location.hash = '#/auditoria?' + n; };
  $$('[data-p]', v).forEach(b => b.onclick = () => { p.set('pagina', b.dataset.p); location.hash = '#/auditoria?' + p; });
}

// ---------------------------------------------------------------- sistema · CAPA Transversal (estado de la Capa 4)
async function vistaSistema() {
  const v = marco('sistema', 'Administración', 'Sistema y modelo');
  let s;
  try { s = await api('/api/sistema'); } catch (e) { v.innerHTML = `<div class="vacio"><b>Error</b>${esc(e.message)}</div>`; return; }
  const d = s.dispositivo || {}, gest = puede('sistema.gestionar'), f = s.ficha || {}, mv = f.metricas_validacion || {}, ac = f.aceptacion_cp_rtm;
  const fila = (k, x) => `<div class="dato-sis"><span>${k}</span><b>${x ?? '—'}</b></div>`;
  v.innerHTML = `<div class="rejilla g2">
    <section class="hoja"><div class="hoja-cab"><h3>Aceleración por GPU</h3></div><div class="hoja-cuerpo">
      ${d.dispositivo === 'cuda' ? `<div class="aviso-caja ok">Inferencia en GPU: <b>${esc(d.gpu)}</b></div>` : `<div class="aviso-caja ${d.cuda_disponible ? 'mal' : ''}">${esc(d.aviso || 'Inferencia en CPU.')}</div>`}
      ${fila('GPU', esc(d.gpu || 'no detectada'))}${fila('Capacidad de cómputo', esc(d.capacidad))}${fila('Memoria de video', d.vram_gib ? d.vram_gib + ' GiB' : '—')}
      ${fila('PyTorch', esc(d.torch))}${fila('CUDA de PyTorch', esc(d.cuda_compilado || 'sin CUDA'))}
      ${fila('Arquitecturas compiladas', esc((d.arquitecturas_torch || []).join(' ')))}${fila('Dispositivo en uso', esc(d.dispositivo))}
    </div></section>
    <section class="hoja"><div class="hoja-cab"><h3>Modelo</h3><div class="acciones">${gest && s.pesos_base_presentes ? `<button class="btn chico" id="b-cargar">${s.cargado ? 'Recargar' : 'Cargar ahora'}</button>` : ''}</div></div><div class="hoja-cuerpo">
      ${!s.pesos_base_presentes ? `<div class="aviso-caja mal">Faltan los pesos FFDN/TDOC (537 MiB). ${gest ? 'Descárguelos con el botón; se verifica el SHA-256 publicado.' : 'Pida a un administrador que los descargue.'}</div>
        ${gest ? `<button class="btn primario" id="b-desc" ${s.descarga.activa ? 'disabled' : ''}>Descargar pesos verificados</button>` : ''}
        <div id="prog" class="${s.descarga.activa ? '' : 'oculto'}"><div class="progreso"><i style="width:0"></i></div><small class="mono" id="prog-t"></small></div>
        ${s.descarga.error ? `<div class="aviso-caja mal">${esc(s.descarga.error)}</div>` : ''}` : ''}
      ${s.perfil === 'tdoc_base' ? '<div class="aviso-caja">Perfil <b>base sin afinar</b>: falta <span class="mono">capa4_rtm_B_ffdn.pth</span> en la carpeta de modelos. Los umbrales son de trabajo y el veredicto es orientativo.</div>' : ''}
      ${s.error_carga ? `<div class="aviso-caja mal">${esc(s.error_carga)}</div>` : ''}
      ${fila('Perfil', s.perfil === 'capa4_afinado' ? 'FFDN afinada RTM (Capa 4)' : s.perfil === 'tdoc_base' ? 'FFDN base TDOC' : 'sin pesos')}
      ${fila('Estado', s.cargado ? 'cargado en memoria' : 'se carga con el primer análisis')}
      ${fila('Versión', esc(s.model_version))}
      ${fila('Calibración', s.calibracion?.temperature != null ? `T ${s.calibracion.temperature} · píxel ${s.calibracion.pixel_threshold}` : '—')}
      ${fila('Umbral documental', s.calibracion?.doc_threshold_fpr5 == null ? '—' : s.umbral_operativo != null
        ? `operativo ${num(s.umbral_operativo, 3)} (calibrado ${num(s.calibracion.doc_threshold_fpr5, 3)}) · FPR estimada ${num(s.umbral_justificacion?.fpr_estimada_pct, 1)} %`
        : `calibrado ${num(s.calibracion.doc_threshold_fpr5, 3)} · FPR ${num(s.umbral_justificacion?.calibrado_fpr_pct, 1)} %`)}
      ${s.umbral_justificacion ? `<p style="font-size:12.5px;color:var(--grafito);margin:4px 0 8px">Según la ${esc(s.umbral_justificacion.fuente)}: ${num(s.umbral_justificacion.fpr_estimada_pct, 1)} % de auténticos a revisión y ${num(s.umbral_justificacion.alterados_senalados_pct, 0)} % de alterados señalados (calibrado: ${num(s.umbral_justificacion.calibrado_fpr_pct, 1)} % / ${num(s.umbral_justificacion.calibrado_alterados_pct, 0)} %). ${esc(s.umbral_justificacion.nota)}</p>` : ''}
      ${(s.entradas_degradadas || []).length ? fila('Entradas degradadas por canal', s.entradas_degradadas.map(e => `${esc(e.origen)}: ${e.degradadas}/${e.total} (${num((e.fraccion_degradadas || 0) * 100, 0)} %) · mensajería ${e.mensajeria}`).join('<br>')) : ''}
      ${fila('Lectura DCT', s.jpegio ? `coeficientes reales (${esc(s.lector_dct || 'jpegio')})` : 'recalculada por bloques')}${fila('Análisis en cola', s.cola)}
      ${s.ocr ? fila('Lectura del comprobante', s.ocr.disponible ? esc(s.ocr.motor) : 'OCR no instalado') : ''}
      ${s.asistente_ia ? fila('Segunda lectura con IA', s.asistente_ia.disponible ? `${esc(s.asistente_ia.modelo)} · lista` : `no disponible · ${esc(s.asistente_ia.motivo)}`) : ''}
    </div></section>
    <section class="hoja"><div class="hoja-cab"><h3>Ficha de rendimiento</h3></div><div class="hoja-cuerpo">
      <p style="margin-top:0;font-weight:600">${esc(f.nombre || '—')}</p><p style="font-size:13px;color:var(--grafito)">${esc(f.entrenamiento || '')}</p>
      ${fila('IoU (validación)', pct(mv.IoU != null ? mv.IoU * 100 : null))}${fila('F1 (validación)', pct(mv.F1 != null ? mv.F1 * 100 : null))}
      ${fila('Recobrado documental a FPR 5 %', pct(mv.recobrado_documental_fpr5 != null ? mv.recobrado_documental_fpr5 * 100 : null))}
      ${ac ? fila('CP-RTM: alterados a revisión', `${ac.alterados_a_revision}/${ac.alterados}`) + fila('CP-RTM: auténticos a revisión', `${ac.autenticos_a_revision}/${ac.autenticos}`) + fila('CP-RTM: región principal acierta', `${ac.region_principal_acierta}/${ac.alterados_con_region}`) : ''}
      ${(f.limitaciones || []).length ? `<ul class="lista-puntos aviso" style="margin-top:10px">${f.limitaciones.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}
    </div></section>
    <section class="hoja"><div class="hoja-cab"><h3>Entorno</h3></div><div class="hoja-cuerpo">
      ${fila('Python', esc(s.entorno.python))}${fila('Plataforma', esc(s.entorno.plataforma))}${fila('Base de datos', esc(s.entorno.base_de_datos))}
    </div></section></div>`;
  const bc = $('#b-cargar');
  if (bc) bc.onclick = async () => { bc.disabled = true; bc.innerHTML = '<span class="cargando"></span> Cargando…'; try { await api('/api/sistema/cargar-modelo', { metodo: 'POST' }); toast('Modelo cargado.'); } catch (e) { toast(e.message, 'error'); } vistaSistema(); };
  const bd = $('#b-desc');
  const seguir = () => { clearInterval(S.timer); S.timer = setInterval(async () => {
    try { const n = await api('/api/sistema'); const x = n.descarga; $('#prog')?.classList.remove('oculto');
      const pr = x.total ? 100 * x.bytes / x.total : 0; const i = $('#prog i'); if (i) i.style.width = pr + '%';
      const t = $('#prog-t'); if (t) t.textContent = `${(x.bytes / 1048576).toFixed(0)} / ${(x.total / 1048576).toFixed(0)} MiB`;
      if (!x.activa) { clearInterval(S.timer); if (x.error) toast(x.error, 'error'); else toast('Pesos descargados y verificados.'); vistaSistema(); } } catch { clearInterval(S.timer); } }, 1000); };
  if (bd) bd.onclick = async () => { bd.disabled = true; try { await api('/api/sistema/descargar-pesos', { metodo: 'POST' }); seguir(); } catch (e) { toast(e.message, 'error'); bd.disabled = false; } };
  if (s.descarga.activa) seguir();
}

// ---------------------------------------------------------------- cuenta · CAPA Transversal
function vistaCuenta() {
  const forzado = S.yo.debe_cambiar_clave;
  const v = forzado ? null : marco('', 'Mi cuenta', esc(S.yo.nombre));
  const html = `<form id="f-c" class="${forzado ? '' : 'hoja hoja-cuerpo'}" style="max-width:420px" novalidate>
    ${forzado ? '<h2>Cambie su contraseña</h2><p class="sub">Está usando una contraseña temporal. Defina una propia para continuar.</p>' : `<p style="margin-top:0">Perfil <b>${esc(S.yo.rol)}</b> · usuario <span class="mono">${esc(S.yo.usuario)}</span></p>`}
    <label class="campo"><span>Contraseña actual</span><input class="entrada" type="password" name="actual" autocomplete="current-password" required></label>
    <label class="campo"><span>Nueva contraseña</span><input class="entrada" type="password" name="nueva" autocomplete="new-password" required minlength="10"><small>Mínimo 10 caracteres, con letras y números.</small></label>
    <label class="campo"><span>Repetir nueva contraseña</span><input class="entrada" type="password" name="rep" autocomplete="new-password" required></label>
    <button class="btn primario ${forzado ? 'ancho' : ''}" type="submit">Guardar contraseña</button>
    ${forzado ? '<button class="btn fantasma ancho" type="button" id="b-salir2" style="margin-top:8px">Salir</button>' : ''}</form>`;
  if (forzado) {
    $('#app').innerHTML = `<div class="acceso" style="grid-template-columns:1fr"><section class="acceso-form">${html}</section></div>`;
    $('#b-salir2').onclick = () => cerrarSesion();
  } else v.innerHTML = html;
  const f = $('#f-c');
  f.onsubmit = async (e) => {
    e.preventDefault();
    if (f.nueva.value !== f.rep.value) { toast('Las contraseñas nuevas no coinciden.', 'error'); return; }
    try {
      const r = await api('/api/auth/cambiar-clave', { metodo: 'POST', cuerpo: { actual: f.actual.value, nueva: f.nueva.value } });
      guardarSesion(r.token, r.usuario); toast('Contraseña actualizada.');
      location.hash = '#/panel'; enrutar();
    } catch (ex) { toast(ex.message, 'error'); }
  };
}

// ---------------------------------------------------------------- enrutador · CAPA 6
async function enrutar() {
  clearInterval(S.timer); liberarUrls();
  if (location.hash.startsWith('#/portal')) { vistaPortal(location.hash.startsWith('#/portal/consulta') ? 'consulta' : 'nuevo'); return; }
  document.title = 'ForenseDOC · Laboratorio de documentos';
  if (!S.token) { vistaIngreso(); return; }
  if (!S.yo) {
    try { S.yo = await api('/api/auth/yo'); } catch { return; }
  }
  const [ruta, qs] = (location.hash.slice(2) || 'panel').split('?');
  const params = Object.fromEntries(new URLSearchParams(qs || ''));
  const [base, id] = ruta.split('/');
  if (S.yo.debe_cambiar_clave) { vistaCuenta(); return; }
  const def = RUTAS.find(r => r.id === base);
  if (def && !permitido(def)) { const primera = RUTAS.find(permitido); location.hash = '#/' + (primera ? primera.id : 'cuenta'); return; }
  switch (base) {
    case 'panel': return vistaPanel();
    case 'nuevo': return vistaNuevo();
    case 'analisis': return vistaAnalisis(+id);
    case 'historial': return vistaHistorial(params);
    case 'reclamos': return vistaReclamos(params);
    case 'reclamo': return puede('reclamos.ver') ? vistaReclamo(+id) : (location.hash = '#/panel');
    case 'usuarios': return vistaUsuarios();
    case 'perfiles': return vistaPerfiles();
    case 'auditoria': return vistaAuditoria(params);
    case 'sistema': return vistaSistema();
    case 'cuenta': return vistaCuenta();
    case 'ingreso': location.hash = '#/panel'; return;
    default: { const primera = RUTAS.find(permitido); location.hash = '#/' + (primera ? primera.id : 'cuenta'); }
  }
}
window.addEventListener('hashchange', enrutar);
enrutar();
})();

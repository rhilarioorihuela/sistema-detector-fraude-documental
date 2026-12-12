# Mapa de capas del código de ForenseDOC

Generado por `scripts/mapa_capas.py` a partir de la marca `CAPA:` que lleva cada archivo en sus primeras líneas. No se edita a mano: tras añadir o mover un archivo, póngale su marca y vuelva a ejecutar el script.

| Capa | Qué hace | Dónde |
|---|---|---|
| 1 · Captura | Foto o escaneo del comprobante (fuera del sistema); instrucciones al usuario | `frontend/js/app.js` (nuevo análisis, portal) |
| 2 · Ingesta | Recibe el archivo, registra su SHA-256 y lo encola | `backend/app/capa2_ingesta/` |
| 3 · Preprocesamiento | JPEG intacto o convertido, hash de lo enviado, revisión de origen | `backend/app/capa3_preproceso/` |
| 4 · Análisis | Siete pasos y cuatro módulos (FFDN), contrato JSON | `capa4/` |
| 5 · Persistencia | Base de datos, archivos y veredicto con model_version | `backend/app/capa5_persistencia/` |
| 6 · Presentación | Revisor, informes, reclamos, interfaz web | `backend/app/capa6_presentacion/`, `routers/`, `frontend/` |
| Transversal | Configuración, usuarios, permisos, auditoría, operación | `backend/app/transversal/`, `config.py`, `scripts/` |

## Capa 1 · Captura

| Archivo | Marca |
|---|---|
| `scripts/demo_reclamos.py` | 1 · Captura (simula clientes que envían comprobantes) |

## Capa 2 · Ingesta

| Archivo | Marca |
|---|---|
| `backend/app/capa2_ingesta/__init__.py` | 2 · Ingesta |
| `backend/app/capa2_ingesta/cola.py` | 2 · Ingesta (cola) · orquesta las capas 3 → 4 → 6 → 5 |
| `backend/app/capa2_ingesta/recepcion.py` | 2 · Ingesta (recepción del archivo) |

## Capa 3 · Preprocesamiento

| Archivo | Marca |
|---|---|
| `backend/app/capa3_preproceso/__init__.py` | 3 · Preprocesamiento |
| `backend/app/capa3_preproceso/origen.py` | 3 · Preprocesamiento (revisión de origen: metadatos) |
| `backend/app/capa3_preproceso/preproceso.py` | 3 · Preprocesamiento (formato, tamaño, hash enviado) |

## Capa 4 · Análisis

| Archivo | Marca |
|---|---|
| `backend/app/capa4_enlace.py` | 4 · Análisis (enlace de la aplicación con el paquete capa4) |
| `capa4/__init__.py` | 4 · Análisis |
| `capa4/api.py` | 4 · Análisis (servicio HTTP del contrato, solo 127.0.0.1) |
| `capa4/config.py` | 4 · Análisis (parámetros fijos, calibrados y por petición) |
| `capa4/contrato.py` | 4 · Análisis (contrato de entrada 3→4 y salida 4→5/6) |
| `capa4/errores.py` | 4 · Análisis (códigos de error del contrato) |
| `capa4/evidencia.py` | 4 · Análisis (extra: figuras de evidencia; no cambia el veredicto) |
| `capa4/inspeccion.py` | 4 · Análisis (extra: niveles internos para el informe) |
| `capa4/modulo1_captura.py` | 4 · Análisis · paso 3 · módulo 1 (captura) |
| `capa4/modulo2_contexto.py` | 4 · Análisis · paso 6 · módulo 2 (contexto) |
| `capa4/modulo3_detector.py` | 4 · Análisis · paso 4 · módulo 3 (red FFDN) |
| `capa4/modulo4_veredicto.py` | 4 · Análisis · paso 7 · módulo 4 (veredicto) |
| `capa4/paso1_entrada.py` | 4 · Análisis · paso 1 (entrada) |
| `capa4/paso2_decodificacion.py` | 4 · Análisis · paso 2 (decodificación) |
| `capa4/paso5_regiones.py` | 4 · Análisis · paso 5 (regiones) |
| `capa4/pipeline.py` | 4 · Análisis (proceso de siete pasos) |
| `tests/capa4/test_contrato.py` | 4 · Análisis (prueba de contrato) |
| `tests/capa4/test_regresion.py` | 4 · Análisis (prueba de regresión) |

## Capa 5 · Persistencia

| Archivo | Marca |
|---|---|
| `backend/app/capa5_persistencia/__init__.py` | 5 · Persistencia |
| `backend/app/capa5_persistencia/almacen.py` | 5 · Persistencia (archivos de cada análisis) |
| `backend/app/capa5_persistencia/db.py` | 5 · Persistencia (conexión a la base) |
| `backend/app/capa5_persistencia/migraciones.py` | 5 · Persistencia (esquema y migraciones) |
| `backend/app/capa5_persistencia/models.py` | 5 · Persistencia (modelo de datos) |
| `backend/app/capa5_persistencia/veredictos.py` | 5 · Persistencia (registro del veredicto) |

## Capa 6 · Presentación

| Archivo | Marca |
|---|---|
| `backend/app/capa6_presentacion/__init__.py` | 6 · Presentación |
| `backend/app/capa6_presentacion/asistente_ia.py` | 6 · Presentación (segunda lectura con Claude; no decide) |
| `backend/app/capa6_presentacion/informe_tecnico.py` | 6 · Presentación (informe de auditoría PDF/HTML) |
| `backend/app/capa6_presentacion/interpretacion.py` | 6 · Presentación (categoría, certeza y recomendaciones) |
| `backend/app/capa6_presentacion/lectura.py` | 6 · Presentación (OCR y cuentas de apoyo al revisor) |
| `backend/app/capa6_presentacion/reclamos.py` | 6 · Presentación (reglas de reclamos de clientes) |
| `backend/app/capa6_presentacion/reportes.py` | 6 · Presentación (informes del reclamo e informe v2.4) |
| `backend/app/capa6_presentacion/revision.py` | 6 · Presentación (resumen para el revisor) |
| `backend/app/capa6_presentacion/templates/_estilo_informe.html` | 6 · Presentación (estilos del informe) |
| `backend/app/capa6_presentacion/templates/_tecnico.html` | 6 · Presentación (secciones 1-7 del informe) |
| `backend/app/capa6_presentacion/templates/informe_tecnico.html` | 6 · Presentación (informe de auditoría HTML) |
| `backend/app/capa6_presentacion/templates/reporte.html` | 6 · Presentación (informe v2.4, histórico) |
| `backend/app/capa6_presentacion/templates/reporte_reclamo.html` | 6 · Presentación (informe del reclamo) |
| `backend/app/capa6_presentacion/vistas.py` | 6 · Presentación (formas comunes de la API) |
| `backend/app/routers/__init__.py` | 6 · Presentación (API) |
| `backend/app/routers/analisis.py` | 6 · Presentación (API de análisis) · también 2 (solicitud) y 5 (consulta) |
| `backend/app/routers/reclamos.py` | 6 · Presentación (API de reclamos) · también 2 (portal y tienda) |
| `frontend/css/app.css` | 6 · Presentación (estilos de la interfaz) |
| `frontend/index.html` | 6 · Presentación (interfaz web) |
| `frontend/js/app.js` | 6 · Presentación (interfaz) · también 1 (instrucciones de captura) y 2 (subida) |

## Transversal

| Archivo | Marca |
|---|---|
| `backend/__init__.py` | Transversal · paquete del servidor web |
| `backend/app/__init__.py` | Transversal · aplicación web que compone las capas 2, 3, 5 y 6 |
| `backend/app/config.py` | Transversal · configuración común a todas las capas |
| `backend/app/main.py` | Transversal · composición de las capas en el servidor |
| `backend/app/routers/auth.py` | Transversal · autenticación (API) |
| `backend/app/routers/sistema.py` | Transversal · auditoría y estado del sistema (API) |
| `backend/app/routers/usuarios.py` | Transversal · usuarios, perfiles y permisos (API) |
| `backend/app/transversal/__init__.py` | Transversal |
| `backend/app/transversal/deps.py` | Transversal · permisos y auditoría de la API |
| `backend/app/transversal/security.py` | Transversal · contraseñas y tokens |
| `backend/app/transversal/seed.py` | Transversal · permisos, perfiles y administrador inicial |
| `scripts/entrypoint.sh` | Transversal · operación (Docker) |
| `scripts/iniciar_windows.ps1` | Transversal · operación (arranque en Windows) |
| `scripts/instalar_windows.ps1` | Transversal · operación (instalación en Windows) |
| `scripts/mapa_capas.py` | Transversal · documentación (genera docs/CAPAS.md a partir de las marcas CAPA del código) |
| `tests/test_capas.py` | Transversal · prueba de que todo archivo fuente declara su capa |
| `tests/test_sistema.py` | Transversal · pruebas del sistema (capas 2, 3, 5 y 6 con la Capa 4 simulada) |

## Tramos marcados dentro de los archivos

Los archivos que atraviesan varias capas llevan un comentario `CAPA n · …` en cada tramo.

| Archivo:línea | Capa | Tramo |
|---|---|---|
| `backend/app/capa2_ingesta/cola.py:63` | 3 · Preprocesamiento | JPEG intacto o convertido, hash de lo enviado y revisión de origen |
| `backend/app/capa2_ingesta/cola.py:68` | 4 · Análisis | pasos 1-7 (exige el SHA-256 enviado) |
| `backend/app/capa2_ingesta/cola.py:74` | 6 · Presentación | apoyo al revisor (no cambia el veredicto del modelo) |
| `backend/app/capa2_ingesta/cola.py:77` | 5 · Persistencia | JSON completo, figuras y veredicto |
| `backend/app/routers/analisis.py:45` | 2 · Ingesta | opciones de la subida |
| `backend/app/routers/analisis.py:51` | 2 · Ingesta | recibe el archivo y lo encola (luego 3 → 4 → 6 → 5 en la cola) |
| `backend/app/routers/analisis.py:68` | 5 · Persistencia → 6 · Presentación | historial |
| `backend/app/routers/analisis.py:98` | 5 · Persistencia → 6 · Presentación | expediente (+ revisión de origen de la Capa 3) |
| `backend/app/routers/analisis.py:139` | 6 · Presentación | segunda lectura con Claude |
| `backend/app/routers/analisis.py:153` | 5 · Persistencia | figuras de evidencia |
| `backend/app/routers/analisis.py:172` | 6 · Presentación | decisión humana (se guarda en la Capa 5) |
| `backend/app/routers/analisis.py:194` | 6 · Presentación | informe de auditoría PDF/HTML |
| `backend/app/routers/analisis.py:214` | 5 · Persistencia | eliminación |
| `backend/app/routers/analisis.py:229` | 6 · Presentación | panel |
| `backend/app/routers/reclamos.py:142` | 2 · Ingesta | portal público de clientes |
| `backend/app/routers/reclamos.py:149` | 2 · Ingesta | el cliente envía su comprobante (portal público) |
| `backend/app/routers/reclamos.py:174` | 6 · Presentación | el cliente consulta su reclamo |
| `backend/app/routers/reclamos.py:189` | 2 · Ingesta | opciones del registro en tienda |
| `backend/app/routers/reclamos.py:196` | 2 · Ingesta | registro en tienda |
| `backend/app/routers/reclamos.py:207` | 6 · Presentación | bandeja |
| `backend/app/routers/reclamos.py:253` | 6 · Presentación | atención del reclamo |
| `backend/app/routers/reclamos.py:289` | 6 · Presentación | segunda lectura con Claude |
| `backend/app/routers/reclamos.py:302` | 5 · Persistencia | imágenes del reclamo |
| `backend/app/routers/reclamos.py:322` | 6 · Presentación | dictamen y resolución (se guarda en la Capa 5) |
| `backend/app/routers/reclamos.py:360` | 6 · Presentación | informe del reclamo |
| `backend/app/routers/reclamos.py:380` | 6 · Presentación | resumen de la bandeja |
| `frontend/js/app.js:6` | Transversal |  |
| `frontend/js/app.js:146` | Transversal (autenticación) |  |
| `frontend/js/app.js:208` | 6 |  |
| `frontend/js/app.js:262` | 6 |  |
| `frontend/js/app.js:316` | 1 (instrucciones de captura) y 2 (subida) |  |
| `frontend/js/app.js:400` | 3 (mostrada en la 6) |  |
| `frontend/js/app.js:422` | 6 (veredicto de la Capa 4) |  |
| `frontend/js/app.js:558` | 6 |  |
| `frontend/js/app.js:594` | 6 |  |
| `frontend/js/app.js:674` | 6 |  |
| `frontend/js/app.js:805` | 6 |  |
| `frontend/js/app.js:899` | 6 |  |
| `frontend/js/app.js:1047` | 1 y 2 (el cliente envía su comprobante) |  |
| `frontend/js/app.js:1110` | Transversal |  |
| `frontend/js/app.js:1158` | Transversal |  |
| `frontend/js/app.js:1202` | Transversal |  |
| `frontend/js/app.js:1227` | Transversal (estado de la Capa 4) |  |
| `frontend/js/app.js:1283` | Transversal |  |
| `frontend/js/app.js:1310` | 6 |  |

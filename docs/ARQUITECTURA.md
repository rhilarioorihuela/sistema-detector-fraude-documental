# ForenseDOC 2.4 · Arquitectura y trazabilidad con lo planeado

Este documento relaciona lo que se planeó con lo que hay hoy en el producto. Lo planeado está en los documentos del proyecto (carpeta *Artefacto_Fraude*). Para cada elemento se indica en qué archivo está y si se cumple, se adaptó o sigue pendiente.

| Documento de referencia | Qué aporta aquí |
|---|---|
| *Capa 4 como proceso · especificación operativa v1* | Los 7 pasos, los parámetros y sus clases, el empaquetado y las pruebas |
| *Capa 4 — arquitectura e interfaces para integración* | Contratos de entrada y salida, endpoints, despliegue y reglas para la integración |
| *Informe técnico integral* | Las seis capas, el esquema elegido (B + D-rescore) y lo que se descartó |
| *Localización de alteraciones… (artículo)* | Los cuatro módulos de la Capa 4 y la evidencia experimental |
| *Comparación de los seis casos* | Las fases de la estrategia y lo que queda abierto (H1–H3, conjunto propio) |
| *Las tecnologías del proyecto…* | Lenguaje para no especialistas (se usa en la interfaz y en los informes) |

Estados: **Cumple** (como dice el documento) · **Adaptado** (cumple el propósito con otro medio; se explica por qué) · **Pendiente** · **Fuera de alcance** (el documento lo excluye de la v1).

---

## 1. Las seis capas del sistema

Según el *Informe técnico integral* (§3), el sistema tiene seis capas: captura, ingesta, preprocesamiento, análisis, persistencia y presentación. El código está ordenado igual:

```
capa4/                          Capa 4 · núcleo de análisis (paquete independiente: sin base de datos ni web)
backend/app/
  capa2_ingesta/                Capa 2 · recepción de archivos, cola y su consumidor
  capa3_preproceso/             Capa 3 · formato y tamaño, declarados en `preproceso`
  capa4_enlace.py               enlace con la Capa 4 (una instancia por proceso, descarga de pesos)
  capa5_persistencia/           Capa 5 · base de datos, almacén de archivos, veredicto con model_version
  capa6_presentacion/           Capa 6 · interpretación, ayuda al revisor, informes, reclamos, IA de apoyo
  routers/                      API HTTP de la Capa 6 (delgada: valida, autoriza y delega)
  transversal/                  usuarios, permisos, contraseñas, tokens y auditoría
  main.py                       compone las capas en una aplicación
frontend/                       Capa 6 · interfaz del revisor y del portal de clientes
```

| Capa | Qué dice el plan | Dónde está | Estado |
|---|---|---|---|
| 1 · Captura | Foto o escaneo del comprobante | Fuera del sistema (teléfono, escáner). El portal y la interfaz piden «de frente, completa, sin filtros». | Cumple |
| 2 · Ingesta | Recibir documentos y, si llegan en lote, una cola con un consumidor que llama a `Capa4.analizar` | `capa2_ingesta/recepcion.py` (extensión, tamaño, SHA-256 del original, alta del análisis) y `capa2_ingesta/cola.py` (cola en memoria, un hilo consumidor, reencolado al reiniciar) | Cumple |
| 3 · Preprocesamiento | Convertir PNG o PDF a JPEG calidad 95, sin re-escalar salvo que sea necesario, y declarar lo hecho | `capa3_preproceso/preproceso.py`: PNG, BMP, WebP y TIFF pasan a JPEG 95; una imagen de más de 4 000 px se reduce y queda registrado; todo queda en `preproceso` | Adaptado: **PDF no se acepta** (hay que subir una imagen). No recorta ni endereza. |
| 4 · Análisis | Servicio sin estado de 7 pasos y 4 módulos, con contrato JSON | `capa4/` (sección 2) | Cumple |
| 5 · Persistencia | Guardar el JSON **completo** con `model_version`, y la máscara PNG | `capa5_persistencia/veredictos.py` (JSON completo, columnas de búsqueda, `model_version`) y `almacen.py` (`resultado.json`, `evidencia/mascara.png`, original y figuras) | Cumple |
| 6 · Presentación | Mostrar `decision`, `doc_score`, `regions` y `capture` al revisor; ERROR es «no analizable»; la decisión final es humana | `capa6_presentacion/` y `frontend/`: categorías, certeza, zonas con lupa, resumen para el revisor, validación por otra persona, informes HTML/PDF, reclamos | Cumple |

---

## 2. Capa 4 · los siete pasos

El orden es fijo y la única rama es la de error. Cada paso está en su propio archivo:

| Paso | Plan (*especificación operativa* §4) | Archivo · función | Parámetros | Error → acción | Estado |
|---|---|---|---|---|---|
| 1 Entrada | validar bytes, recalcular SHA-256; máx. 25 MB y 4 000 px | `paso1_entrada.py · validar_entrada` | 25 MB, 4 000 px, **mínimo 321 px** | formato, tamaño o SHA distinto → `ERROR_ENTRADA` | Cumple (+ mínimo medido) |
| 2 Decodificar | RGB, DCT (\|coef\| hasta 20), QT 8×8 | `paso2_decodificacion.py · decodificar` | jpegio, o jpeglib en Windows; sin ninguno, DCT recalculada y marcada como aproximada | JPEG ilegible → `ERROR_ENTRADA` | Cumple |
| 3 Módulo 1 | nitidez, ruido, escala, calidad; solo la nitidez decide `captura_degradada` | `modulo1_captura.py · caracterizar` | `sharpness_min` 150; ruido desactivado | nunca falla | Cumple |
| 4 Módulo 3 | FFDN afinada, ventanas de 512 px con solape 64, temperatura | `modulo3_detector.py · inferir` | 512 / 64 / 768; T = 0,9 | sin memoria → reintento con 384; segundo fallo → `ERROR_MODELO` | Cumple |
| 5 Regiones | máscara con el umbral de píxel; componentes ≥ 16 px | `paso5_regiones.py · region_verdict` | `pixel_threshold` 0,65 | sin regiones → doc_score 0 | Cumple |
| 6 Módulo 2 | contexto tardío, rescore α = 0,5; la máscara no cambia | `modulo2_contexto.py · aplicar_contexto` | α en [0,3; 0,7], k = 12, modos rescore / filter / none | sin texto → ctx = 0 | Cumple |
| 7 Módulo 4 | doc_score = máximo de la **red** (sin mezclar); umbral FPR 5 %; `final_decision` HUMANA | `modulo4_veredicto.py · veredicto` | `doc_threshold_fpr5` 0,895 | nunca falla | Cumple |

`pipeline.py` (clase `Capa4`) los ejecuta en orden.

* La entrada se valida **antes** de cargar la red, así que un archivo inválido no ocupa la GPU.
* Cada petición deja una línea de registro con `doc_id`, `sha256`, `model_version`, `decision`, `doc_score` y `tiempo_ms`. Los errores también la dejan, con su código.

**Relleno.** El plan dice «relleno a múltiplos de 64». La imagen se rellena a múltiplos de 32 (abajo y a la derecha) y la FFDN la completa a 64 por dentro. El resultado es el mismo y la rejilla 8×8 no se mueve.

**Tamaño mínimo.** Medido en la RTX 5060: con 320 px o menos de ancho o de alto, la FPN de la red falla. Por eso el paso 1 rechaza esas imágenes con un mensaje claro, en vez de dejar que la red falle con `AssertionError`.

---

## 3. Contratos y endpoints

| Plan | Producto | Estado |
|---|---|---|
| `POST /analizar` con `doc_id`, `image_jpeg_b64`, `sha256_original`, `opciones`, `devolver_mascara` | `capa4/api.py` (servicio independiente: `uvicorn capa4.api:app --port 8000`) y `capa4/contrato.py` (`leer_peticion`, `salida_contrato`, `salida_error`) | Cumple |
| Salida con el mismo esquema en éxito y en error: `decision: ERROR` y `error.codigo` ERROR_ENTRADA / ERROR_MODELO | `contrato.salida_error`. El servicio responde 422 para errores de entrada y 500 para errores del modelo. | Cumple |
| `GET /salud` → {ok, device} | `capa4/api.py`. En la aplicación, `GET /api/salud` → {ok, version}. | Cumple |
| `GET /version` → model_version y calibración | `capa4/api.py` y `GET /api/sistema/capa4/version` (con permiso `sistema.ver`) | Cumple |
| Opciones de la Capa 6: `modo_contexto`, `alpha` en [0,3; 0,7], `fpr_objetivo`; las demás se ignoran | `config.opciones_validas`, `config.umbral_aplicado`. Un FPR sin umbral calibrado (hoy 0,03) usa el de 5 % y se registra un aviso. Se agregó `umbral_documental` (umbral operativo entre 0,50 y 0,99), que ForenseDOC fija en 0,849. | Cumple, con una extensión |

**Cómo llama ForenseDOC a la Capa 4.** Dentro de su propio proceso, desde el consumidor de la cola: `Capa4.analizar(jpeg, doc_id, preproceso, mascara)`. El resultado interno contiene todo el contrato y además los extras del producto: `preproceso`, tiempos por paso, geometría, métricas con máscara y figuras. `salida_contrato` lo proyecta exactamente al esquema publicado (lo verifica una prueba).

El servicio HTTP independiente sirve para integrar la Capa 4 con otros sistemas, como el del equipo. Si se arranca, carga una segunda copia de la red (unos 2,5 GB de GPU). No tiene autenticación, así que debe escuchar solo en `127.0.0.1`.

---

## 4. Parámetros: las tres clases

| Clase | Dónde | Regla del plan | Estado |
|---|---|---|---|
| Fijos | `capa4/config.py · Config`: ventana, solape, lado máximo, área mínima, k_context, máximo de regiones, límites de entrada | nadie los cambia sin re-validar | Cumple |
| Calibrados | `modelos/calibracion_capa4.json`: temperature, pixel_threshold, doc_threshold_fpr5 / fpr3, módulo 1 | nunca se editan a mano; viajan con el checkpoint y cambian `model_version` | Cumple. Si `checkpoint_sha256` está relleno, la red no carga con otro checkpoint. |
| Configurables por petición | `config.opciones_validas` | solo modo_contexto, alpha y fpr_objetivo | Cumple |

**Adaptado.** El plan pone los fijos en un `config.yaml` (variable `CAPA4_CONFIG`). Aquí son constantes con nombre en `config.py`: no hay un archivo que alguien pueda editar sin re-validar. El servicio independiente sí lee `CAPA4_MODELOS` y `CAPA4_DEVICE`.

---

## 5. Pruebas

| Prueba del plan | En el producto | Estado |
|---|---|---|
| **Regresión:** 5 documentos con JSON de referencia; doc_score ±0,01, regiones con IoU > 0,9, misma decisión | `tests/capa4/test_regresion.py` con `tests/capa4/regresion/referencia.json`: 3 alteradas y 2 auténticas de `demo/boletas` | Adaptado. La referencia se generó el 10-dic con el código v2.3, antes de reorganizar, y la v2.4 la reproduce. Prueba que el producto no cambió al reorganizarse; **no** prueba que reproduzca los cuadernos de RTM, porque esas imágenes no están en la laptop. |
| **Contrato:** entradas inválidas → ERROR con el código correcto; salida válida conforme al esquema | `tests/capa4/test_contrato.py`: no-JPEG, PNG, SHA distinto, vacío, base64 inválido, imagen pequeña, sin pesos; opciones acotadas; esquema exacto de una salida real | Cumple |
| **Sistema completo** (no está en el plan) | `tests/test_sistema.py`: login, permisos, análisis con máscara, validación por otra persona, reclamos, informes, lectura con IA simulada (nunca llama a la API real) | Extra |
| **Aceptación** sobre CP-RTM (336 comprobantes) | no automatizada aquí | Pendiente (sección 7) |
| **Rendimiento:** p95 < 5 s en GPU | no automatizada. Cada análisis guarda sus tiempos por paso en el JSON. | Pendiente |
| **Robustez:** captura_degradada en ≥ 90 % de las fotos degradadas | no automatizada | Pendiente |

```powershell
.venv\Scripts\python -m pytest -q
```

Sin los pesos del modelo, la regresión y la prueba de esquema real se omiten y las demás corren igual.

---

## 6. Reglas para la integración (*arquitectura e interfaces*, última sección)

| Regla | Cómo se cumple |
|---|---|
| La Capa 3 envía JPEG sin re-escalar y declara lo que hizo | Solo se re-escala por encima de 4 000 px. `preproceso` (formato, conversión, factor de escala) viaja con el veredicto y la interpretación lo convierte en «consideraciones». |
| La Capa 5 guarda el JSON completo y la máscara; sin `model_version` no hay auditoría | `veredictos.registrar` y `almacen.guardar_resultado`. `model_version` va en la columna y en el JSON. |
| La Capa 6 trata ERROR como «no analizable» y SIN_EVIDENCIA nunca como «auténtico» | Estado `ERROR` con su mensaje; en reclamos solo permite «Falta información». Términos: «Sin evidencia de alteración», nunca «auténtico». |
| Nadie edita `calibracion.json` a mano ni mezcla checkpoint y calibración | El sistema solo lo lee, nunca lo escribe. Si `checkpoint_sha256` está relleno, se comprueba antes de cargar la red. |
| Un cambio de red o de calibración es una nueva `model_version` | `config.model_version` la construye con la etiqueta, el modo, α y la fecha de calibración. |

---

## 7. Pendientes del plan, con su dueño

| Pendiente | Dueño | Situación en el producto |
|---|---|---|
| Rellenar `checkpoint_sha256` en `calibracion_capa4.json` | Equipo Capa 4 | Sigue en `null`. El hash del `.pth` instalado está calculado (`229e5213…f8ffff`), pero no se escribe a mano: debe venir del cuaderno de calibración. |
| Reproducir la aceptación con el paquete final en el entorno de integración | Integración | Falta el conjunto CP-RTM en la laptop. |
| Calibrar `doc_threshold_fpr5` y `fpr3` con auténticos propios (CP-20 / CP-240) y reactivar el criterio de ruido | Equipo Capa 4 | Sigue con los umbrales de RTM. La interfaz los presenta como provisionales. |
| Decidir el umbral operativo | Capa 6 / equipo | **Decidido el 10-dic-2026: 0,849** (el calibrado 0,895 se consideró muy elevado). Se aplica como opción `umbral_documental` de la Capa 6 (`FORENSEDOC_UMBRAL_DOCUMENTAL`; vacío vuelve al calibrado), sin editar `calibracion_capa4.json`. Cada resultado guarda `doc_threshold_aplicado` = 0,849, `doc_threshold_fpr5` = 0,895 y `umbral_origen` = operativo. Según la aceptación sobre CP-RTM, con un umbral cercano a 0,85 pasan a revisión cerca del 39 % de los alterados y el 4,8 % de los auténticos. Los análisis anteriores conservan el umbral con que se decidieron. |
| Cola de entrada para lotes | Integración | Cumple: cola en memoria con un consumidor. Para varios servidores haría falta una cola externa. |

**Fuera del alcance de la Capa 4 v1** según el plan: OCR y regiones por palabra, ensamble con ASC-Former, fusión temprana y entrenamiento en producción. En el producto:

* **OCR (RapidOCR) y lectura con Claude** están en la **Capa 6** como *ayuda al revisor*, no en la Capa 4. No cambian `doc_score` ni `decision`. La Capa 4 sigue cumpliendo «no lee texto».
* **Regiones por palabra** (fase 4, hipótesis H2) siguen abiertas. Cuando lleguen, cambia por dentro el paso 6 (`modulo2_contexto.py`), no el contrato.
* **Ensamble con ASC-Former:** basta otro adaptador en `modulo3_detector.py` con la misma firma `forward(img, dct, qtb)` y su propia calibración.

---

## 8. Lo que el producto agrega al plan (todo en la Capa 6 o transversal)

* **Usuarios y permisos.** Perfiles, 13 permisos, contraseñas PBKDF2 con 600 000 iteraciones, tokens con vencimiento y bloqueo tras intentos fallidos.
* **Auditoría.** Bitácora de cada solicitud, validación, descarga y lectura con IA.
* **Validación humana firmada.** Debe hacerla una persona distinta de quien pidió el análisis.
* **Interpretación** (`interpretacion.py`). Categorías, certeza (F1/IoU medidos con la máscara o estimados con la validación del modelo) y recomendaciones.
* **Ayuda al revisor** (`revision.py`). Resumen, qué dato cae bajo cada zona, avisos de captura y pasos de auditoría técnica.
* **Lectura del comprobante** (`lectura.py`) y **segunda lectura con Claude** (`asistente_ia.py`). Se lanza sola si el OCR falla. Solo sale la imagen de la boleta, nunca los datos del cliente.
* **Reclamos de clientes** (`reclamos.py` + router). Portal público, bandeja priorizada, respuesta simulada e informe.

---

## 9. Buenas prácticas aplicadas en la v2.4

* **Una responsabilidad por módulo y dependencias explícitas.**
  * Las Capas 3 y 4 no dependen de nada del sistema.
  * La Capa 5 no depende de la presentación.
  * La Capa 6 lee de la Capa 5.
  * El único lugar que recorre las capas en orden es el consumidor de la cola (`capa2_ingesta/cola.py`).
  * Los routers no se importan entre sí: los catálogos de reclamos y la recepción de archivos pasaron a sus capas.
* **La Capa 4 es independiente.** No importa nada de `backend/`, así que se prueba sola y se puede llevar a otro sistema.
* **Errores con código del contrato** (`capa4/errores.py`) en lugar de `AssertionError` o `RuntimeError` genéricos. El usuario ve un mensaje claro.
* **Registro por petición** (pipeline) y **versión única** (`backend/app/__init__.py · __version__`), que se muestra en `/api/salud` y en la documentación de la API.
* **Código oficial de la red intacto** en `capa4/vendor/`, verificado por SHA-256 al cargar y excluido del linter.
* **Herramientas.** `pyproject.toml` (pytest y ruff), `requirements-dev.txt` y `ruff check .` sin hallazgos.
* **Respaldo previo** del código v2.3 en `C:\Claude_carpeta\ForenseDOC_respaldo_v2.3_2026-12-10.zip`.

Recomendaciones que quedan:

* poner el proyecto bajo control de versiones (git); hoy no lo está;
* dividir `frontend/js/app.js` (unas 1 260 líneas) en módulos por pantalla;
* pasar las migraciones a Alembic cuando se use PostgreSQL en producción;
* automatizar las pruebas de aceptación, rendimiento y robustez cuando estén CP-RTM o CP-20.

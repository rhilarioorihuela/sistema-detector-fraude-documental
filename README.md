# ForenseDOC 2.4 · Sistema de detección de alteraciones en documentos

ForenseDOC localiza alteraciones en imágenes de comprobantes y documentos financieros. Usa la red **FFDN** con el código oficial de TDOC y el proceso de siete pasos de la **Capa 4**. El sistema está pensado para trabajo en equipo: tiene login, perfiles y permisos, historial, reportes HTML/PDF y validación humana obligatoria.

El código sigue las seis capas del proyecto: captura, ingesta, preprocesamiento, análisis, persistencia y presentación. **[docs/ARQUITECTURA.md](docs/ARQUITECTURA.md)** relaciona cada elemento de los documentos de diseño (especificación operativa v1, arquitectura e interfaces, informe técnico) con el archivo que lo implementa, e indica qué está cumplido, adaptado o pendiente. **[docs/CAPAS.md](docs/CAPAS.md)** dice a qué capa pertenece cada archivo: todos llevan en su primera línea la marca `CAPA: …`, y los que cruzan varias capas marcan cada tramo con `CAPA n · …`.

> Una región señalada es sospechosa y merece revisión; no prueba que haya fraude. Las puntuaciones no son probabilidades de fraude. La decisión final siempre la toma una persona.

---

## 1. Por qué no funcionaba la versión CUDA 12.6 en esta laptop

| | Esta laptop |
|---|---|
| GPU | NVIDIA GeForce RTX 5060 Laptop, 8 GB (arquitectura Blackwell, **sm_120**) |
| Driver | 582.05 (CUDA 13.0) |
| CPU / RAM | Intel i9-14900HX / 32 GB |

La GPU usa la arquitectura sm_120. PyTorch compilado con **cu126** no trae kernels para ella: con esa versión la GPU no se usa o falla con `no kernel image is available`. Esta versión instala **torch 2.7.1 + cu128**, que sí es compatible y sigue funcionando con GPU anteriores (sm_50 a sm_90). Al arrancar, el sistema revisa qué GPU hay y qué arquitecturas trae PyTorch, y ejecuta una prueba real de kernel. Si algo no es compatible, usa la CPU y lo explica en **Sistema y modelo**.

## 2. Errores corregidos respecto del proyecto Streamlit

1. **Rejilla JPEG desalineada.** El relleno se hacía centrado, `(768-w)//2`, y la última ventana se ubicaba en `W-768`, que no es múltiplo de 8. Las dos cosas desplazaban la rejilla 8×8 que la FFDN usa para leer la compresión. Ahora el relleno va solo a la derecha y abajo, y todas las ventanas empiezan en múltiplos de 8 (hay un `assert` que lo garantiza).
2. **DCT.** Se leen los coeficientes reales del flujo JPEG (con `jpegio` si está disponible) y su tabla de cuantización real. Los archivos PNG o WebP se convierten a JPEG 95 y la conversión queda registrada como consideración.
3. **Modelo y umbrales.** El sistema aplica el perfil de la Capa 4: temperatura, umbral de píxel, umbral documental a FPR 5 %, módulo de captura y contexto tardío (rescore α = 0,5). El `doc_score` no se mezcla con el contexto.
4. **Memoria de GPU.** Si la GPU se queda sin memoria, el análisis se repite con ventanas de 384 px.
5. **Rendimiento de la interfaz.** Se eliminaron el mensaje exclusivo de Colab, la API obsoleta de Streamlit y el recálculo de ZIP/HTML en cada interacción. La interfaz ahora es una aplicación web.

## 3. Módulos

| Módulo | Qué hace | Permiso |
|---|---|---|
| Ingreso | Login con token, bloqueo tras 5 intentos fallidos (15 min) y cambio obligatorio de la contraseña temporal | — |
| Panel | Indicadores, cola de validación y actividad de 14 días | `panel.ver` |
| Nuevo análisis | Carga del documento y, opcionalmente, de la máscara de referencia para medir IoU/F1 | `analisis.crear` |
| Resultado | Término, certeza, recomendaciones, evidencia visual y regiones | `analisis.ver_*` |
| Validación humana | Dictamen firmado por un usuario distinto del que solicitó el análisis | `analisis.validar` |
| Historial | Búsqueda por código, archivo, caso o SHA-256, con filtros y paginación | `analisis.ver_*` |
| Reportes | HTML autocontenido y PDF | `reportes.descargar` |
| Usuarios | Alta, edición, activar/desactivar, restablecer contraseña | `usuarios.*` |
| Perfiles y permisos | Matriz editable de 13 permisos y perfiles personalizados | `roles.gestionar` |
| Auditoría | Bitácora de accesos, análisis, validaciones y descargas | `auditoria.ver` |
| Sistema | GPU, modelo, calibración, descarga verificada de pesos | `sistema.*` |
| Reclamos de clientes | Bandeja priorizada, registro de reclamos, atención con dictamen y respuesta, informe HTML/PDF | `reclamos.*` |
| Portal de clientes | Página pública (`/#/portal`): presentar un reclamo con la foto del comprobante y consultar su estado | — |

Perfiles iniciales: **Administrador**, **Analista forense**, **Revisor**, **Auditor** y **Atención al cliente**.

### Reclamos de clientes (caso de uso, v2.1)

Integra la lógica de tickets del sistema del equipo (`sistema-computacion-artificial`): un cliente reclama con la foto de su boleta y la empresa verifica la boleta antes de responder.

1. **Llega el reclamo.** El cliente lo presenta en el portal público, o un usuario de *Atención al cliente* lo registra si llegó por tienda, correo o WhatsApp. Recibe un código `TK-AAAA-NNNNN` y un plazo de atención (15 días; `FORENSEDOC_PLAZO_RECLAMO_DIAS`).
2. **Se verifica el comprobante** automáticamente:
   * modelo FFDN en GPU (regiones, puntuación, certeza con F1 e IoU);
   * lectura del texto (OCR, RapidOCR en CPU): RUC, serie, fecha, productos, op. gravada, IGV y total;
   * cuentas: si los productos suman el total, si gravada + IGV = total y si el IGV es el 18 %;
   * consulta al emisor **simulada** contra `demo/registro_emisor.json` (en producción sería la consulta de validez de SUNAT);
   * qué dato hay bajo cada región («el TOTAL (261.33)») y vistas de nivel de error (ELA) y ruido local.
3. **La bandeja prioriza:** primero los vencidos, luego los que tienen indicios del modelo o cuentas que no cuadran.
4. **Un revisor atiende:** dictamina el comprobante (validación humana, por alguien distinto de quien lo registró), decide si el reclamo *procede*, *no procede* o *falta información* (se sugiere según el dictamen) y responde con una plantilla editable. La respuesta queda como **correo simulado**: se registra y no se envía.
5. **Informe del reclamo** en HTML y PDF: datos del cliente, verificación, lectura, dictamen, resolución, correo y trazabilidad. El cliente consulta el estado en el portal con su código y su correo.

Reclamos de demostración (boletas sintéticas del equipo, clientes con correos `@example.com`):

```powershell
.venv\Scripts\python.exe scripts\demo_reclamos.py --url http://127.0.0.1:8090 -n 12
```

El portal limita los envíos por conexión (6 cada 10 min), salvo desde el propio equipo. Se desactiva con `FORENSEDOC_PORTAL=0`, y el OCR con `FORENSEDOC_OCR=0`. Si se publica el portal por un túnel, cualquiera con el enlace puede enviar reclamos.

**Instalar el OCR:** `rapidocr_onnxruntime` pide `opencv-python`, que choca con `opencv-python-headless`. Por eso se instala sin dependencias (las demás ya están en `requirements.txt`):

```powershell
.venv\Scripts\python.exe -m pip install --no-deps rapidocr_onnxruntime==1.4.4
```

### Ayuda al revisor (v2.2)

Trae la lógica de revisión del sistema del equipo. El revisor ve, en el reclamo y en el expediente:

* **Resumen para el revisor:** un párrafo que dice qué dato cae bajo cada zona («el TOTAL (261.33)»), qué zonas son débiles (no llegan solas al umbral), si una zona cae sobre papel en blanco, y qué cuentas o consultas cuadran (✓) o no (✗). Indica qué mirar; no decide.
* **Avisos de captura:** compresión fuerte (WhatsApp), foto borrosa o reescalada, que suben las falsas alarmas.
* **Zonas con lupa:** al pulsar una zona se amplía ese recorte de la boleta.
* **Tabla de productos** leída por OCR, con op. gravada, IGV y total.
* **Auditoría técnica paso a paso:** entrada, captura, red FFDN, regiones, veredicto, lectura, IA y dictamen, con tiempos.
* **Siguiente ticket pendiente:** después de responder, el botón lleva al siguiente de la cola (vencidos primero, luego prioridad).
* Los informes HTML y PDF incluyen el resumen, las zonas, los productos, la segunda lectura (si se pidió) y la auditoría.

**Lectura con Claude (v2.3).** Claude lee la boleta en la foto y hace cuatro cosas:

* transcribe RUC, serie, fecha, productos, op. gravada, IGV y total;
* compara esos datos con lo que leyó el OCR;
* dice qué dato hay bajo cada zona marcada («el TOTAL (261.33)») y qué ve en ella;
* indica qué debe comprobar el revisor.

Es una nota de apoyo: el dictamen sigue siendo humano.

* **Automática cuando el OCR falla.** Al terminar el análisis, si el OCR no leyó RUC, serie, fecha, total o productos, el sistema pide la lectura a Claude sin esperar a nadie.
  * Lo que el OCR no leyó se completa con la lectura de Claude, marcado **IA** en pantalla e informes. Los datos del OCR no se reemplazan.
  * Con esos datos se rehacen las cuentas y la consulta al emisor, y el resumen para el revisor dice qué vino de Claude.
  * La pantalla se actualiza sola cuando Claude termina (20–60 s).
* **Con el botón:** el revisor puede pedirla (o repetirla) en cualquier comprobante.
* **Qué se envía a Anthropic:** la foto de la boleta y la imagen con las zonas, más los datos técnicos (puntuaciones, zonas, campos y productos leídos, cuentas). No se envían el nombre, el correo, el documento ni el motivo del cliente.
* **Bitácora y costo:** cada lectura queda registrada como `ASISTENTE_IA_AUTOMATICO` (con los datos que faltaban) o `ASISTENTE_IA_SOLICITADO`. Cuesta tokens de la cuenta de Anthropic: unos 3–5 mil de entrada y 2 mil de salida, alrededor de US$ 0.05 por boleta con Claude Opus 5.5.
* **Límite:** en fotos muy borrosas Claude deja vacío lo que no distingue, pero puede saltarse una línea o equivocarse en una cantidad. Los datos IA son sugerencias y se confirman en la imagen.
* Si Claude rechaza la solicitud, se reintenta con el modelo de respaldo que asigna Anthropic (`fallbacks: "default"`).
* **Para activarla**, el administrador del equipo inicia sesión una vez y reinicia el servidor:

```powershell
ant auth login
```

También se puede definir la variable `ANTHROPIC_API_KEY` en lugar de usar `ant auth login`. Sin credenciales, el panel muestra «No disponible» y el resto del sistema funciona igual.

Variables de entorno:

* `FORENSEDOC_ASISTENTE_IA=0` desactiva la lectura con Claude.
* `FORENSEDOC_ASISTENTE_AUTO=0` deja solo el botón: no se lanza sola cuando el OCR falla.
* `FORENSEDOC_ASISTENTE_MODELO` define el modelo (por defecto `claude-opus-5-5`).
* `FORENSEDOC_ASISTENTE_ESFUERZO` define el esfuerzo (por defecto `medium`).

### Términos del resultado

| Término | Cuándo se usa |
|---|---|
| **Indicios de fraude documental** | `doc_score` ≥ umbral documental calibrado (FPR 5 %) |
| **Cambios sospechosos por revisar** | Hay regiones sobre el umbral de píxel, pero por debajo del umbral documental |
| **Sin hallazgos concluyentes · con consideraciones** | No hay regiones, pero la captura está degradada, se reescaló o tiene compresión fuerte |
| **Sin evidencia de alteración** | No hay regiones y la captura es adecuada |

### Certeza (IoU y F1)

* **Con máscara de referencia:** IoU, F1, precisión y recall se miden en esa imagen. La certeza es el F1 medido.
* **Sin máscara:** la certeza es una estimación con el F1 e IoU de validación del modelo (afinado: F1 36,3 %, IoU 18,5 %). La interfaz y el reporte indican siempre cuál de los dos casos aplica.

## 4. Pesos del modelo

| Archivo (carpeta `modelos/`) | Estado |
|---|---|
| `ffdn_tdoc_pretrained.pth` (537 MiB, base TDOC) | Se descarga desde **Sistema → Descargar pesos verificados**. Se verifica el SHA-256 `393e60d6…0d182`. |
| `capa4_rtm_B_ffdn.pth` (modelo **afinado** Capa 4) | Instalado en esta laptop el 10-dic-2026. Viene del Drive del equipo (id `1_Sz_CqYBmxXPE3fhmL_3JxiVALvuyeyM`, privado: se baja con una cuenta que tenga acceso). SHA-256 `229e5213…f8ffff`. |
| `calibracion_capa4.json`, `ficha_capa4.json` | Incluidos (de `capa4_v1`) |

**Coeficientes JPEG reales.** El modelo se calibró con los coeficientes DCT leídos del archivo. `jpegio` no tiene versión para Windows, así que en Windows se usa `jpeglib`, que da los mismos coeficientes (lo comprueba una prueba). Sin ninguno de los dos, la DCT se recalcula y la puntuación cambia: en `prueba_01`, 0,881 recalculada frente a 0,906 real, lo que cruza el umbral de 0,895. Si `pip install jpeglib` falla al compilar, instale la rueda `jpeglib-1.0.2-cp38-abi3-win_amd64.whl` del repositorio del equipo (`capa4_compat/ruedas/`).

Sin el checkpoint afinado, el sistema funciona con el **perfil base TDOC sin calibrar**. Ese estado se muestra en la interfaz y en los reportes, y el veredicto es solo orientativo.

### Cómo obtener el modelo afinado

El checkpoint no se puede reconstruir a partir de los documentos: solo describen cómo se entrenó. Hay dos caminos:

1. **Pedirlo (recomendado).** Hay que solicitar a quien entrenó la Capa 4 el archivo `rtm_runs/capa4_rtm_B_ffdn.pth` de su Google Drive (carpeta de trabajo de la Capa 4), junto con el `calibracion.json` que se generó con ese mismo checkpoint. Lo ideal es que la calibración incluya `checkpoint_sha256`. Una vez compartidos con su cuenta, copie el checkpoint a `modelos/capa4_rtm_B_ffdn.pth` y, si la calibración es distinta, reemplace `modelos/calibracion_capa4.json`. Luego pulse **Sistema → Recargar**.
2. **Reentrenarlo en esta laptop.** Necesita el dataset RTM completo (2,36 GB; el archivo `RealTextManipulation.zip.crdownload` que tiene está incompleto) y el cuaderno de entrenamiento `Capa4_RTM_FFDNoficial_*.ipynb`. Son 2 000 iteraciones y la RTX 5060 tiene 8 GB, así que conviene usar batch 2–4 con AMP. Después hay que recalibrar.

## 5. Instalación con Docker (sistema completo)

Requisitos: Docker Desktop con WSL 2 y soporte de GPU NVIDIA. El driver 582 ya lo incluye.

```powershell
Copy-Item .env.example .env   # edite las claves
```
```powershell
docker compose up -d --build
```

Abra http://localhost:8000. Si no definió `FORENSEDOC_ADMIN_CLAVE`, la contraseña inicial está en el volumen de datos:

```powershell
docker compose exec app cat /datos/CREDENCIALES_INICIALES.txt
```

Para equipos sin GPU NVIDIA:

```powershell
docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d --build
```

Servicios: `db` (PostgreSQL 16) y `app` (FastAPI + interfaz + Capa 4). Los volúmenes son `pgdata`, `datos` (evidencias) y `./modelos`.

## 6. Instalación nativa en Windows (sin Docker)

```powershell
winget install -e --id Python.Python.3.11
```
```powershell
powershell -ExecutionPolicy Bypass -File scripts\instalar_windows.ps1
```
```powershell
powershell -ExecutionPolicy Bypass -File scripts\iniciar_windows.ps1
```

Esta modalidad usa SQLite en `datos\forensedoc.db`. La contraseña inicial queda en `datos\CREDENCIALES_INICIALES.txt`.

## 7. Pruebas y calidad

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
```
```powershell
.venv\Scripts\python -m pytest -q
```
```powershell
.venv\Scripts\python -m ruff check .
```

* `tests/capa4/test_regresion.py`: regresión de la Capa 4. Cinco boletas de demostración deben dar la misma decisión, doc_score ±0,01 y las mismas regiones que la referencia guardada. Necesita los pesos; sin ellos se omite.
* `tests/capa4/test_contrato.py`: contrato de la Capa 4. Las entradas inválidas devuelven `decision: ERROR` con su código (`ERROR_ENTRADA` / `ERROR_MODELO`) y una salida real cumple exactamente el esquema publicado.
* `tests/test_sistema.py`: el sistema completo con una Capa 4 simulada: login, permisos, análisis con máscara, validación por otra persona, reclamos, informes y lectura con IA simulada. Nunca llama a la API real de Anthropic.

## 8. Estructura (por capas)

```
capa4/                      Capa 4 · núcleo de análisis (paquete independiente)
  paso1_entrada.py            1 · validar bytes, SHA-256, límites (25 MB, 4 000 px, mínimo 321 px)
  paso2_decodificacion.py     2 · RGB, DCT real (jpegio/jpeglib), tabla QT
  modulo1_captura.py          3 · módulo 1: nitidez, ruido, calidad -> captura_degradada
  modulo3_detector.py         4 · módulo 3: FFDN oficial + afinado, ventanas, reintento sin memoria
  paso5_regiones.py           5 · máscara y componentes conexas
  modulo2_contexto.py         6 · módulo 2: contexto tardío (rescore / filter / none)
  modulo4_veredicto.py        7 · módulo 4: doc_score de la red, REVISAR / SIN_EVIDENCIA, HUMANA
  pipeline.py                 clase Capa4: orquesta 1-7 y registra cada petición
  config.py · contrato.py     parámetros (fijos, calibrados, configurables) y JSON de entrada/salida
  errores.py · evidencia.py   ERROR_ENTRADA / ERROR_MODELO; figuras y métricas con máscara
  api.py                      servicio HTTP independiente (POST /analizar, GET /salud, GET /version)
  vendor/                     código oficial de la red (TDOC), verificado por SHA-256
backend/app/
  capa2_ingesta/              recepción de archivos, cola y su consumidor (recorre las capas en orden)
  capa3_preproceso/           formato y tamaño, declarados en `preproceso`
  capa4_enlace.py             una instancia de la Capa 4 por proceso; descarga de pesos
  capa5_persistencia/         base de datos, migraciones, almacén de archivos, registro del veredicto
  capa6_presentacion/         interpretación, ayuda al revisor, lectura (OCR) y Claude, informes, reclamos
  routers/                    API HTTP (delgada)
  transversal/                contraseñas, tokens, permisos, auditoría, datos iniciales
frontend/                   interfaz (HTML + CSS + JS sin dependencias)
modelos/                    calibraciones, fichas y pesos (.pth, no versionados)
datos/                      base SQLite, evidencias por expediente, secreto de firma
docs/                       ARQUITECTURA.md (trazabilidad), CAPAS.md (archivo → capa) y muestras de informes
scripts/                    instalación/arranque Windows, entrypoint Docker, reclamos de demostración
tests/                      pruebas del sistema y de la Capa 4 (regresión y contrato)
```

**Servicio independiente de la Capa 4** (para integrarla con otro sistema; ForenseDOC no lo necesita):

```powershell
.venv\Scripts\python -m uvicorn capa4.api:app --host 127.0.0.1 --port 8000
```

Carga una segunda copia de la red (unos 2,5 GB de GPU) y no tiene autenticación, así que debe escuchar solo en `127.0.0.1`.

Licencias: código TDOC/FFDN y ConvNeXt V2 bajo sus licencias (`LICENCIA_*.txt`).

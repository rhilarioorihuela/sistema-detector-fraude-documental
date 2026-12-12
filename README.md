# ForenseDOC · Sistema de detección de alteraciones en comprobantes

ForenseDOC es un sistema web que localiza alteraciones en imágenes de comprobantes de pago y documentos financieros (boletas, facturas, tickets, vouchers). Analiza cada imagen con la red neuronal **FFDN** (código oficial de TDOC, afinada en el conjunto RealTextManipulation) y entrega al revisor las zonas sospechosas, una puntuación calibrada, la evidencia visual y un informe de auditoría. La decisión final la toma siempre una persona.

El sistema está organizado en **seis capas**: captura, ingesta, preprocesamiento, análisis, persistencia y presentación. A ellas se suman servicios transversales de seguridad y auditoría. Cada archivo del código declara en su primera línea a qué capa pertenece (`CAPA: …`), y el índice completo está en **[docs/CAPAS.md](docs/CAPAS.md)**.

> Una región señalada es sospechosa y merece revisión; no prueba que haya fraude. Las puntuaciones son salidas calibradas de la red, no probabilidades de fraude.

---

## 1. Recorrido de un comprobante

```
 Capa 1          Capa 2            Capa 3                 Capa 4                  Capa 5            Capa 6
 Captura   →     Ingesta     →     Preprocesamiento  →    Análisis          →     Persistencia  →   Presentación
 foto o          recibe y          JPEG intacto,          7 pasos, 4 módulos,     JSON completo,    término, evidencia,
 escaneo         registra          hash de lo enviado,    red FFDN, veredicto     figuras,          informe, validación
 del cliente     SHA-256           revisión de origen     REVISAR/SIN_EVIDENCIA   model_version     humana, reclamos
                                                                                                    
 Transversal: usuarios, perfiles y permisos · contraseñas y tokens · bitácora de auditoría
```

1. El usuario (o el cliente, desde el portal) sube la imagen del comprobante.
2. El sistema registra su SHA-256, revisa sus metadatos y lo pone en cola.
3. La Capa 4 analiza los bytes exactos del archivo y devuelve regiones, puntuación y decisión.
4. Se guarda el resultado completo, se lee el texto del comprobante y se prepara la ayuda al revisor.
5. Un revisor, distinto de quien lo solicitó, emite el dictamen; el informe PDF/HTML queda disponible.

---

## 2. Arquitectura por capas

### Capa 1 · Captura

La foto o el escaneo del comprobante, hecho por el cliente o por el personal, fuera del sistema. ForenseDOC orienta esa captura con instrucciones en la pantalla **Nuevo análisis** y en el **portal de clientes**: comprobante completo, de frente y sin filtros, y el archivo original de la cámara, no una captura de pantalla ni un reenvío por mensajería. La recompresión borra las huellas de edición: medido sobre la red, un regrabado a calidad 95 baja el IoU de 0,90 a 0,62 y el reenvío por mensajería a 0,53.

*Código:* instrucciones en `frontend/js/app.js`; `scripts/demo_reclamos.py` simula clientes que envían comprobantes.

### Capa 2 · Ingesta

Recibe el archivo desde la pantalla **Nuevo análisis**, el **portal público** o el **registro en tienda**. Comprueba extensión (JPG, PNG, BMP, WebP, TIFF) y tamaño (hasta 25 MB), calcula el **SHA-256 del original**, guarda el archivo sin modificarlo y crea el expediente `FD-AAAA-NNNNN`. Una cola con un consumidor en segundo plano recorre las capas 3 → 4 → 6 → 5 sin bloquear la interfaz, con la red residente en la GPU.

*Código:* `backend/app/capa2_ingesta/` (`recepcion.py`, `cola.py`).

### Capa 3 · Preprocesamiento

Deja la imagen como debe analizarla la Capa 4 y declara todo lo que hizo en el registro `preproceso`:

* **JPEG intacto.** Un JPEG de hasta 4 000 px se entrega a la Capa 4 **byte a byte**, sin decodificarlo ni volver a guardarlo (`jpeg_intacto`).
* **Conversión declarada.** PNG, BMP, WebP y TIFF se convierten a JPEG calidad 95; las imágenes de más de 4 000 px se reducen. En ambos casos queda declarado (`convertido_a_jpeg95`, `reescalado`).
* **Hash de lo enviado.** `sha256_enviado` es el hash de los bytes que recibe la Capa 4. Con un JPEG intacto coincide con el registrado por la Capa 2; la cola rechaza el análisis si el archivo almacenado ya no coincide con ese registro.
* **Revisión de origen del archivo**, sin la red y visible desde que el archivo entra a la cola:
  * calidad JPEG estimada con la tabla de cuantización y tamaño (patrón de regrabado o mensajería: calidad < 90 o lado < 600 px);
  * metadatos EXIF: cámara, programa con que se guardó, fechas de captura y de modificación;
  * indicios para el revisor: programa de edición declarado, aplicación de mensajería, modificación posterior a la captura, ausencia de datos de cámara, formato sin historial JPEG.

  Son indicios informativos: no cambian la decisión del modelo.

*Código:* `backend/app/capa3_preproceso/` (`preproceso.py`, `origen.py`).

### Capa 4 · Análisis

Núcleo de detección, independiente del resto (paquete `capa4/`). Un proceso de **siete pasos fijos** sin entrenamiento en línea:

| Paso | Archivo | Qué hace |
|---|---|---|
| 1 · Entrada | `paso1_entrada.py` | Exige y verifica `sha256_original`; JPEG de 25 MB como máximo, lado entre 321 y 4 000 px. Una entrada inválida se rechaza antes de ocupar la GPU (`ERROR_ENTRADA`). |
| 2 · Decodificación | `paso2_decodificacion.py` | RGB, coeficientes DCT reales del flujo JPEG (`jpegio` / `jpeglib`) y tabla de cuantización. |
| 3 · Módulo 1 · Captura | `modulo1_captura.py` | Nitidez, ruido, iluminación, calidad JPEG. `canal_mensajeria` (calidad < 90 o lado < 600 px) o nitidez < 150 activan `captura_degradada`. |
| 4 · Módulo 3 · Detector | `modulo3_detector.py` | FFDN oficial con el checkpoint afinado; ventanas de 512 px alineadas a la rejilla JPEG 8×8, solape de 64 px; reintento con ventanas de 384 px si falta memoria. |
| 5 · Regiones | `paso5_regiones.py` | Máscara con el umbral de píxel calibrado (0,65) y componentes conexas ≥ 16 px. |
| 6 · Módulo 2 · Contexto | `modulo2_contexto.py` | Compara cada región con texto similar del mismo documento (fusión tardía, *rescore* α = 0,5). Reordena regiones; no decide el documento. |
| 7 · Módulo 4 · Veredicto | `modulo4_veredicto.py` | `doc_score` = máxima probabilidad de la red entre las regiones; **REVISAR** si supera el umbral documental, si no **SIN_EVIDENCIA**. `final_decision` = HUMANA. |

**Parámetros en tres clases** (`config.py`): fijos en el código, calibrados en `modelos/calibracion_capa4.json` (temperatura 0,9, umbral de píxel 0,65, umbral documental 0,895 a FPR 5 %) y configurables por petición (`modo_contexto`, `alpha`, `fpr_objetivo`, `umbral_documental` acotado a [0,50; 0,99]).

**Umbral operativo.** El sistema decide con un umbral operativo de **0,849** (variable `FORENSEDOC_UMBRAL_DOCUMENTAL`) sin tocar la calibración: la salida guarda el calibrado (`doc_threshold_fpr5`), el aplicado (`doc_threshold_aplicado`) y su origen (`umbral_origen`: calibrado u operativo). Según la curva de CP-RTM, con 0,849 llegan a revisión ~4,8 % de los auténticos y ~39 % de los alterados (con 0,895: 2,9 % y 29 %). Es una decisión de política de la Capa 6, provisional hasta calibrar con comprobantes auténticos propios.

**Contrato** (`contrato.py`). Entrada: `doc_id`, `image_jpeg_b64`, `sha256_original` (obligatorio), `preproceso` y `opciones`. Salida: un JSON con el mismo esquema en éxito y en error: `sha256_original`, `model_version`, `calibration`, `capture` (incluye `canal_mensajeria` y `captura_degradada`), `doc_score`, `decision`, `regions`, `context_module`, `final_decision`, `tiempo_ms`. En error, `decision: "ERROR"` con `ERROR_ENTRADA` o `ERROR_MODELO`; un error nunca se presenta como «sin evidencia».

**Extras para el informe** (no cambian el veredicto): figuras de evidencia (`evidencia.py`) e inspección de los niveles internos de la red: entradas, ventanas, contexto, máscaras (`inspeccion.py`).

La Capa 4 también puede ejecutarse como servicio HTTP independiente para integrarla con otro sistema (`capa4/api.py`: `POST /analizar`, `GET /salud`, `GET /version`). No tiene autenticación, por lo que escucha solo en `127.0.0.1`.

*Código:* `capa4/`; enlace con la aplicación en `backend/app/capa4_enlace.py`; código oficial de la red en `capa4/vendor/`, verificado por SHA-256.

### Capa 5 · Persistencia

Guarda el **JSON completo** de cada veredicto junto con `model_version` (sin ella dos puntuaciones no son comparables), la interpretación, la lectura del comprobante, las figuras de evidencia y el archivo original. Columnas de consulta rápida: decisión, `doc_score`, categoría, certeza, `captura_degradada`, `canal_mensajeria`, estado de validación. Base **SQLite** en instalación nativa o **PostgreSQL 16** con Docker; las migraciones añaden columnas sin perder datos.

*Código:* `backend/app/capa5_persistencia/` (`models.py`, `veredictos.py`, `almacen.py`, `migraciones.py`, `db.py`).

### Capa 6 · Presentación y decisión humana

Traduce el veredicto técnico para el revisor y registra su decisión.

**Términos del resultado:**

| Término | Cuándo |
|---|---|
| **Indicios de fraude documental** | La Capa 4 decide REVISAR: `doc_score` ≥ umbral documental. |
| **Cambios sospechosos por revisar** | Hay regiones sobre el umbral de píxel, pero por debajo del umbral documental. |
| **Sin hallazgos concluyentes · con consideraciones** | Sin regiones, pero el archivo llegó regrabado o por mensajería, desenfocado, reducido, o sus metadatos declaran un editor. Se indica el motivo y se recomienda pedir el original. |
| **Sin evidencia de alteración** | Sin regiones y con una captura adecuada. Nunca equivale a «auténtico». |

**Certeza.** Si se adjunta la máscara de la alteración real, se miden IoU, F1, precisión y recall en esa imagen. Si no, se muestra la estimación del modelo (F1 36,3 %, IoU 18,5 % en validación); la interfaz indica siempre cuál de las dos aplica.

**Ayuda al revisor** (no decide):
* resumen en palabras: qué dato cae bajo cada zona («el TOTAL (261.33)»), qué zonas son débiles y qué cuentas cuadran;
* zonas con lupa, evidencia visual (superposición, mapa de calor, ELA, ruido local) y revisión del archivo (metadatos);
* lectura del comprobante por OCR (RapidOCR): RUC, serie, fecha, productos, op. gravada, IGV y total, con sus cuentas (suma de productos, gravada + IGV = total, IGV del 18 %) y la consulta al emisor (simulada con `demo/registro_emisor.json`; en producción, la consulta de validez de SUNAT);
* **segunda lectura con Claude** (Anthropic), automática cuando el OCR no lee los datos clave o pedida por el revisor: transcribe la boleta, la contrasta con el OCR y dice qué hay bajo cada zona. Completa solo lo que faltó, marcado **IA**. Se envían la imagen y los datos técnicos, nunca los datos personales del cliente.

**Validación humana.** El dictamen (fraude confirmado, alteración sin intención fraudulenta, sin alteración, no concluyente) lo firma un usuario distinto del que solicitó el análisis.

**Informe de auditoría técnica** en PDF y HTML, que se abre en el navegador, en siete secciones:
1. Proceso de análisis paso a paso, con tiempos.
2. Identificación y cadena de custodia: ambos SHA-256, entrega a la Capa 4 y revisión de origen.
3. Análisis forense: imágenes, zonas ampliadas y dato bajo cada zona.
4. FFDN nivel por nivel: captura, entradas de la red, tabla de cuantización, ventanas, contexto, máscaras, regiones, inferencia y tiempos.
5. Pruebas complementarias.
6. Hallazgos y conclusión, con el recuadro del dictamen.
7. Trazabilidad y bitácora.

**Reclamos de clientes.** Un cliente presenta en el portal público (`/#/portal`) un reclamo con la foto de su comprobante, o el personal lo registra si llegó por tienda, correo o WhatsApp. Cada reclamo recibe un código `TK-AAAA-NNNNN` y un plazo (15 días). El comprobante se verifica automáticamente. La bandeja prioriza los vencidos y los que tienen indicios. El revisor dictamina, resuelve (procede / no procede / falta información) y responde con una plantilla; la respuesta queda registrada como correo simulado. El informe del reclamo incluye el informe técnico completo como anexo, y el cliente consulta el estado con su código y su correo.

**Panel de sistema.** Muestra la GPU y el modelo, el umbral («operativo 0,849 (calibrado 0,895) · FPR estimada 4,8 %»), la ficha de rendimiento y la fracción de entradas degradadas por canal de origen.

*Código:* `backend/app/capa6_presentacion/`, `backend/app/routers/`, `frontend/`.

### Transversal · Seguridad y auditoría

* Contraseñas PBKDF2-SHA256 (600 000 iteraciones) y tokens JWT HS256.
* Bloqueo de la cuenta tras 5 intentos fallidos durante 15 minutos, y cambio obligatorio de la contraseña temporal.
* 16 permisos agrupados en perfiles editables. Perfiles iniciales: Administrador, Analista forense, Revisor, Auditor y Atención al cliente.
* Bitácora de accesos, análisis, validaciones, informes y lecturas con IA.
* El portal público admite 6 envíos cada 10 minutos por conexión.

*Código:* `backend/app/transversal/`, `backend/app/config.py`, `backend/app/routers/auth.py`, `usuarios.py`, `sistema.py`.

---

## 3. Rendimiento del modelo

| Medida | Valor | Conjunto |
|---|---|---|
| IoU / F1 por píxel | 18,5 % / 36,3 % | 600 imágenes RTM de prueba (228 alteradas, 372 auténticas) |
| Recobrado documental a FPR 5 % | 44,7 % | mismo conjunto |
| Alterados a revisión (umbral 0,895) | 37 / 127 | 336 comprobantes CP-RTM no vistos |
| Región principal correcta | 59 / 87 | alterados de CP-RTM con región |
| Auténticos a revisión (umbral 0,895) | 6 / 209 | auténticos de CP-RTM |
| Con umbral 0,85 | 49 / 127 alterados · 10 / 209 auténticos | CP-RTM |
| Tiempo de la red por comprobante | mediana ≈ 1 s, p95 2,0–2,8 s en GPU | más ≈ 1,5 s para las figuras del informe |

**Limitaciones conocidas:**
* Alteraciones mínimas en tickets térmicos (copia de dígitos) pueden no detectarse.
* El texto manuscrito queda fuera del dominio de entrenamiento.
* Desenfoque, ruido y reescalado reducen el rendimiento entre 28 % y 63 %; la recompresión por mensajería, hasta 41 %.
* El umbral documental está calibrado con auténticos de RTM, no con comprobantes propios.

---

## 4. Módulos y permisos

| Módulo | Qué hace | Permiso |
|---|---|---|
| Ingreso | Login con token, bloqueo por intentos, cambio de contraseña temporal | — |
| Panel | Indicadores, cola de validación y actividad de 14 días | `panel.ver` |
| Nuevo análisis | Carga del documento y, opcionalmente, de la máscara de referencia | `analisis.crear` |
| Expediente | Término, certeza, evidencia, regiones, revisión del archivo, ayuda al revisor | `analisis.ver_propios` / `analisis.ver_todos` |
| Validación humana | Dictamen firmado por otra persona | `analisis.validar` |
| Historial | Búsqueda por código, archivo, caso o SHA-256, con filtros | `analisis.ver_todos` |
| Informes | Informe de auditoría PDF y HTML | `reportes.descargar` |
| Reclamos | Bandeja, registro en tienda, atención, informe del reclamo | `reclamos.ver` / `registrar` / `atender` |
| Portal de clientes | Presentar y consultar reclamos (público) | — |
| Usuarios y perfiles | Cuentas, perfiles y matriz de permisos | `usuarios.*`, `roles.gestionar` |
| Auditoría | Bitácora de acciones | `auditoria.ver` |
| Sistema | GPU, modelo, calibración, umbral, descarga verificada de pesos | `sistema.ver` / `sistema.gestionar` |

---

## 5. Requisitos e instalación

**Equipo.** GPU NVIDIA recomendada. PyTorch 2.7.1 con CUDA 12.8 cubre las arquitecturas sm_50 a sm_120 (Blackwell). Se probó en una RTX 5060 Laptop de 8 GB. Al arrancar, el sistema prueba un kernel real en la GPU; si no es compatible, trabaja en CPU y lo indica en **Sistema**.

**Pesos del modelo** (carpeta `modelos/`; no se versionan por su tamaño):

| Archivo | Origen y verificación |
|---|---|
| `ffdn_tdoc_pretrained.pth` (537 MiB) | Base TDOC. Se descarga desde **Sistema → Descargar pesos verificados**, con comprobación de SHA-256. |
| `capa4_rtm_B_ffdn.pth` (537 MiB) | Checkpoint afinado de la Capa 4, provisto por el equipo. SHA-256 `229e52138c1fdb3a6dd3659cffa808fe8df6731a9f0f25e405a1df6de6f8ffff`. |
| `calibracion_capa4.json`, `ficha_capa4.json` | Incluidos: calibración y ficha de rendimiento del checkpoint afinado. |

Sin el checkpoint afinado, el sistema funciona con el perfil base TDOC sin calibrar; la interfaz y los informes lo indican y el veredicto es solo orientativo.

### Con Docker

Requiere Docker Desktop con WSL 2 y soporte de GPU NVIDIA.

```powershell
Copy-Item .env.example .env
```
```powershell
docker compose up -d --build
```

Abra http://localhost:8000. Si no definió `FORENSEDOC_ADMIN_CLAVE`, la contraseña inicial está en el volumen de datos:

```powershell
docker compose exec app cat /datos/CREDENCIALES_INICIALES.txt
```

Sin GPU NVIDIA:

```powershell
docker compose -f docker-compose.yml -f docker-compose.cpu.yml up -d --build
```

Servicios: `db` (PostgreSQL 16) y `app` (FastAPI + interfaz + Capa 4). Volúmenes: `pgdata`, `datos` (evidencias) y `./modelos`.

### En Windows, sin Docker

```powershell
winget install -e --id Python.Python.3.11
```
```powershell
powershell -ExecutionPolicy Bypass -File scripts\instalar_windows.ps1
```
```powershell
powershell -ExecutionPolicy Bypass -File scripts\iniciar_windows.ps1
```

Usa SQLite en `datos\forensedoc.db`. La contraseña inicial queda en `datos\CREDENCIALES_INICIALES.txt`.

**Lectura OCR.** `rapidocr_onnxruntime` se instala sin dependencias, porque pide `opencv-python`, que choca con `opencv-python-headless`:

```powershell
.venv\Scripts\python.exe -m pip install --no-deps rapidocr_onnxruntime==1.4.4
```

**Lectura con Claude** (opcional). Se activa iniciando sesión una vez y reiniciando el servidor:

```powershell
ant auth login
```

También puede usarse la variable `ANTHROPIC_API_KEY`. Sin credenciales, el panel la muestra como «No disponible» y el resto del sistema funciona igual. Cada lectura consume unos 3–5 mil tokens de entrada y 2 mil de salida.

**Datos de demostración.** Carga reclamos con boletas sintéticas a través del portal:

```powershell
.venv\Scripts\python.exe scripts\demo_reclamos.py --url http://127.0.0.1:8000 -n 12
```

---

## 6. Configuración

| Variable | Uso | Valor por defecto |
|---|---|---|
| `FORENSEDOC_UMBRAL_DOCUMENTAL` | Umbral operativo de la Capa 6 (vacío = calibrado) | `0.849` |
| `FORENSEDOC_DISPOSITIVO` | `auto`, `cuda` o `cpu` | `auto` |
| `FORENSEDOC_DB_URL` | Base de datos | SQLite en `datos/` |
| `FORENSEDOC_SECRETO` | Clave de firma de los tokens | generada en `datos/` |
| `FORENSEDOC_ADMIN_USUARIO` / `FORENSEDOC_ADMIN_CLAVE` | Administrador inicial | `admin` / temporal |
| `FORENSEDOC_MAX_SUBIDA_MB` | Tamaño máximo del archivo | `25` |
| `FORENSEDOC_TOKEN_HORAS`, `FORENSEDOC_MAX_INTENTOS`, `FORENSEDOC_BLOQUEO_MINUTOS` | Duración de la sesión y bloqueo por intentos | `8` h, `5`, `15` min |
| `FORENSEDOC_PORTAL` | `0` desactiva el portal público | activo |
| `FORENSEDOC_PLAZO_RECLAMO_DIAS` | Plazo de atención de reclamos | `15` |
| `FORENSEDOC_OCR`, `FORENSEDOC_OCR_HILOS` | Lectura OCR | activa |
| `FORENSEDOC_EMISOR_REGISTRO` | Registro simulado del emisor | `demo/registro_emisor.json` |
| `FORENSEDOC_ASISTENTE_IA`, `FORENSEDOC_ASISTENTE_AUTO` | Lectura con Claude y su modo automático | activas |
| `FORENSEDOC_ASISTENTE_MODELO`, `FORENSEDOC_ASISTENTE_ESFUERZO` | Modelo y esfuerzo de Claude | `claude-opus-5-5`, `medium` |
| `FORENSEDOC_INSTITUCION`, `FORENSEDOC_ZONA_HORARIA` | Encabezado de informes y hora local | UNMSM, `America/Lima` |

---

## 7. Pruebas

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
```
```powershell
.venv\Scripts\python -m pytest -q
```
```powershell
.venv\Scripts\python -m ruff check .
```

| Prueba | Capa | Qué comprueba |
|---|---|---|
| `tests/capa4/test_regresion.py` | 4 | Cinco boletas de demostración dan la misma decisión, `doc_score` ±0,01, las mismas regiones y las mismas marcas de captura que la referencia (requiere los pesos). |
| `tests/capa4/test_contrato.py` | 4 | Entradas inválidas (no JPEG, hash erróneo o ausente, imagen de 320 px, base64 inválido) dan `ERROR` con su código y el mismo esquema; `canal_mensajeria`; umbral operativo; una salida real cumple el esquema. |
| `tests/test_sistema.py` | 2, 3, 5, 6 | Sistema completo con la Capa 4 simulada: JPEG entregado byte a byte, reducción con hash recalculado, revisión de origen, categorías, login, permisos, validación por otra persona, reclamos, informes y lectura con IA simulada (nunca llama a la API real). |
| `tests/test_capas.py` | Transversal | Todo archivo fuente declara su capa y `docs/CAPAS.md` está al día. |

La aceptación completa de la Capa 4 sobre CP-RTM se ejecuta en Colab con `Pruebas_capa4_v1.ipynb`, que descarga el conjunto automáticamente.

---

## 8. Estructura del repositorio

```
capa4/                       Capa 4 · análisis (paquete independiente)
  paso1_entrada.py             paso 1 · SHA-256 obligatorio, límites de tamaño
  paso2_decodificacion.py      paso 2 · RGB, DCT real, tabla de cuantización
  modulo1_captura.py           paso 3 · módulo 1 · captura y canal de mensajería
  modulo3_detector.py          paso 4 · módulo 3 · red FFDN por ventanas
  paso5_regiones.py            paso 5 · máscara y regiones
  modulo2_contexto.py          paso 6 · módulo 2 · contexto tardío
  modulo4_veredicto.py         paso 7 · módulo 4 · veredicto calibrado
  pipeline.py                  orquesta los siete pasos
  config.py · contrato.py      parámetros y contrato JSON
  evidencia.py · inspeccion.py figuras y niveles internos para el informe
  api.py                       servicio HTTP independiente
  vendor/                      código oficial de la red (TDOC)
backend/app/
  capa2_ingesta/               Capa 2 · recepción y cola
  capa3_preproceso/            Capa 3 · preproceso y revisión de origen
  capa4_enlace.py              Capa 4 · enlace con la aplicación
  capa5_persistencia/          Capa 5 · base de datos, almacén y veredictos
  capa6_presentacion/          Capa 6 · interpretación, revisor, OCR, IA, informes, reclamos
  routers/                     API HTTP (cada endpoint marcado con su capa)
  transversal/                 seguridad, permisos y auditoría
frontend/                    Capa 6 · interfaz web (HTML, CSS y JS sin dependencias)
modelos/                     calibración, ficha y pesos del modelo
demo/                        boletas de demostración y registro simulado del emisor
docs/                        CAPAS.md, ARQUITECTURA.md, informes del proyecto y muestras
scripts/                     instalación, arranque, mapa de capas y datos de demostración
tests/                       pruebas por capa
```

---

## 9. Documentación

* **[docs/CAPAS.md](docs/CAPAS.md):** a qué capa pertenece cada archivo y cada tramo del código que cruza capas. Lo genera `scripts/mapa_capas.py`.
* **[docs/ARQUITECTURA.md](docs/ARQUITECTURA.md):** relación entre los documentos de diseño (especificación operativa de la Capa 4, arquitectura e interfaces, informe técnico) y los archivos que los implementan.
* **docs/Informe_Arquitectura_e_Interfaces_ForenseDOC** y **docs/Informe_Tecnologias_ForenseDOC** (Word y PDF).
* **docs/muestras/:** ejemplo del informe de un reclamo.

Licencias: el código de TDOC/FFDN y ConvNeXt V2 se distribuye bajo sus licencias (`LICENCIA_TDOC.txt`, `LICENCIA_ConvNeXtV2.txt`).

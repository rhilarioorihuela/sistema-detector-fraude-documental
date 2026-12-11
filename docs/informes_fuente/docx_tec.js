// Informe Word 2: las tecnologías del proyecto, explicadas para no especialistas.
const { P, H1, H2, H3, B, N, tabla, nota, crearFiguras, portada, documento, guardar } = require('./docx_comun');
const fig = crearFiguras();
const VERDE = '16A34A', AMBAR = 'B45309', VIOLETA = '7C3AED';

const cuerpo = [
  H1('1. Antes de empezar'),
  P('Este informe explica, sin suponer conocimientos técnicos, qué tecnologías usa ForenseDOC y para qué sirve cada una. Recoge el documento del equipo «Las tecnologías del proyecto, explicadas para no especialistas» y lo amplía con todo lo que se subió e integró al sistema: la red neuronal ya entrenada, la aplicación web, la base de datos, la lectura de texto, el asistente de IA, los informes y la puesta en marcha.'),
  ...nota('El problema, en una frase', 'Encontrar, píxel a píxel, qué parte de una boleta o comprobante fue alterada, aunque el documento haya sido fotografiado, recomprimido o reenviado después, y presentarlo a una persona para que decida.', '2563EB', 'EFF6FF'),
  P('Cada sección sigue la misma estructura: una idea con una analogía, una infografía y la respuesta a la pregunta «¿y esto para qué sirve en ForenseDOC?».'),
  H2('1.1 Lo que hace el sistema, de un vistazo'),
  P('Antes de entrar en las tecnologías, conviene ver el resultado. La figura muestra una boleta de demostración del equipo en la que se cambió el total: el sistema produce un mapa de probabilidad y señala la zona para el revisor. Los productos suman 90,00 y la op. gravada más el IGV también, pero el total dice 261,33.'),
  ...fig('t9_evidencia', 'Resultado real de ForenseDOC sobre una boleta de demostración: foto, mapa de probabilidad y regiones.'),

  H1('2. La imagen digital: todo son números'),
  P('Para la computadora una boleta no es texto sino una **cuadrícula de números**. Cada casilla (píxel) guarda cuánta luz hay, de 0 (negro) a 255 (blanco): la tinta son números bajos y el papel números altos. Una foto a color guarda tres cuadrículas iguales, una por cada color de la luz: rojo, verde y azul (**RGB**). Es como tener tres transparencias superpuestas, cada una pintada de un solo color.'),
  P('La **máscara** es la misma cuadrícula con solo dos valores: 0 si el píxel está intacto y 1 si fue alterado. Es la «respuesta correcta» con la que se entrena y califica a la red, y lo que la red debe producir ante un documento nuevo. Se guarda siempre en PNG, un formato sin pérdida, porque un solo píxel cambiado por el formato ya sería un error de medición.'),
  ...fig('t1_numeros', 'De lo que ve una persona a lo que procesa la computadora: números, capas RGB y máscara.'),
  ...nota('¿Para qué sirve en ForenseDOC?', [
    'La red no lee letras: busca cambios de patrón en los números. Por eso funciona con cualquier idioma o formato de boleta.',
    'Limitación: una cifra copiada con la misma fuente deja pocas huellas en el RGB; por eso se suman las evidencias de las secciones siguientes.',
  ], VERDE, 'F0FDF4'),

  H1('3. JPEG: cómo se comprime una foto y dónde deja huellas'),
  P('JPEG es la forma en que cámaras, escáneres y WhatsApp guardan las fotos: ahorra espacio desechando información que el ojo no echa de menos. ForenseDOC aprovecha este proceso en dos sentidos: lo que JPEG desecha deja marcas medibles, y lo que un falsificador toca rompe esas marcas.'),
  H3('Frecuencias, con una analogía musical'),
  P('Una fila de píxeles es como una melodía: hay notas **graves** (cambios lentos, como el fondo del papel) y notas **agudas** (cambios bruscos, como el borde de una letra). La **DCT** (transformada discreta del coseno) hace con un bloque de 8 × 8 píxeles lo que un ecualizador con la música: lo reescribe como 64 «notas», de la más lisa a la más fina. En este paso no se pierde nada; solo se cambia de idioma.'),
  H3('Cuantización: el único paso con pérdida'),
  P('Cada una de las 64 notas se divide por un número de una **tabla** y se redondea. Las notas finas se dividen por números grandes y casi siempre quedan en cero: eso es lo que se desecha. La «calidad» de un JPEG (75, 90, 100) solo escala esa tabla.'),
  ...fig('t2_jpeg', 'Los cinco pasos del JPEG y las tres huellas que aprovecha ForenseDOC.'),
  ...tabla(['Uso en ForenseDOC', 'Qué se hace'], [
    ['Firma de captura (módulo 1)', 'La tabla viaja dentro del archivo; con ella se estima la calidad y el origen (cámara, escáner o app). Se lee con la librería jpeglib.'],
    ['Evidencia para la red (módulo 3)', 'La red FFDN recibe, además de los píxeles, los coeficientes DCT multiplicados por la tabla. Una zona pegada trae bloques desalineados: la red aprende a ver esa costura invisible.'],
    ['Evaluación', 'Recomprimir a una calidad elegida simula un reenvío por WhatsApp y permite medir cuánto resiste el método.'],
  ], [3.5, 8.5], { primeraNegrita: true }),
  P('El revés de la moneda: una recompresión fuerte borra también las huellas de la alteración. Por eso la red pierde acierto con compresión fuerte y el proyecto busca evidencia adicional en el contexto.'),

  H1('4. Las huellas de una alteración'),
  P('Una cifra cambiada con un editor de imágenes puede ser idéntica a la vista, pero el proceso de pegarla deja rastros estadísticos. Los trabajos de investigación usan cuatro, como «dominios» adicionales a los píxeles.'),
  ...fig('t3_huellas', 'Las cuatro huellas forenses: qué mide cada una, cómo se usa y qué la engaña.'),
  ...tabla(['Huella', 'En palabras llanas', 'Qué la engaña'], [
    ['Rejilla 8 × 8 (BAG)', 'Las costuras de los bloques JPEG; un trozo pegado trae costuras que no coinciden', 'Una recompresión posterior impone una sola rejilla'],
    ['Ruido (SRM)', 'El «grano» del sensor y de cada edición', 'Desenfoque y reducción de tamaño'],
    ['ELA', 'Se vuelve a guardar la imagen y se mide qué zonas cambian más: lo recién pegado cambia mucho', 'Dos recompresiones seguidas'],
    ['Tabla de cuantización', 'Los 64 divisores de quien guardó el archivo', 'Guardar de nuevo con otra app'],
  ], [3, 6, 3.5], { primeraNegrita: true }),
  P('Un fraude bien hecho suele enviarse después por correo o mensajería, imprimirse o volver a escanearse. Cada uno de esos pasos uniformiza las huellas en todo el documento. Lo que sobrevive a un cambio global es lo **relativo**: si una zona sigue sin parecerse a sus vecinas después de que todas fueron tratadas igual, esa diferencia sí informa.'),

  H1('5. Comparación contextual: ¿se parece a sus vecinas?'),
  P('La idea propia del proyecto cabe en una pregunta: no «¿esta cifra parece alterada?» sino «**¿esta cifra se parece a las demás cifras del mismo documento?**». Un cambio de captura afecta a todas por igual; una alteración, solo a una.'),
  ...tabla(['Pieza', 'Explicación'], [
    ['Región de texto', 'Una palabra o cifra, encontrada separando la tinta del papel'],
    ['Indicio', 'Un número que describe la región: energía de alta frecuencia, ruido residual, rejilla, intensidad de tinta, fondo, grosor de trazo'],
    ['Pares', 'Las 12 regiones del mismo documento más parecidas en tamaño de letra y fondo'],
    ['Mediana', 'El valor del medio de los pares: una cifra alterada no la arrastra, a diferencia del promedio'],
    ['MAD', 'La mediana de las distancias a la mediana: la «desviación» robusta'],
    ['z robusto', 'Cuántas MAD se aleja la región de sus pares: 1 es normal, 6 o más es una anomalía clara'],
  ], [2.5, 9.5], { primeraNegrita: true }),
  ...fig('t4_contexto', 'El TOTAL frente a sus pares antes y después de un reenvío: el z se mantiene.'),
  P('Ejemplo del equipo: si el ruido de las demás cifras ronda 2,2 y el del TOTAL es 6,8, el z sale alrededor de 21. Si el recibo se reenvía por WhatsApp y todo el ruido sube, la mediana sube con él y el z apenas cambia. Esa estabilidad es lo que se busca.'),
  H2('5.1 Dónde se coloca el contexto'),
  P('El equipo comparó tres maneras de combinar la red con el contexto y eligió la **D**: el contexto actúa después de la red, solo sobre las regiones que ella señaló, para reordenarlas. Ponerlo antes, como un canal más de entrada (C), restó entre 0,04 y 0,09 de acierto de localización en las pruebas con DocTamper.'),
  ...fig('t5_tuberias', 'Las tres tuberías evaluadas por el equipo; ForenseDOC usa la D (rescore α = 0,5).'),
  ...nota('¿Para qué sirve en ForenseDOC?', 'El paso 6 de la Capa 4 (módulo 2) calcula el contexto de cada región y la reordena para que el revisor vea primero la más anómala. **No cambia la puntuación del documento**: mezclarla empeoraba el orden de los documentos (recobrado 0,355 → 0,228).', VERDE, 'F0FDF4'),

  H1('6. Redes neuronales para no especialistas'),
  P('Una red neuronal no se programa con reglas: se le muestran miles de documentos con su máscara correcta y ajusta millones de números internos hasta que su salida se parece a la respuesta. Eso es **entrenar**. Después, ante un documento nuevo, produce para cada píxel una probabilidad de estar alterado; eso es **inferir**, lo único que hace ForenseDOC.'),
  H2('6.1 Dos familias'),
  B('**Convolución (CNN).** Una lupa pequeña recorre toda la imagen aplicando la misma receta (sumar unos vecinos, restar otros). Una receta detecta bordes verticales, otra texturas. Las primeras capas ven trazos; las profundas, la estructura de la página. **ConvNeXtV2**, el esqueleto de FFDN, es una CNN moderna que llegó entrenada con millones de fotos (ImageNet) y solo hubo que afinarla.'),
  B('**Transformer.** Cada zona de la imagen pregunta a todas las demás cuánto se parece a ellas (atención). Permite relacionar el total de arriba con el subtotal de abajo, pero es más caro. Es la base de la **ASC-Former**, la alternativa evaluada.'),
  H2('6.2 FFDN, la red que usa ForenseDOC'),
  ...fig('t6_ffdn', 'Arquitectura de la red FFDN: qué entra, dónde se mezcla y qué sale.'),
  ...tabla(['Pieza', 'Qué hace', 'Analogía'], [
    ['Imagen RGB', 'Evidencia principal: colores, formas, tipografía', 'Lo que ve una persona'],
    ['DCT × tabla', 'Las frecuencias reales del JPEG, donde quedan las costuras de un pegado', 'La partitura, no la grabación'],
    ['ConvNeXtV2', 'Extrae rasgos a cuatro escalas: trazos, letras, bloques, página', 'Un equipo de lupas, de fina a gruesa'],
    ['FPH', 'Lee las frecuencias bloque a bloque, alineada con el JPEG', 'Un lector que mira bloque a bloque'],
    ['VEM', 'Decide cuánta frecuencia sumar al RGB; empieza cerrado y se abre si ayuda', 'Un grifo que se abre con cuidado'],
    ['WFE', 'Separa detalle fino y estructura gruesa y los refina por separado', 'Agudos y graves de un ecualizador'],
    ['FPN', 'Junta las escalas y dibuja la probabilidad de cada píxel', 'El dibujante final'],
  ], [2.2, 6.3, 3.5], { primeraNegrita: true }),
  P('La alternativa **ASC-Former** combina dos transformers con tres dominios forenses (DCT, ruido SRM y ELA) mediante un «jurado» que da más voz al testigo más fiable en cada punto. Evaluada sobre las mismas 600 imágenes, logró un recobrado documental de 0,355 frente a 0,41–0,45 de la FFDN; por eso FFDN quedó como la red de la v1 y la ASC-Former como candidata a un futuro ensamble.'),
  ...nota('Lo que se subió al sistema', [
    'Los pesos de la red afinada por el equipo (`capa4_rtm_B_ffdn.pth`, 2 000 iteraciones sobre recibos reales RTM) y el archivo de calibración `calibracion_capa4.json`.',
    'El código oficial de la red, sin modificar, verificado por SHA-256 al cargarlo.',
    'La red corre en la GPU RTX 5060 de la laptop con PyTorch y CUDA 12.8: una boleta tarda 1 a 3 segundos.',
  ], VIOLETA, 'F5F3FF'),

  H1('7. Del mapa de probabilidad al veredicto'),
  P('La red no entrega una respuesta sino un **mapa**: un número entre 0 y 1 por píxel. Convertirlo en algo útil para el revisor es trabajo del módulo 4.'),
  B('**Temperatura (0,9).** Ajusta las probabilidades para que un 70 % signifique de verdad acertar 7 de cada 10 veces.'),
  B('**Umbral de píxel (0,65).** Por encima, el píxel se marca como sospechoso.'),
  B('**Regiones.** Los píxeles marcados que se tocan forman manchas; cada una recibe una caja y una puntuación.'),
  B('**doc_score.** El documento recibe la mayor puntuación de la red entre sus regiones.'),
  B('**Umbral documental (0,849).** Si el doc_score lo alcanza, el documento va a REVISAR; si no, SIN_EVIDENCIA. La decisión final siempre es de una persona.'),
  ...fig('t7_metricas', 'Del mapa al veredicto, y los cuatro conteos con los que se mide el acierto.'),
  H2('7.1 Por qué el umbral es 0,849'),
  P('El umbral calibrado por el equipo de la Capa 4 era 0,895: dejaba pasar a revisión solo al 5 % de las boletas auténticas, pero también dejaba fuera alteraciones con puntuaciones altas. El 10-dic-2026 se decidió **bajarlo a 0,849** por considerarlo muy elevado. Con un umbral así, las pruebas del equipo sobre 336 comprobantes reales muestran que van a revisión cerca del 39 % de los alterados (antes 29 %) a cambio de un 4,8 % de auténticos (antes 2,9 %). Es una decisión de compromiso: **más detección a cambio de algo más de trabajo de revisión**, que conviene vigilar y recalibrar con boletas propias.'),
  H2('7.2 Cómo se mide si acierta'),
  P('Imagine que debe rodear con un lápiz la zona alterada. **TP** es lo que rodeó y estaba alterado; **FP**, lo que rodeó de más; **FN**, lo alterado que dejó fuera; **TN**, el fondo que correctamente no rodeó. Con el ejemplo del equipo (40, 20, 10 y 930 píxeles) se obtienen precisión 0,67, recobrado 0,80, IoU 0,57 y F1 0,73. La exactitud clásica daría 0,97 y parecería casi perfecta: por eso no se usa, porque el fondo la infla.'),
  P('Además del acierto por píxel importa la **tasa de falsas alarmas por documento**: cuántos clientes honestos serán molestados. Esa es la cifra que gobierna el umbral documental.'),

  H1('8. La aplicación que rodea a la red'),
  P('La red es el «perito», pero hace falta una oficina completa alrededor: recepción, archivo, asistente, redactor y seguridad. ForenseDOC agrega todo eso con tecnologías de uso general.'),
  ...fig('t8_pila', 'Mapa de tecnologías de ForenseDOC, de la pantalla a la tarjeta gráfica.'),
  ...tabla(['Tecnología', 'Qué es, en palabras llanas', 'Para qué la usa ForenseDOC'], [
    ['HTML, CSS y JavaScript', 'El idioma de las páginas web', 'Las pantallas del revisor y el portal de clientes, sin instalar nada'],
    ['FastAPI + Uvicorn', 'Un «recepcionista» que atiende pedidos por la red', 'La API que recibe boletas, entrega resultados y genera informes'],
    ['Pydantic', 'Un revisor de formularios', 'Valida que cada pedido traiga los datos correctos'],
    ['Tokens JWT', 'Una pulsera de acceso con fecha de vencimiento', 'Saber quién es el usuario en cada pedido sin repetir la clave'],
    ['PBKDF2', 'Una forma de guardar claves que no se pueden leer', 'Las contraseñas nunca se guardan tal cual'],
    ['SQLAlchemy + SQLite / PostgreSQL', 'Un archivador ordenado y su bibliotecario', 'Guardar análisis, validaciones, reclamos, usuarios y auditoría'],
    ['PyTorch + CUDA', 'El motor que hace los cálculos de la red en la tarjeta gráfica', 'Ejecutar la FFDN en 1–3 s por boleta'],
    ['OpenCV, NumPy, Pillow, jpeglib', 'Herramientas para leer y medir imágenes', 'Decodificar, medir nitidez, leer la DCT y dibujar las figuras'],
    ['RapidOCR (ONNX Runtime)', 'Un lector automático de texto', 'Leer importes, totales y fechas para ayudar al revisor'],
    ['Claude (Anthropic)', 'Un asistente de inteligencia artificial', 'Segunda lectura de la boleta si el OCR falla; solo recibe la imagen'],
    ['Jinja2 + ReportLab', 'Plantillas y una imprenta digital', 'Informes en HTML y PDF con evidencia y auditoría'],
    ['Docker', 'Una caja que lleva todo lo necesario para funcionar', 'Instalar el sistema igual en cualquier servidor'],
    ['pytest + ruff', 'Un inspector de calidad y un corrector de estilo', '27 pruebas automáticas y código sin hallazgos'],
  ], [3.4, 4.3, 4.3], { primeraNegrita: true }),
  ...nota('Privacidad y control humano', [
    'A Claude solo se envía la imagen de la boleta; nunca el nombre, correo, documento o motivo del cliente.',
    'Ni el OCR ni Claude cambian el veredicto del modelo: son ayudas para el revisor.',
    'Cada dictamen lo firma una persona distinta de quien pidió el análisis, y todo queda en la bitácora.',
  ], AMBAR, 'FFFBEB'),

  H1('9. Lo que el equipo envió y cómo quedó en el sistema'),
  ...tabla(['Material recibido', 'Cómo se integró'], [
    ['Especificación operativa v1 de la Capa 4', 'Un archivo de código por cada uno de los 7 pasos, con sus parámetros y errores'],
    ['Arquitectura e interfaces para integración', 'Contratos de entrada y salida, endpoints `/analizar`, `/salud` y `/version`, reglas para las Capas 5 y 6'],
    ['Informe técnico integral', 'Código ordenado en las seis capas'],
    ['Artículo de localización con evidencia contextual', 'Los cuatro módulos y la comparación contextual tardía'],
    ['Comparación de los seis casos', 'Decisión de usar FFDN y el contexto después de la red'],
    ['Las tecnologías explicadas para no especialistas', 'Lenguaje de la interfaz y de este informe'],
    ['Pesos de la red y calibración', 'Carpeta `modelos/`, verificados al cargar; la calibración no se edita a mano'],
    ['Boletas de demostración', 'Pruebas de regresión y ejemplos para el equipo'],
  ], [4.5, 7.5], { primeraNegrita: true }),

  H1('10. Mapa final: qué tecnología resuelve cada parte'),
  ...fig('t10_mapa', 'Cada parte del problema con su tecnología y lo que todavía queda abierto.'),
  P('En una frase: **OpenCV y jpeglib leen y miden, PyTorch aprende, la estadística robusta juzga en relativo, la aplicación web organiza y protege, y una persona decide.**'),

  H1('Anexo. Glosario'),
  ...tabla(['Término', 'Significado'], [
    ['Píxel', 'Cada casilla de la cuadrícula de una imagen'],
    ['RGB', 'Las tres capas de color de una foto: rojo, verde y azul'],
    ['JPEG', 'Formato de foto que ahorra espacio desechando detalle fino'],
    ['DCT', 'Forma de reescribir un bloque de 8 × 8 píxeles como 64 «notas»'],
    ['Máscara', 'Imagen de ceros y unos que marca lo alterado'],
    ['Red neuronal', 'Programa que aprende de ejemplos en lugar de seguir reglas escritas'],
    ['GPU', 'Tarjeta gráfica que hace miles de cálculos a la vez'],
    ['doc_score', 'Puntuación del documento entre 0 y 1'],
    ['Umbral', 'Valor a partir del cual algo se marca: 0,65 por píxel y 0,849 por documento'],
    ['IoU, F1', 'Medidas de cuánto coincide lo marcado con lo realmente alterado'],
    ['API', 'Puerta por la que los programas se piden cosas entre sí'],
    ['OCR', 'Lectura automática de texto en una imagen'],
  ], [2.5, 9.5], { primeraNegrita: true }),
];

const doc = documento({
  titulo: 'Las tecnologías del proyecto',
  portadaHijos: portada('t0_portada', 'Las tecnologías del proyecto', 'Explicadas para no especialistas: de los píxeles a la red neuronal y a la aplicación web que lo une todo', [
    ['Sistema', 'ForenseDOC 2.4 · detección asistida de alteraciones en comprobantes'],
    ['Documento', 'Informe de tecnologías para público no especialista'],
    ['Fecha', '10 de diciembre de 2026'],
    ['Base', 'Documento del equipo (8-nov-2026), material de la Capa 4 y código del sistema'],
  ]),
  cuerpo,
});

module.exports = doc;
if (require.main === module) {
  guardar(doc, process.argv[2]).then(n => console.log('tecnologias', Math.round(n / 1024) + ' KB'));
}

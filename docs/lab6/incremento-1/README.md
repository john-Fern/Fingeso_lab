# LAB 6 · Primer incremento · T00–T04

16 de diciembre de 2026 · Rama local `feature/lab6-bryan` · Código probado `24083596f9088e81ad6da68f88e7c3a38a787998` · Área de análisis de Bryan

[Plan y riesgos](../PLAN.md) · [Requisitos](../REQUISITOS.md) · [Etapa 0](../evidencia/) · [Resultados individuales](pruebas.csv) · [Mediciones de Chromium](navegador.json)

## Qué se puede revisar

En [Nueva cubicación](http://127.0.0.1:5176/cargar), elegir un PNG o JPEG y completar el nombre. El formulario muestra una [miniatura local](carga.png). Tras subirlo se ve la [planta completa](previa.png). Presionar Analizar plano y comprobar las [cantidades y los centros](detecciones.png). Usar + y − para ampliar o reducir, arrastrar o usar las flechas con el plano enfocado y presionar Ajustar para recuperar la vista completa. El valor 1× corresponde al ajuste al área visible.

Seleccionar el ID de una fila para [centrar y resaltar el símbolo](seleccion.png). El visor activa las marcas al localizar y permite ocultarlas sin cambiar el conteo. Los círculos de color tienen tamaño visual constante. Representan centros, no dimensiones de los símbolos. Cuando faltan coordenadas se conserva la fila sin enlace de localización. La recarga vuelve al encuadre inicial y recupera el plano y los resultados por ID. [Vista móvil](movil.png) · [Caso sin componentes](vacio.png).

### Decisiones de implementación

- T00–01. `tools/lab6.py` configura los servicios locales. PostgreSQL usa lab6_local para la aplicación y lab6_pytest para pruebas. El ejecutor verifica el destino antes de recrear tablas. El ciclo de vida de TestClient se aísla en SQLite. Los casos con respuestas grabadas, dobles y validación heredada de LAB 5 permanecen identificados en el [plan del equipo](../../lab5/plan-pruebas.md).
- T02. El encabezado permite varias filas. Las columnas y tarjetas pueden reducirse, y la tabla admite desplazamiento interno.
- T03. `GET /api/projects/{id}/image` busca el proyecto en el repositorio. ServicioPlanos comprueba el directorio de carga, el formato y la legibilidad. La respuesta devuelve bytes PNG/JPEG con caché desactivada. Un ID inválido da 422. Proyecto o imagen ausentes dan 404. No se recibe una ruta del cliente. El servicio sigue siendo local y sin autenticación.
- T04. PaginaAnalisis comparte la selección entre ListaSimbolos y VisorPlano. La imagen y el SVG ocupan el mismo rectángulo. Cada cambio de tamaño recalcula la escala con ResizeObserver. El origen está arriba a la izquierda y los centros provienen del contrato sin redondear. La tabla redondea solo el texto. El visor no edita detecciones ni cambia la política de archivos temporales.

## Resultados de la ejecución final

Windows, Python 3.12.10, PostgreSQL 16.16, Node 24.14.0, Vite 8.4.1 y Chromium 149.0.7827.55. YOLO11n en CPU, cuatro hilos, [modelo y configuración originales](../../../p3_detector_ml/models/model.json). SHA-256 comprobado `48881e9266bda42244ebb418cce1618c13d1a1bc85441e7fe71100ff5f3e1ebe`.

| Grupo | Esperado | Observado | Estado |
|---|---|---|---|
| pytest, backend y sistema | Regresión y casos nuevos sin fallos | 93 aprobados, incluidos 26 con PostgreSQL. PA-21 omitido en SQLite y aprobado en PostgreSQL | Aprobado con una omisión prevista |
| pytest, detector y planos | Conservar 16 casos | 16 aprobados. Total de pytest 109 aprobados en 50,35 s | Aprobado |
| Node, RF-03/05 | Ida y vuelta, esquinas, centro fraccionario y límites de arrastre | 6 de 6. Anchos 375 y 1440, tres proporciones, zoom 1×, 2×, 4× y 16× | Aprobado |
| React y TypeScript | Compilar desde lockfile | npm ci, tsc y Vite correctos, 43 módulos | Aprobado |

La prueba de Chromium forma parte de los 93 casos. Los controles internos siguientes explican esa ejecución y los demás casos, sin sumarlos de nuevo.

| Caso y requisito | Prueba y resultado esperado | Resultado observado |
|---|---|---|
| T00 · RNF-02/05 | Denegar destinos ajenos o compartidos antes de ejecutar DDL | 5 unitarias de aislamiento aprobadas. Conexión PostgreSQL verificada contra lab6_pytest |
| U01, CP-02/03 · RF-01/02 | Rechazar vacío, un byte, corrupto, PDF, DXF y extensión falsa. L = 10 MiB | Seis 422. L−1 y L dieron 201, L+1 dio 413 |
| U02, I01, CP-01/05–10 · RF-04–07 | Conservar las predicciones de los cinco PNG y analizar JPEG | Tipos y centros de los PNG coinciden con P3-02 a menos de 0,001 px. JPEG sencillo 2/2/2 y GET idéntico |
| I02, CP-11/12/16 · RF-03–07, RNF-02 | Reiniciar solo FastAPI, comparar GET e imagen, enviar dos análisis simultáneos | Mismo JSON y bytes tras reinicio. Dos 200 y seis filas SQL. Original intacto |
| I03, CP-14 · RF-04 | Tratar pesos o copia no disponibles en pruebas aisladas | Errores controlados en la suite sin retirar pesos reales |
| CP-15 · RNF-01 | Tres análisis con CPU caliente de PNG 1920 × 1080 en menos de 120 s cada uno | 0,1733 / 0,1590 / 0,1701 s en el equipo local |
| CP-04 · RF-03, RNF-02 | Consultar antes y después. Controlar ID, archivo externo, corrupto, ausente y ruta nula | 6 casos de integración sobre SQLite y PostgreSQL. PNG/JPEG idénticos, 404 y 422 según entrada |
| S01, PF-01/02/05 · RF-03–07 | Subir, analizar, F5, reanalizar sencillo y vacío. Abrir ID inexistente | Totales 6 y 0 sin duplicados. ID inexistente con aviso. Al interrumpir la imagen se conservó la tabla y funcionó Reintentar |
| S02, PF-06 · RNF-03 | Carga y análisis sin desbordamiento de documento | 375/375 y 1440/1440 px en ambas pantallas |
| T04 · RF-03/05/07 | Comparar centros del JSON y del SVG con tolerancia de 1 px CSS tras zoom, arrastre, selección, F5 y cambio de tamaño | Desviación máxima 0,0029 px CSS. Selección centrada y conmutación verificadas. Sin excepciones JS |

Los conteos L/E/I de los cinco PNG fueron 2/2/2, 4/4/3, 10/8/6, 0/0/0 y 2/2/2. Se compara con la salida previa del detector, que omite una luminaria en el intermedio. La precisión de dibujo mide la coincidencia con las coordenadas del modelo, no el acierto del reconocimiento. En la aplicación de 5176 se consultaron además los proyectos 1, 4, 6, 9, 10 y 11. Los resultados guardados de Casa C mostraron 8/0/0 y 2/9/1. No se repitió su evaluación manual ni se distribuyen sus imágenes.

## Defectos y nuevas ejecuciones

| ID | Hallazgo y cambio | Nueva ejecución del 16/12 en 2408359 |
|---|---|---|
| D01 | Documento de 473 px a 375 px en etapa 0. Se ajustaron cabecera y columnas en c5e29b9 | Cerrado. S01 y S02 aprobados |
| D02 | Configuración incoherente entre ML, CORS y API. Se unificaron los lanzadores y se protegió el volumen existente | Cerrado para el entorno local. Clon limpio, npm ci y servicios de pruebas correctos. Sin configuración privada, el clon detectó los datos existentes y se detuvo antes de generar otra contraseña |
| D03 | Faltaba la trazabilidad de Persona 3. Se agregó en 4a6c7c6 y se vinculó a esta ejecución | Corregido en la rama. Revisión del equipo pendiente |
| D04 | Aviso de deprecación de Starlette TestClient con httpx | Abierto, riesgo bajo. Sigue el aviso, sin fallos asociados |
| D05 | La primera ejecución de Chromium falló por el bloqueo de Vite con otro servidor abierto | Caché separada en modo test. Repetición individual y suite completa aprobadas |
| D06 | El esquema permite una ruta temporal nula. Se añadió la comprobación previa en bf92d5a | 404 confirmado en ambas bases de prueba. Seis pruebas de imagen aprobadas y regresión completa correcta |
| ML01 | Persisten las omisiones conocidas en el plano intermedio y en Casa C | Sin cambios en detector. Los marcadores ayudan a revisar, sin corrección manual en este incremento |

## Reproducción

Seguir el [arranque del repositorio](../../../README.md). Para incluir Chromium usar un intérprete con Playwright y su navegador instalado. Puede ser distinto del intérprete ML. Desde la raíz y con PostgreSQL iniciado, ejecutar en PowerShell lo siguiente.

```powershell
$py = ".\.venv\Scripts\python.exe"
$env:LAB6_BROWSER_PYTHON = (Get-Command python).Source
# Solo si falta el navegador de pruebas en ese intérprete
& $env:LAB6_BROWSER_PYTHON -m pip install playwright
& $env:LAB6_BROWSER_PYTHON -m playwright install chromium
& $py tools/lab6.py test
node --test frontend/tests/visor.test.mjs
npm --prefix frontend run build
```

Sin LAB6_BROWSER_PYTHON se omite el recorrido del visor. La suite levanta React temporalmente en 15176 y FastAPI en un puerto libre. No ejecutar dos suites simultáneas sobre lab6_pytest. Los registros locales quedan en .runtime/lab6.xml, .runtime/cp15.json y .runtime/visor/. El clon de comprobación reutilizó el entorno Python y la configuración privada del contenedor de etapa 0, referenciada desde fuera del clon. No se aprovisionó un volumen PostgreSQL nuevo. La ejecución principal en 5176 usa lab6_local y no se sustituye durante las pruebas.

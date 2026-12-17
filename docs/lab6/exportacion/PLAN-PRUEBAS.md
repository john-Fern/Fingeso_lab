# Plan de pruebas · Exportación, historial y catálogo (T12 a T15)

LAB6 · Boris Troncoso · [Qué se hizo y por qué](README.md) · [Plan del equipo](../PLAN.md) · [Plan consolidado](../PLAN-PRUEBAS.md) · [Requisitos](../REQUISITOS.md)

Este plan cubre lo que agrega mi parte del LAB6: RF-12 (exportar planilla), RF-13 (catálogo), y los casos de uso «Consultar historial» y «Reexportar cubicación» del informe de cambios, más su efecto en RNF-02, RNF-03, RNF-04 y RNF-06. Usé el mismo formato que el [plan de Jon](../revision/PLAN-PRUEBAS.md) para que el plan consolidado se lea parejo. Las pruebas se ejecutaron el 17-12-2026 y los resultados están en [evidencia](evidencia/).

## 1. Estrategia

Seguí el modelo en V: cada caso sale de un requerimiento, un caso de uso o una decisión de diseño del LAB3/LAB4, y se prueba en el nivel donde el defecto aparece más fácil.

| Nivel | Qué se prueba | Dobles de prueba | Archivo |
|---|---|---|---|
| Componentes (unitarias) | ExportadorXLSX por sí solo (estructura, tipos de celda, fechas, nombre de archivo), reglas de `ServicioCubicacion.exportar`, validación y filtro del catálogo, armado del historial. En el frontend, el nombre que llega en `Content-Disposition` y las reglas de la Pantalla 05. Caja blanca | Fake (RepositorioMemoria y CatalogoMemoria) y stub de ServicioPlanos | `backend/tests/test_exportacion_unidad.py`, `frontend/tests/exportacion.test.mjs` |
| Integración | API REST + servicios + RepositorioCubicaciones + base de datos real, en SQLite y PostgreSQL 16. Se abre cada XLSX con openpyxl y se compara con `/results` | Solo el detector, con las predicciones reales de `01_sencillo` guardadas (como PA-26 a 32 y las pruebas de Jon) | `backend/tests/test_exportacion_api.py` |
| Sistema | Escenarios completos sin mirar el código: API en otro proceso, PostgreSQL, YOLO real en CPU, React en el navegador y la planilla abierta en Microsoft Excel | Ninguno | `backend/tests/test_sistema_exportacion.py`, `tools/verify_lab6_exportacion.py`, `tools/verificar_excel.ps1` |

Cada nivel tiene casos de validación (V, uso normal sacado de los casos de uso) y de defectos (D, entradas pensadas para romper el sistema). Para los de defectos usé particiones de equivalencia, valores límite y las guías de Whittaker vistas en la semana 14: forzar todos los mensajes de error, entradas que desbordan (nombres largos, límites del historial) y producir salidas inválidas (un nombre que se vuelve fórmula, un nombre de archivo con ruta).

**Criterio de término.** Cerrar cuando todos los casos críticos y altos estuvieran aprobados en PostgreSQL, no quedara un defecto de severidad media o alta abierto, y la regresión del equipo (Bryan y Jon), incluidos sus recorridos en el navegador, siguiera aprobada con mis cambios.

## 2. Priorización por riesgo

Ordené por el daño que haría la falla (semana 14). Lo peor que puede pasar en mi parte es que el proyectista presupueste con una planilla que no dice lo mismo que revisó.

| Riesgo | Qué podría salir mal | Casos |
|---|---|---|
| Crítico | La planilla trae cantidades distintas de las confirmadas, se exporta algo no revisado o un nombre se ejecuta como fórmula al abrir el archivo | EX-U03, EX-U04, EX-U08, EX-U09, EX-I01, EX-I02, EX-I04, EX-I12, EX-S01, EX-S03, EX-S04 |
| Alto | Una cubicación confirmada no se puede volver a exportar, el historial muestra pendientes, o cambiar el catálogo altera lo ya confirmado | EX-U12, EX-I05, EX-I06, EX-I07, EX-I11, EX-S02, EX-S06 |
| Medio | Entradas inválidas aceptadas (catálogo vacío, filtros), mensajes poco claros o un error de red que deja la pantalla sin salida | EX-U02, EX-U05, EX-U06, EX-U10, EX-U11, EX-U13, EX-U14, EX-I03, EX-I08, EX-I09, EX-I10, EX-S05, EX-S07 |
| Bajo | Presentación: hoja de detalle, desborde en el teléfono | EX-U01, EX-U07, EX-S08 |

## 3. Particiones y valores límite

**Estado de la cubicación (RF-12).** Probé la clase en todos sus estados, como pide Sommerville para clases con modelo de estados: solo `REVISADA` se exporta. `PENDIENTE_ANALISIS`, `PENDIENTE_REVISION`, `FALLIDA` y `CANCELADA` responden 409, cada uno con su propio mensaje, y no cambian nada.

**ID del proyecto.** Válido: 1 a 2.147.483.647 (entero de PostgreSQL). Inválidos: 0, −1, 2.147.483.648 y texto → 422; un ID válido que no existe → 404.

**Cantidades.** Tres ceros (plano vacío), claves ausentes, lo normal (2/2/2), lo corregido (1/2/3) y muchos (10/8/6). El total tiene que ser la suma exacta.

**Nombre del proyecto (texto en la celda).** Texto normal; tildes y ñ; emoji; 300 caracteres; y los que Excel interpretaría como fórmula: empieza con `=`, `+`, `-` o `@`. También caracteres de control (`\x01`, `\x07`), que no se permiten en XML.

**Nombre del archivo.** Normal, con tildes, con barras y `..` (intento de ruta), con comillas, solo símbolos, vacío, solo emoji y muy largo. Lo que no deja letras ni números cae en `cubicacion-{id}.xlsx`.

**Fecha.** Horario de verano (UTC−3), de invierno (UTC−4) y una fecha sin zona, que es como la devuelve SQLite.

**Historial: `q` y `limit`.** `q`: vacío, solo espacios (= sin filtro), mayúsculas distintas, con `%` y `_` (deben ser texto, no comodines de SQL), sin coincidencias, 100 caracteres (válido) y 101 (422). `limit`: 0 y 501 (422), 1 y 500 (válidos).

**Catálogo.** Válidas: cada categoría sola, cada par y las tres, en cualquier orden y con repetidos. Inválidas: lista vacía, texto suelto, `null`, objeto, mayúsculas (`Luminaria`), categoría ajena (`mueble`), texto vacío, número, `null` dentro de la lista, booleano, lista anidada y campos extra en el JSON. La regla de las mayúsculas es la misma que usó Jon para el tipo de símbolo.

**Content-Disposition (frontend).** `filename="…"`, `filename=…` sin comillas, `filename*=UTF-8''…` (tiene prioridad), `filename*` mal codificado, ruta con `/` o `\`, caracteres que Windows no admite, vacío, sin `filename`, cadena vacía, `null` y `undefined`.

## 4. Casos de prueba

V = validación, D = defectos. «Automatizada» es el nombre de la prueba en pytest o Node.

### 4.1 Componentes

| ID | Req. | V/D | Entrada | Salida esperada | Automatizada |
|---|---|---|---|---|---|
| EX-U01 | RF-12, RNF-06 | V | Cubicación 2/2/2 | Hojas «Cubicación» y «Detalle», encabezados Partida/Descripción/Unidad/Cantidad, unidad «un», cantidades enteras | `test_ex_u01_*` |
| EX-U02 | RF-12 | D | 0/0/0, `{}` y solo luminaria | Tres partidas siempre, con 0 en vez de celdas vacías | `test_ex_u02_*` (3) |
| EX-U03 | RF-12, RNF-04 | V | 2/2/2, 1/2/3, 10/8/6 y 9999/0/1 | Cada partida igual a la entrada y Total = suma, como número | `test_ex_u03_*` (4) |
| EX-U04 | RF-12 | D | 8 nombres (fórmulas con `=`, `+`, `-`, `@`, ñ, emoji, 300 caracteres) y uno con caracteres de control | Celda tipo texto con el nombre idéntico; los de control se quitan | `test_ex_u04_*` (9) |
| EX-U05 | RF-12 | D | Fecha en verano, invierno y sin zona | 15:30, 08:00 y 15:30 en hora de Chile, formato `dd-mm-yyyy hh:mm` | `test_ex_u05_*` (3) |
| EX-U06 | RF-12 | D | 7 nombres de la partición y uno de 180 caracteres | Nombre seguro; los sin letras caen en `cubicacion-7.xlsx`; el largo se corta sin guion final | `test_ex_u06_*` (8) |
| EX-U07 | RF-12, RNF-04 | V | Detecciones con una reclasificada, una excluida y una manual | La hoja Detalle muestra origen, estado y tipo original; las vigentes suman lo mismo que las partidas | `test_ex_u07_*` |
| EX-U08 | RF-12 | D | Los 5 estados y un proyecto inexistente | Solo REVISADA exporta; los demás lanzan EstadoNoPermitido con su mensaje y no cambian la versión; inexistente → ProyectoNoExiste | `test_ex_u08_*` (5) |
| EX-U09 | RNF-04 | V | Confirmada 2/2/2; después se dejan solo una de las seis detecciones en el fake | La planilla sigue dando 2/2/2/6 con los ítems confirmados y exportar no sube la versión | `test_ex_u09_*` |
| EX-U10 | RF-13 | V+D | 8 selecciones válidas y 12 inválidas; guardar una inválida | Válidas se ordenan y sin repetidos; inválidas → CatalogoInvalido y no se guarda nada | `test_ex_u10_*` (21) |
| EX-U11 | RF-13, RF-05 | V | Predicciones reales de `01_sencillo` con 3, 2 y 1 categoría; lista vacía | 2/2/2, 2/2/0 y 0/0/2; vacío → vacío | `test_ex_u11_*` (4) |
| EX-U12 | Historial | V | Resumen de un registro con una categoría ausente; dos proyectos confirmados en el fake, filtro y límite | Claves del contrato, ausente = 0 y total; la más reciente primero, filtro sin distinguir mayúsculas, límite 1 | `test_ex_u12_*` (2) |
| EX-U13 | RF-12 | D | 12 encabezados `Content-Disposition` (sección 3) | Nombre limpio o el de respaldo | `exportacion.test.mjs` (12) |
| EX-U14 | RF-13 | D | Selecciones de la Pantalla 05 y comparación con lo guardado | Mismas reglas que el backend; «hay cambios» solo si el conjunto es distinto | `exportacion.test.mjs` (2) |

### 4.2 Integración (cada caso en SQLite y PostgreSQL)

| ID | Req. | V/D | Entrada y pasos | Salida esperada |
|---|---|---|---|---|
| EX-I01 | RF-12, RNF-04 | V | Subir, analizar 2/2/2, confirmar y `GET /export` | 200, tipo XLSX, `attachment` con nombre, `no-store`; partidas 2/2/2/6 iguales a `/results` |
| EX-I02 | RF-12, RNF-04 | V | Escenario S03 (reclasificar, excluir, agregar), confirmar y exportar | 1/2/3/6; Detalle con 7 filas, 1 excluida y 1 manual |
| EX-I03 | RF-12 | V | Plano sin componentes, confirmar y exportar | 0/0/0/0 y hoja Detalle solo con encabezados |
| EX-I04 | RF-12 | D | IDs 0, −1, 2³¹ y texto; proyecto inexistente; exportar recién cargado, analizado sin confirmar, con análisis fallido y cancelado | 422, 404 y cuatro 409 con su mensaje; la cubicación queda igual |
| EX-I05 | Reexportar, RNF-02 | V | Confirmar, comprobar que la imagen ya da 404, cerrar las conexiones (`dispose`) y exportar de nuevo | Mismas celdas que la primera vez (salvo la fecha de generación) |
| EX-I06 | RNF-04 | D | Exportar tres veces | `/results` y la versión no cambian |
| EX-I07 | Historial | V | Cuatro proyectos: uno pendiente, «Casa A» revisada, «Casa B» revisada después y uno cancelado | Solo las dos revisadas, Casa B primero, con el JSON exacto esperado |
| EX-I08 | Historial | D | `q` en mayúsculas, `100%`, `o_a`, `_`, espacios, 100 y 101 caracteres; `limit` 0, 1, 500 y 501 | Filtro sin distinguir mayúsculas y con `%`/`_` literales; espacios = sin filtro; límites 1 y 500 válidos; 0, 501 y 101 caracteres → 422 |
| EX-I09 | RF-13 | V+D | Catálogo por defecto; guardar dos; 8 cuerpos inválidos | Las tres habilitadas al inicio; el cambio persiste; cada inválido → 422 y el catálogo sigue igual |
| EX-I10 | RF-13, RF-05/06 | V | Deshabilitar interruptor, analizar; habilitarlo y reanalizar | 2/2/0 y luego 2/2/2 |
| EX-I11 | RF-13, RNF-04 | D | Confirmar 2/2/2, deshabilitar dos categorías y consultar | `/results`, historial y planilla iguales que antes; un análisis nuevo da 0/2/0 |
| EX-I12 | RF-12 | D | Proyecto llamado `=HYPERLINK("http://ejemplo.cl";"Ñuñoa")` | Celda de texto con el nombre exacto; archivo `cubicacion-{id}-hyperlink-http-ejemplo-cl-nunoa.xlsx` |

### 4.3 Sistema (caja negra)

Escenario de uso de «Exportar cubicación a planilla»: «El proyectista confirmó la cubicación de una casa sencilla y la descarga para armar el presupuesto. Una semana después la busca en el historial y la vuelve a descargar. Mientras tanto, el administrador dejó fuera los interruptores porque ese proyecto los cotiza aparte».

| ID | Req. | V/D | Pasos | Resultado esperado |
|---|---|---|---|---|
| EX-S01 | RF-12, historial, reexportar, RNF-02/04 | V | Por HTTP contra la API real: confirmar tres cubicaciones (2/2/2 sin cambios, 1/2/3 corregida y 0/0/0 vacía), exportarlas, reiniciar la API (otro proceso), buscarlas en el historial y reexportarlas | Partidas iguales a `/confirm`; tras el reinicio el historial las lista en orden y la reexportación es idéntica celda por celda; `item_cubicacion` y `ruta_temporal` nula en PostgreSQL |
| EX-S02 | RF-13 | V | Confirmar 2/2/2, guardar el catálogo sin interruptores y analizar el mismo plano con YOLO real; restaurar | El análisis nuevo da 2/2/0; la confirmada sigue en 2/2/2; restaurado vuelve a 2/2/2 |
| EX-S03 | RNF-06 | V | Abrir las tres planillas de EX-S01 en Microsoft Excel (automatizado con `verificar_excel.ps1`) | Dos hojas; nombre sin fórmula; Luminaria/Enchufe/Interruptor/Total iguales a la API y como números; filas de Detalle = símbolos |
| EX-S04 | RF-12 | V | En el navegador: subir `01_sencillo.png`, analizar, confirmar en el diálogo y presionar «Descargar planilla (XLSX)» | Se descarga `cubicacion-{id}-ex-s04-casa-sencilla.xlsx` con lo mismo que la tabla de la pantalla |
| EX-S05 | RF-12, RNF-03 | D | Antes de confirmar: no hay botón y `GET /export` da 409. Después: cortar la red al descargar y reintentar | Mensaje «Confirma la revisión…»; error visible junto al botón; el reintento descarga y la versión no cambia |
| EX-S06 | Historial, reexportar | V+D | Ir a Historial desde el menú, buscar «ex-s04 casa», buscar algo inexistente, «Ver todas», descargar desde la fila y abrir el proyecto | Primera fila con 2/2/2/6; filtro con 1 fila; «Sin coincidencias»; planilla 2/2/2/6; vista de solo lectura sin selectores ni visor |
| EX-S07 | RF-13, RNF-03 | V+D | En Catálogo: desmarcar y Cancelar; desmarcar las tres; guardar sin interruptores, F5, analizar el plano | Cancelar no envía nada; con ninguna aparece el aviso y Guardar se desactiva; tras F5 sigue sin interruptores; el análisis da 2/2/0 y la Pantalla 02 avisa. Al final se restaura |
| EX-S08 | RNF-03 | D | Pantallas 03, 04 y 05 a 375 px | Sin desborde horizontal del documento (`scrollWidth` = 375) |

## 5. Resultados de la ejecución

Se ejecutó todo el 17-12-2026 en Windows 11 con PostgreSQL 16.16, YOLO11n en CPU, Edge 159 y Excel 16. El registro completo, con las siete ejecuciones, está en [regresion.txt](evidencia/regresion.txt) y el detalle por caso de la regresión final en [pruebas.csv](evidencia/pruebas.csv).

| Nivel | Casos | Pruebas automatizadas | Resultado en la regresión final |
|---|---|---|---|
| Componentes | EX-U01 a EX-U14 | 62 en pytest + 14 en Node | 76 de 76 aprobadas |
| Integración | EX-I01 a EX-I12 | 20 en SQLite + 20 en PostgreSQL | 40 de 40 aprobadas |
| Sistema | EX-S01 a EX-S08 | 4 | 3 aprobadas; EX-S03 aprobada en la ejecución 4 y omitida en la final (D12) |

| Caso | Resultado | Evidencia |
|---|---|---|
| EX-U01 a EX-U12 | Aprobados (62/62) | `test_exportacion_unidad.py` |
| EX-U13, EX-U14 | Aprobados (14/14) | `exportacion.test.mjs` |
| EX-I01 a EX-I07, EX-I09 a EX-I12 | Aprobados en SQLite y PostgreSQL | `test_exportacion_api.py` |
| EX-I08 | Aprobado tras corregir la entrada del caso (ver sección 6) | `test_exportacion_api.py` |
| EX-S01 | Aprobado: 2/2/2/6, 1/2/3/6 y 0/0/0/0 iguales antes y después de reiniciar la API; `ruta_temporal` nula | [sistema.json](evidencia/sistema.json), [sencilla](evidencia/sencilla.xlsx), [corregida](evidencia/corregida.xlsx), [vacia](evidencia/vacia.xlsx) |
| EX-S02 | Aprobado: 2/2/0 sin interruptores, la confirmada sigue en 2/2/2, restaurado 2/2/2 | `test_sistema_exportacion.py` |
| EX-S03 | Aprobado en la ejecución 4: Excel 16 leyó las tres planillas igual que la API, como números y con el nombre como texto | [excel.json](evidencia/excel.json) |
| EX-S04 | Aprobado: `cubicacion-1-ex-s04-casa-sencilla.xlsx` con 2/2/2/6 | [Captura 08](evidencia/08_pantalla03_descarga.png), [navegador.json](evidencia/navegador.json) |
| EX-S05 | Aprobado: 409 «Confirma la revisión antes de exportar la planilla.»; sin red, error visible y reintento correcto | [Captura 09](evidencia/09_descarga_sin_conexion.png) |
| EX-S06 | Aprobado: primera fila 2/2/2/6, filtro, «Sin coincidencias», reexportación y solo lectura | [Captura 10](evidencia/10_historial.png) |
| EX-S07 | Aprobado: Cancelar no guarda, catálogo vacío bloqueado, tras F5 sin interruptores, análisis 2/2/0 con aviso | [Capturas 11 a 13](evidencia/) |
| EX-S08 | Aprobado tras D11: 375 px en las Pantallas 03, 04 y 05 | [navegador.json](evidencia/navegador.json) |

La regresión completa del equipo sobre el código entregado terminó con **315 aprobadas, 4 omitidas y 0 fallidas** (357,84 s). Las omitidas son tres casos que solo aplican a PostgreSQL en su variante SQLite, y EX-S03. Los recorridos del navegador de Bryan (visor) y de Jon (revisión) siguieron aprobados con mis cambios en la Pantalla 02/03 y en el encabezado.

![Pantalla 02 · análisis con el catálogo sin interruptores (EX-S07)](evidencia/13_analisis_sin_interruptores.png)

## 6. Defectos y ciclo de corrección

| ID | Cómo apareció | Severidad | Corrección | Nueva ejecución |
|---|---|---|---|---|
| D11 | EX-S08: la Pantalla 04 medía 682 px de ancho en 375 px. El texto oculto para lectores de pantalla de la última columna (`position: absolute`) se ubicaba respecto de la página y escapaba del panel con desplazamiento. [Detalle](evidencia/D11_antes.txt) | Media (RNF-03) | `position: relative` en `.historial__panel` | Ejecución 5: EX-S04 a S08 aprobados (375/375/375) y regresión final |
| D12 | Regresión completa (ejecución 6): Excel rechazó la llamada `Quit` (0x800AC472); como el error ocurría al cerrar, el script no alcanzaba a cerrar Excel y quedaban procesos abiertos | Baja (ambiente) | El script reintenta las llamadas mientras Excel está ocupado, un fallo al cerrar ya no oculta lo leído, siempre cierra el Excel que abrió y la prueba muestra el error. Desde ahí Excel rechazó las llamadas al iniciar en tres intentos, sin alertas registradas por Office | No se pudo repetir en este equipo. Queda abierto; la ejecución 4 aprobada es la evidencia de RNF-06 |

También fallaron dos cosas que **no** son defectos del sistema:

- **EX-I08 (error del caso).** Esperaba que buscar «l_» no encontrara nada, pero «Local_2» contiene «l_» tal cual, así que la API respondió bien. La idea del caso era comprobar que «_» no funciona como comodín de SQL; para eso la entrada correcta es «o_a», que solo coincidiría con «oca» si «_» fuera comodín. Igual que le pasó a Jon con RV-S07: la salida esperada hay que calcularla desde el requerimiento, y el caso se revisa igual que el código.
- **Recorrido del visor de Bryan en la ejecución 6.** El intérprete con Playwright no tenía instalado su Chromium. Se instaló y en la regresión final pasó.

## 7. Cómo repetir las pruebas

Con PostgreSQL de pruebas arriba (`python tools/lab6.py db`):

```powershell
$py = ".\.venv\Scripts\python.exe"
$env:LAB6_BROWSER_PYTHON = "C:\ruta\a\python-con-playwright.exe"   # activa EX-S04 a EX-S08 (y los de Bryan y Jon)
$env:LAB6_CHROME = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"   # opcional: Chrome o Edge instalado
$env:LAB6_EXCEL = "1"                                               # activa EX-S03, requiere Microsoft Excel
& $py tools/lab6.py test                                            # toda la regresión
node --test frontend/tests/visor.test.mjs frontend/tests/revision.test.mjs frontend/tests/exportacion.test.mjs
```

Sin esas variables se omiten solo los casos que las necesitan. Las planillas, capturas y registros quedan en `.runtime/exportacion/`; los que se entregan están copiados en [evidencia](evidencia/).

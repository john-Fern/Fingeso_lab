# Plan de pruebas · Revisión de la cubicación (T05 a T11)

LAB6 · Jonathan Fernández · [Qué se hizo y por qué](README.md) · [Plan del equipo](../PLAN.md) · [Requisitos](../REQUISITOS.md)

Este plan cubre los requerimientos que agrega mi parte del LAB6: RF-08 (reclasificar), RF-09 (excluir), RF-10 (agregar faltante) y RF-11 (confirmar), más su efecto en RF-06, RNF-02 y RNF-04. Todos salen del CU-03 «Revisar y confirmar cubicación». Las pruebas se diseñaron con las técnicas de las semanas 13 y 14 y se ejecutaron el 16-12-2026. Los resultados están en [evidencia](evidencia/).

## 1. Estrategia

Seguí el modelo en V visto en clase: cada caso se deriva de un requerimiento o de una decisión de diseño, y se prueba en el nivel donde un defecto se encuentra más fácil.

| Nivel | Qué se prueba | Dobles de prueba | Archivo |
|---|---|---|---|
| Componentes (unitarias) | Reglas de ServicioCubicacion, conteo de vigentes y conversión del clic a píxeles del plano. Caja blanca | Fake (RepositorioMemoria), stub y mock de ServicioPlanos | `backend/tests/test_revision_unidad.py`, `frontend/tests/revision.test.mjs` |
| Integración | API REST + ServicioCubicacion + RepositorioCubicaciones + base de datos real, en SQLite y PostgreSQL 16 | Solo el detector, con las predicciones reales guardadas (como PA-26 a 32) | `backend/tests/test_revision_api.py` |
| Sistema | Escenario completo desde el navegador, sin mirar el código. API en otro proceso, PostgreSQL y YOLO real en CPU | Ninguno | `backend/tests/test_sistema_revision.py`, `tools/verify_lab6_revision.py` |

Cada nivel tiene casos de validación (V, uso normal tomado del CU-03) y casos de defectos (D, entradas pensadas para romper el sistema). Para los de defectos usé particiones de equivalencia, valores límite y las guías de Whittaker: forzar cada mensaje de error, repetir la misma entrada y producir salidas inválidas.

**Criterio de término.** Decidí cerrar cuando todos los casos críticos y altos estuvieran aprobados en PostgreSQL, no quedara ningún defecto de severidad alta abierto y la regresión del equipo (pruebas de Bryan y Boris) siguiera aprobada.

## 2. Priorización por riesgo

Ordené los casos según el daño que haría la falla, que es el criterio que propone la semana 14. Primero se ejecutaron los críticos.

| Riesgo | Qué podría salir mal | Casos |
|---|---|---|
| Crítico | La planilla o el historial reciben cantidades distintas de las que el proyectista vio, o se pierde una revisión | RV-U05, RV-U08, RV-U09, RV-I09, RV-I11, RV-I12, RV-I16, RV-S01, RV-S07 |
| Alto | Se pierden datos del LAB5 al migrar, una edición pisa otra o un reanálisis borra correcciones | RV-U02, RV-U03, RV-U04, RV-U07, RV-U10, RV-I01, RV-I02, RV-I07, RV-I08, RV-I14, RV-I15, RV-S02, RV-S03 |
| Medio | Entradas inválidas aceptadas o mensajes poco claros | RV-U01, RV-U06, RV-I03 a RV-I06, RV-I10, RV-I13, RV-S04, RV-S05 |
| Bajo | Detalles de presentación | RV-S06 |

## 3. Particiones y valores límite

**Tipo de símbolo (RF-08 y RF-10).** Válidas: `luminaria`, `enchufe`, `interruptor`. Inválidas: otra palabra (`mueble`), vacío, otra mayúscula (`Luminaria`, `ENCHUFE`), espacios, `null`, número y lista. El caso de las mayúsculas salió al armar las particiones: la ERS no dice si se aceptan, así que lo dejé como inválido y coincide con el catálogo del LAB5.

**Punto agregado (RF-10).** El dominio válido es 0 ≤ x ≤ ancho y 0 ≤ y ≤ alto del plano. Probé los cuatro bordes y las cuatro esquinas (válidos), el valor inmediatamente afuera de cada borde (−0,001 y ancho + 0,001), y también NaN, infinito y booleanos. En la API se repite con el PNG real de 640 × 480.

**Versión (concurrencia).** Igual a la vigente es válida, anterior o posterior se rechaza con 409.

**Estado de la cubicación.** Probé la clase en todos sus estados, como pide Sommerville para las clases con modelo de estados: solo `PENDIENTE_REVISION` admite cambios y los otros cuatro responden 409 con su propio mensaje.

## 4. Casos de prueba

V = validación, D = defectos. «Automatizada» es el nombre de la prueba en pytest o Node. Todos los casos se ejecutaron el 16-12-2026 (ver [pruebas.csv](evidencia/pruebas.csv)).

### 4.1 Componentes

| ID | Req. | V/D | Entrada | Salida esperada | Resultado | Automatizada |
|---|---|---|---|---|---|---|
| RV-U01 | RF-08, RF-10 | D | 3 tipos válidos y 7 inválidos | Válidos pasan; inválidos lanzan DatosInvalidos | Aprobado (10/10) | `test_rv_u01_*` |
| RV-U02 | RF-10 | D | Plano 100 × 50: bordes, esquinas, ±0,001 afuera, NaN, ∞, `True`, sin plano | Bordes válidos; afuera y no numéricos → 422; sin plano → 409 | Aprobado (15/15) | `test_rv_u02_*` |
| RV-U03 | RF-11 | D | Los 5 estados | Solo PENDIENTE_REVISION es editable, cada otro con su mensaje | Aprobado (5/5) | `test_rv_u03_*` |
| RV-U04 | RNF-04 | D | Versión 5 contra 4, 5 y 6 | Solo 5 pasa | Aprobado | `test_rv_u04_version` |
| RV-U05 | RF-06, RNF-04 | V+D | 6 símbolos con 1 excluido; lista vacía; todos excluidos; cubicación revisada con ítems 1/2/3 | 1/2/2; 0/0/0; 0/0/0; usa los ítems guardados | Aprobado (3/3) | `test_rv_u05_*` |
| RV-U06 | RF-08 a RF-10 | V | Sin cambios, reclasificada, excluida, manual, reclasificada y excluida | 0, 1, 1, 1 y 1 corrección | Aprobado | `test_rv_u06_correcciones` |
| RV-U07 | RF-08 a RF-10 | V+D | Reclasificar, mismo tipo, excluir dos veces, reclasificar una excluida, IDs inexistentes, agregar en el borde y afuera | Conserva ID y coordenadas; repetir no cambia la versión; excluida → 409; 404 y 422 según el caso | Aprobado (6/6) | `test_rv_u07_*` |
| RV-U08 | RF-11 | V+D | Confirmar 2/2/2; confirmar sin análisis y tras fallo; cancelar | Ítems 2/2/2, copia retirada y estado final; los demás 409 | Aprobado (3/3) | `test_rv_u08_*` |
| RV-U09 | RNF-02 | D | Mock que falla al borrar; reintento; archivo fuera de la carpeta de cargas | La confirmación no se pierde y la copia queda pendiente; el reintento la borra una vez; el original del usuario no se toca | Aprobado (3/3) | `test_rv_u09_*` |
| RV-U10 | RF-10 | D | Clic en bordes y a 0,5 px afuera, 3 tamaños de plano, 2 anchos, zoom 1× a 16× | Ida y vuelta exacta (< 1e-8 px); afuera → null | Aprobado (7/7) | `revision.test.mjs` |

### 4.2 Integración (cada caso en SQLite y PostgreSQL)

| ID | Req. | V/D | Entrada y pasos | Salida esperada | Resultado |
|---|---|---|---|---|---|
| RV-I01 | T05, RNF-05 | V | Base con el esquema del LAB5 y 2 detecciones; aplicar la migración dos veces | Columnas nuevas, filas intactas con origen `auto`, la segunda vez no hace nada, el estado CANCELADA se puede usar | Aprobado |
| RV-I02 | T05 | D | Migración que falla a la mitad (solo PostgreSQL) | Se revierte entera: sin columna nueva ni registro de versión | Aprobado |
| RV-I03 | RF-08, RNF-04 | V | PATCH luminaria → enchufe | 200, 1/3/2, mismo ID y centro, GET idéntico | Aprobado |
| RV-I04 | RF-08, RF-09 | D | 10 cuerpos inválidos (ambos campos, ninguno, tipo ajeno, mayúsculas, booleano como texto o número, versión 0 o texto, campo extra) e IDs fuera de rango o de otro proyecto | 422 o 404 y la cubicación sin cambios | Aprobado (22/22) |
| RV-I05 | RF-09, RF-06 | V+D | Excluir, repetir, restaurar; excluir los 6 y confirmar | 5, 5, 6; la excluida sigue en la lista; todo excluido confirma 0/0/0 | Aprobado |
| RV-I06 | RF-10 | D | Plano sin detecciones: (−0,5; 10), (640,5; 10), (10; 481), `Infinity`, y la esquina (640; 480) | Cuatro 422 y la esquina 201 con origen manual | Aprobado |
| RV-I07 | RF-10 | D | Mismo POST dos veces (doble envío) | 201 y 409; una sola fila manual | Aprobado |
| RV-I08 | RNF-04 | D | PATCH con una versión ya superada | 409 «Recarga…»; el cambio anterior se mantiene | Aprobado |
| RV-I09 | RF-08 a RF-11, RNF-02/04 | V | Escenario S03: reclasificar, excluir, agregar y confirmar | 1/2/3 con 7 símbolos; ítems en la base iguales a la respuesta; copia borrada; imagen 404; editar, reanalizar y reconfirmar → 409 | Aprobado tras D09 |
| RV-I10 | RF-11 | D | Confirmar sin analizar y un proyecto inexistente | 409 y 404 | Aprobado |
| RV-I11 | RF-11, RNF-02 | D | Falla al guardar la confirmación | Rollback: sigue pendiente, sin ítems, la copia existe | Aprobado |
| RV-I12 | RNF-02 | D | Falla al borrar la copia, luego reintento | Confirmada igual; la copia queda pendiente; el reintento la retira | Aprobado |
| RV-I13 | T11 | V+D | Cancelar y luego editar, confirmar y analizar | cancelled y tres 409 | Aprobado |
| RV-I14 | T06 | D | Reanalizar sin correcciones, con una corrección y con `discard_changes=true` | 200, 409 sin cambios, 200 con 0 correcciones | Aprobado |
| RV-I15 | RNF-02 | D | Ruta que apunta fuera de la carpeta de cargas | El archivo sigue intacto | Aprobado |
| RV-I16 | RF-11 | D | Dos confirmaciones al mismo tiempo (PostgreSQL, FOR UPDATE) | Una ok y otra EstadoNoPermitido; 3 ítems, no 6 | Aprobado |

### 4.3 Sistema (caja negra, desde la interfaz)

Escenario de uso del CU-03: «El proyectista analiza el plano de una casa sencilla. El modelo detecta 2 luminarias, 2 enchufes y 2 interruptores, pero una luminaria en realidad es un enchufe, un enchufe está repetido y falta un interruptor. Corrige todo sobre el plano, revisa el resumen y confirma».

| ID | Req. | V/D | Pasos | Resultado esperado | Resultado obtenido |
|---|---|---|---|---|---|
| RV-S01 | RF-08 a RF-11, RF-06/07 | V | Subir `01_sencillo.png`, analizar con YOLO, cambiar una luminaria a enchufe, excluir un enchufe, agregar un interruptor con clic en (320, 420), F5, confirmar, F5 | 2/2/2 → 1/3/2 → 1/2/2 → 1/2/3; 7 marcadores (1 cuadrado); se mantiene tras F5; queda Revisada, sin selectores ni visor | Aprobado. Punto guardado (319,1; 419,7), dentro de los 3 px de tolerancia. [Capturas 01 a 04](evidencia/) |
| RV-S02 | T06 | D | Excluir, «Volver a analizar» → «Mantener correcciones»; repetir → «Descartar y analizar» | La primera vez no cambia nada; la segunda vuelve a 2/2/2 sin correcciones | Aprobado. [Captura 05](evidencia/05_dialogo_reanalizar.png) |
| RV-S03 | RNF-04 | D | Mismo proyecto en dos pestañas; la A excluye, la B reclasifica con la versión vieja | B recibe 409, avisa y muestra 2/1/2 de A | Aprobado. [Captura 06](evidencia/06_conflicto_dos_pestanas.png) |
| RV-S04 | RF-11 | D | Abrir «Confirmar revisión», luego «Volver a revisar» y Escape | El diálogo muestra 1/2/3 y cerrarlo no cambia el estado | Aprobado. [Captura 03](evidencia/03_dialogo_confirmar.png) |
| RV-S05 | RF-10, T11 | D | Doble clic al agregar; clic fuera de la imagen; cancelar la cubicación | Un solo símbolo manual; sin cambio; Cancelada y reanálisis 409 | Aprobado. [Captura 07](evidencia/07_cancelada.png) |
| RV-S06 | RNF-03 | D | Pantalla en revisión y revisada a 375 px | Sin desborde horizontal (scrollWidth = 375) | Aprobado (375 y 375) |
| RV-S07 | RF-08 a RF-11, RNF-02/04 | V | El mismo escenario por HTTP; reiniciar la API (otro proceso) y consultar | Igual JSON tras el reinicio; `item_cubicacion` 1/2/3 y `ruta_temporal` nula en PostgreSQL | Aprobado |

## 5. Defectos y ciclo de corrección

| ID | Cómo apareció | Severidad | Corrección | Nueva ejecución |
|---|---|---|---|---|
| D07 | Al ampliar el contrato (T05) fallaron 8 pruebas del equipo que exigían exactamente las claves del LAB5. [Salida](evidencia/D07_antes.txt) | Media | Las aserciones ahora piden las claves nuevas con su valor esperado (`origin` auto, `excluded` falso, `corrections` 0). No se relajaron | 107 aprobadas en la ejecución 2 y 209 en la regresión final |
| D08 | `test_ml_fixtures` compara bytes de PNG y en Linux da otros bytes. Falla también en `main` sin mis cambios | Baja (ambiente) | No corregido. Es del área de análisis de Bryan y en Windows pasa | Sigue fallando solo en Linux. Informado al equipo |
| D09 | RV-I09: `/confirm` devolvía la fecha con zona horaria y `/results` sin ella. Rompía RNF-04. [Salida](evidencia/D09_antes.txt) | Alta | `fecha_iso` en `services/respuesta.py` deja toda fecha en UTC | RV-I09 aprobado en SQLite y PostgreSQL |
| D10 | En las capturas de RV-S01 se vio que al agregar un símbolo el visor saltaba a 2× y que la fecha quedaba como «p. m..» | Baja | Ya no se selecciona el símbolo nuevo y se reordenó el texto | RV-S01 a RV-S06 aprobados de nuevo (ejecución 6) |

También hubo un error en un caso de prueba que no es un defecto del sistema. RV-S07 pedía agregar un interruptor en y = 600, pero el plano mide 640 × 480. La API respondió 422, que es lo correcto según RF-10. Esto confirma lo visto en clase: la salida esperada se calcula desde el requerimiento y no desde lo que muestra el programa. Corregí la entrada y el caso pasó.

## 6. Cómo repetir las pruebas

Con PostgreSQL de pruebas arriba (`python tools/lab6.py db`):

```powershell
$py = ".\.venv\Scripts\python.exe"
$env:LAB6_BROWSER_PYTHON = (Get-Command python).Source   # Python con Playwright
& $py tools/lab6.py test                                 # toda la regresión, incluida la revisión
node --test frontend/tests/visor.test.mjs frontend/tests/revision.test.mjs
```

Sin `LAB6_BROWSER_PYTHON` se omite solo el recorrido del navegador. Las capturas y el registro quedan en `.runtime/revision/`.

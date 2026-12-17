# Plan de pruebas consolidado · LAB6

Equipo: Bryan Alcarruz, Jonathan Fernández y Boris Troncoso · 17-12-2026 · [Documento técnico final](DOCUMENTO-FINAL.md) · [Plan de trabajo](PLAN.md) · [Requisitos](REQUISITOS.md)

Este plan reúne las pruebas de todo el sistema al cierre del LAB6. Cada integrante diseñó y ejecutó los casos de su parte con el mismo formato; aquí se juntan la estrategia, la prioridad por riesgo, la trazabilidad con los requerimientos, la ejecución final y el ciclo de defectos. El detalle de cada caso sigue en el plan de cada parte:

| Parte | Requerimientos | Casos | Plan detallado |
|---|---|---|---|
| Carga, validación y resultados (LAB5) | RF-01, RF-02, RF-05 a RF-07, RNF-04 | PP-01–09, PA-01–32, PI-01–06, PD-11–13, PF-01–06 | [docs/lab5/plan-pruebas.md](../lab5/plan-pruebas.md) |
| Cierre ML y adaptadores (Bryan, T16–T19) | RF-04, RF-05, RF-06, RNF-01 | ML-F01–05 | [Informe independiente](ml/final/README.md) y [adaptadores](ml/adaptadores.md) |
| Primer incremento, análisis y visor (Bryan, T00–T04) | RF-01 a RF-07, RNF-01/02/03/05 | U01, U02, I01–I03, S01, S02, CP-01–16, visor | [incremento-1](incremento-1/README.md) y [línea base](PLAN.md#plan-de-pruebas-y-riesgo--línea-base-de-etapa-0) |
| Revisión de la cubicación (Jon, T05–T11) | RF-06, RF-08 a RF-11, RNF-02/03/04 | RV-U01–U10, RV-I01–I16, RV-S01–S07 | [revision/PLAN-PRUEBAS.md](revision/PLAN-PRUEBAS.md) |
| Exportación, historial y catálogo (Boris, T12–T15) | RF-12, RF-13, historial, reexportar, RNF-02/03/04/06 | EX-U01–U14, EX-I01–I12, EX-S01–S08 | [exportacion/PLAN-PRUEBAS.md](exportacion/PLAN-PRUEBAS.md) |

## 1. Estrategia

Seguimos el modelo en V visto en clase: cada caso nace de un requerimiento, un caso de uso o una decisión de diseño, y se ejecuta en el nivel donde el defecto se encuentra más fácil.

| Nivel | Qué se prueba | Dobles de prueba | Herramientas |
|---|---|---|---|
| Componentes (unitarias) | Reglas de los servicios, conteo, validación de archivos, catálogo, exportador XLSX y funciones puras del frontend (visor, descarga, catálogo). Caja blanca | Fakes (repositorios en memoria), stubs y mocks de ServicioPlanos | pytest, `node --test` |
| Integración | API REST + servicios + repositorio + base real. Cada caso corre en SQLite y en PostgreSQL 16 | Solo el detector, reemplazado por las predicciones reales guardadas de los planos de prueba | pytest con TestClient |
| Sistema | Escenarios completos como los haría el usuario, sin mirar el código. API en otro proceso, PostgreSQL, YOLO11n real en CPU, React en el navegador y la planilla en Excel | Ninguno | pytest, Playwright (Chromium/Edge), Excel por COM |

Cada nivel tiene casos de **validación** (uso normal, sacado de los casos de uso) y de **defectos** (entradas para romper el sistema). Para los de defectos usamos particiones de equivalencia, valores límite y las guías de Whittaker: forzar todos los mensajes de error, repetir entradas, provocar desbordes y salidas inválidas.

**Datos de prueba.** Cinco planos sintéticos con resultado conocido (`tests/fixtures/ml`: sencillo 2/2/2, intermedio, muchos componentes, sin componentes y distractores) y sus predicciones reales guardadas, más archivos inválidos para la carga (vacío, corrupto, PDF, DXF, extensión falsa, 10 MiB ± 1 byte).

**Ambiente.** Windows 11, Python 3.12, PostgreSQL 16 en Docker (base `lab6_pytest`, separada de la de la aplicación y protegida por las pruebas de aislamiento de T00), Node 24, Vite 8, YOLO11n en CPU con los pesos del repositorio.

**Criterio de término.** Todos los casos críticos y altos aprobados en PostgreSQL, ningún defecto de severidad media o alta abierto, y la regresión completa del equipo aprobada sobre el código final.

**Estado del criterio al integrar ML.** El criterio de término sigue pendiente. ML01 conserva severidad alta para las cantidades. RV-S01 verifica la corrección manual y ML-F05 mide los errores de detección. Estas pruebas documentan la mitigación y el riesgo residual. Además, la regresión integrada omitió EX-S03, un caso crítico con evidencia previa en Excel 16. Para acreditar el cumplimiento íntegro se debe resolver ML01 y repetir la regresión con EX-S03 habilitada en un equipo con Excel. EX-C01 aporta evidencia independiente de Calc.

## 2. Priorización por riesgo

Ordenamos por el daño que haría la falla (semana 14). Los críticos se ejecutaron primero y se repiten en cada regresión.

| Riesgo | Qué podría salir mal | Requerimientos | Casos principales |
|---|---|---|---|
| Crítico | La planilla o el historial dicen algo distinto de lo que se revisó; se exporta algo sin revisar; se pierde una revisión confirmada; un nombre se ejecuta como fórmula | RF-11, RF-12, RNF-04 | RV-U05/U08/U09, RV-I09/I11/I12/I16, RV-S01/S07, EX-U03/U04/U08/U09, EX-I01/I02/I04/I12, EX-S01/S03/S04, I02 |
| Alto | Se borra el plano original; se pierden datos al migrar; dos ediciones se pisan; un reanálisis borra correcciones; el catálogo cambia lo confirmado; el modelo omite símbolos sin que se note | RNF-02, RNF-05, RF-04 a RF-10, RF-13 | CP-12, RV-I01/I02/I07/I08/I14/I15, RV-S02/S03, EX-I05/I06/I07/I11, EX-S02/S06, I01, S01 |
| Medio | Se aceptan archivos o entradas inválidas; mensajes poco claros; errores de red sin salida | RF-02, RF-08 a RF-13, RNF-03 | U01, PP-01–09, CP-02/03/14, RV-I03–I06/I10/I13, EX-I03/I08–I10, EX-S05/S07 |
| Bajo | Presentación y desborde en pantallas pequeñas | RNF-03 | S02, PF-06, RV-S06, EX-S08 |

## 3. Trazabilidad requerimiento → casos

| Requerimiento | Componentes | Integración | Sistema |
|---|---|---|---|
| RF-01 Cargar | PP-01–09 | PA-01–07, PA-12, PA-23, PI-01–06 | CP-01, S01 |
| RF-02 Validar | U01, PP-01–04 | CP-02/03 | S01 |
| RF-03 Visualizar | `visor.test.mjs` (6) | CP-04 (imagen por ID) | Recorrido del visor en el navegador (T04) |
| RF-04 Iniciar análisis | ML-F01 | PA-16, PA-28, PA-30, CP-05, CP-14, I03, EX-I10 | S01, CP-15 |
| RF-05 Registrar | U02, EX-U11, ML-F02 | PA-14, PA-17, PA-18, CP-06 | S01 |
| RF-06 Calcular | PD-11–13, RV-U05 | RV-I05, PA-29 | CP-07/08, S01, ML-F03/05 |
| RF-07 Consultar | — | PA-13, PA-20, PA-24–32, CP-09–11, EX-I07 | PF-01–05, S01, EX-S06 |
| RF-08 Reclasificar | RV-U01, RV-U07 | RV-I03, RV-I04 | RV-S01, RV-S03 |
| RF-09 Excluir | RV-U05, RV-U07 | RV-I05 | RV-S01, RV-S02 |
| RF-10 Agregar faltante | RV-U02, RV-U10 | RV-I06, RV-I07 | RV-S01, RV-S05 |
| RF-11 Confirmar | RV-U03, RV-U08 | RV-I09–I11, RV-I16 | RV-S01, RV-S04, RV-S07 |
| RF-12 Exportar | EX-U01–U09, EX-U13 | EX-I01–I06, EX-I12 | EX-S01, EX-S03–S05 |
| RF-13 Catálogo | EX-U10, EX-U11, EX-U14 | EX-I09–I11 | EX-S02, EX-S07 |
| RF-14 Bloques DXF | Descartado en el LAB2/LAB5, sin casos | | |
| Historial | EX-U12 | EX-I07, EX-I08 | EX-S01, EX-S06 |
| Reexportar | — | EX-I05, EX-I11 | EX-S01, EX-S06 |
| RNF-01 Rendimiento | — | — | CP-15, ML-F04 |
| RNF-02 Integridad | RV-U09, aislamiento T00 | CP-12, RV-I11, RV-I12, RV-I15, EX-I05 | I02, RV-S07, EX-S01 |
| RNF-03 Usabilidad | — | — | S01, S02, PF-06, RV-S04–S06, EX-S05, EX-S07, EX-S08 |
| RNF-04 Consistencia | RV-U04, EX-U09 | PA-19, PA-21, RV-I03, RV-I08, RV-I09, EX-I01, EX-I02, EX-I06, EX-I11 | I02, RV-S03, RV-S07, EX-S01, EX-S04 |
| RNF-05 Versionado | Aislamiento T00 | RV-I01, RV-I02 (migración) | — |
| RNF-06 Compatibilidad | EX-U01 | — | EX-S03 (Excel histórico), EX-C01 (Calc) |

Todos los RF y RNF vigentes tienen al menos un caso de sistema o de integración, salvo RNF-05, que se verifica con el historial de Git y la migración.

## 4. Ejecución final

### Integración local de ML · 17/12/2026 · 4e226ce

Se incorporaron los cambios de Jonathan y Boris hasta ec0564b. El detector por defecto es el de LAB5. La regresión utilizó Windows, Python 3.12, PostgreSQL 16.16 en Docker, CPU local, Chromium y Edge. Se utilizó lab6_pytest para el sistema y para los casos de base real. La base lab6_local se reservó para uso personal.

| Verificación | Aprobadas | Omitidas | Fallidas |
|---|---:|---:|---:|
| Backend, integración y sistema | 299 | 4 | 0 |
| Detector, planos y laboratorio ML | 77 | 0 | 0 |
| Total pytest en 106,64 s | 376 | 4 | 0 |
| Frontend Node 24 | 27 | 0 | 0 |
| Compilación TypeScript y Vite 8 | 1 | 0 | 0 |

También pasaron 52 subpruebas, sin sumarlas al total. Las omisiones fueron tres variantes SQLite que requieren bloqueo de filas o DDL de PostgreSQL y EX-S03 por ausencia de Excel COM. Se mantuvo la advertencia de obsolescencia de TestClient con httpx. En una extracción de Git sin material privado, con dependencias de prueba instaladas, la suite de detector pasó 74 casos y omitió los dos que consultan archivos privados del combinado y el de pesos candidatos. Los datos del laboratorio no se requieren para arrancar la aplicación.

| Caso y requisito | Resultado esperado | Ejecución y evidencia | Estado |
|---|---|---|---|
| ML-F01 · RF-04 | Ejecutar CPU real, validar pesos y conservar la opción publicada | CP-05, EX-S02 y [pruebas del adaptador](../../tests/test_ml6_entrega.py). Seis propuestas en 01_sencillo, cuatro con interruptores deshabilitados. El candidato rechaza una huella inválida | Aprobada |
| ML-F02 · RF-05 | Conservar clase y centro dentro del raster, guardar sin duplicar | CP-06, test_sistema_cpu_postgres, test_visor. En el sencillo, seis centros con desviación máxima de 0,0016 px. Proyección exacta para los cuatro PNG de reserva en ambos detectores | Aprobada |
| ML-F03 · RF-06 | Contar solo vigentes y mantener la corrección tras reiniciar y exportar | RV-S01 y EX-S01. De 2/2/2 a 1/2/3 tras cambiar, excluir y agregar. F5, consulta de historial tras reinicio, ítems PostgreSQL y XLSX reexportado coinciden. Vacío 0/0/0 | Aprobada |
| ML-F04 · RNF-01 | Tres POST de 1920 × 1080 en menos de 120 s cada uno | CP-15 dio 0,1558 / 0,1451 / 0,1457 s. [Medición de perfiles](ml/final/resultados.csv) separada, sin HTTP y sin carga inicial | Aprobada localmente |
| ML-F05 · RF-04/05/06 | Medir detecciones independientes con protocolo fijo | [186 centros en cuatro recortes](ml/final/README.md). Ningún perfil detectó interruptores en Isabel. Sin umbral mínimo de aceptación definido por la ERS para esta muestra | Medida, riesgo ML01 abierto |
| EX-C01 · RNF-06 | Comprobar las planillas generadas por EX-S01 en LibreOffice | Calc 26.8.3.1 en modo headless regrabó cada XLSX en una carpeta aislada. Hojas Cubicación y Detalle conservadas. D10:D13 numéricas 2/2/2/6, 1/2/3/6 y 0/0/0/0 sin fórmulas. Sin evaluación visual de impresión | Aprobada |

Evidencias locales en `.runtime/lab6.xml`, `.runtime/cp15.json`, `.runtime/visor`, `.runtime/revision`, `.runtime/exportacion` y `.runtime/entrega6`. Para repetir EX-C01, usar una carpeta vacía y ejecutar `soffice --headless --convert-to "xlsx:Calc MS Excel 2007 XML" --outdir <salida> <entrada.xlsx>` por cada libro de EX-S01 y contrastar las hojas y cantidades indicadas. No sustituir originales. La ejecución anterior de EX-S03 con Excel 16 se conserva como evidencia histórica.

### Línea base previa de Jonathan y Boris

Regresión completa del 17-12-2026 sobre el código entregado, con `python tools/lab6.py test` (PostgreSQL 16.16 en Docker, YOLO11n en CPU, recorridos en el navegador activados). Registro: [exportacion/evidencia/regresion.txt](exportacion/evidencia/regresion.txt), detalle por caso: [pruebas.csv](exportacion/evidencia/pruebas.csv).

| Parte | Archivos de prueba | Aprobadas | Omitidas | Fallidas |
|---|---|---|---|---|
| Carga, análisis, resultados y visor (LAB5 y Bryan) | `test_aislamiento`, `test_carga`, `test_analisis_ml`, `test_imagen`, `test_repositorio`, `test_respuesta`, `test_resultados`, `test_salud`, `test_sistema_ml`, `tests/` del detector | 109 | 1 | 0 |
| Revisión (Jon) | `test_revision_unidad`, `test_revision_api`, `test_sistema_revision` | 101 | 2 | 0 |
| Exportación, historial y catálogo (Boris) | `test_exportacion_unidad`, `test_exportacion_api`, `test_sistema_exportacion` | 105 | 1 | 0 |
| **Total pytest** | 357,84 s | **315** | **4** | **0** |
| Frontend en Node | `visor.test.mjs` (6), `revision.test.mjs` (7), `exportacion.test.mjs` (14) | 27 | 0 | 0 |
| Compilación | `tsc -b` y Vite 8.4.1, 51 módulos | Correcta | | |

Las cuatro omitidas son tres casos que solo aplican a PostgreSQL (bloqueo `FOR UPDATE` y DDL transaccional) en su variante SQLite, y EX-S03 (Excel), que se ejecuta solo con `LAB6_EXCEL=1` (ver D12). La única advertencia es la deprecación de Starlette (D04).

**Escenarios de sistema de la línea base (etapa 0).**

| Escenario | Qué exige | Resultado final | Casos |
|---|---|---|---|
| S01 | Cargar, analizar, F5 y reanalizar sencillo y vacío: 2/2/2 y 0/0/0 | Aprobado | S01, CP-07/08 |
| S02 | Pantallas sin desborde a 375 px | Aprobado (D01 y D11 corregidos) | S02, RV-S06, EX-S08 |
| S03 | Corregir 2/2/2 a 1/2/3 y confirmar; persiste tras F5 | Aprobado | RV-I09, RV-S01, RV-S07 |
| S04 | Bloquear la exportación pendiente y comparar tres revisadas en Excel y Calc | Excel 16 aprobado en la ejecución histórica. Calc no estaba disponible en esa etapa y se verificó después en EX-C01. EX-S03 se omitió en la regresión integrada | EX-I04, EX-S01, EX-S03, EX-S05, EX-C01 |
| S05 | Confirmar, limpiar temporales, reiniciar, filtrar y reexportar | Aprobado | EX-S01, EX-S06 |

## 5. Defectos y ciclo de corrección

| ID | Cómo apareció | Severidad | Corrección | Nueva ejecución | Estado |
|---|---|---|---|---|---|
| D01 | PF-06/S02: la Pantalla 02 medía 473 px a 375 px | Media | Encabezado y columnas adaptables (T02, Bryan) | S01 y S02 aprobados | Cerrado |
| D02 | Configuración incoherente entre ML, CORS y API en un clon limpio | Alta | Lanzadores unificados (T00, Bryan) | Clon limpio correcto | Cerrado |
| D03 | Faltaba la trazabilidad del análisis en el plan del LAB5 | Alta (trazabilidad) | Sección agregada y vinculada (T01, Bryan) | Revisada en este plan | Cerrado |
| D04 | Aviso de deprecación de Starlette TestClient con httpx | Baja | Sin cambio: no afecta resultados | Sigue el aviso en la regresión final | Abierto |
| D05 | La primera corrida de Chromium chocó con otro Vite abierto | Baja (ambiente) | Caché separada en modo test (Bryan) | Aprobado | Cerrado |
| D06 | El esquema permitía ruta temporal nula al pedir la imagen | Media | Comprobación previa, 404 (T03, Bryan) | Seis pruebas de imagen aprobadas | Cerrado |
| D07 | Ampliar el contrato rompió 8 pruebas que exigían las claves del LAB5 | Media | Aserciones actualizadas al contrato nuevo, sin relajarlas (Jon) | 209 aprobadas | Cerrado |
| D08 | `test_ml_fixtures` compara bytes de PNG y en Linux difieren | Baja (ambiente) | Sin cambio; en Windows pasa | Aprobado en la regresión final (Windows) | Abierto en Linux |
| D09 | `reviewed_at` con y sin zona horaria entre `/confirm` y `/results` | Alta | Toda fecha se entrega en UTC (Jon) | RV-I09 aprobado | Cerrado |
| D10 | El visor saltaba a 2× al agregar y la fecha mostraba «p. m..» | Baja | Ajustes de interfaz (Jon) | RV-S01–S06 aprobados | Cerrado |
| D11 | EX-S08: la Pantalla 04 medía 682 px a 375 px; un texto oculto para lectores de pantalla escapaba del panel con desplazamiento | Media | `position: relative` en el panel (Boris) | EX-S04–S08 aprobados | Cerrado |
| D12 | EX-S03: tras aprobar una vez, la automatización de Excel quedó rechazando llamadas COM (0x800AC472, 0x80010001) y dejaba procesos abiertos | Baja (ambiente) | El script reintenta, nunca falla al cerrar y la prueba muestra el error de Excel (Boris). No se pudo volver a ejecutar en el equipo | Omitido en la regresión final; la ejecución aprobada queda como evidencia | Abierto (ambiente) |
| ML01 | Omisiones y falsos positivos en planos reales | Alta para las cantidades | Se conservó el detector de entrega y se evaluaron alternativas fuera del servicio. Revisar y corregir antes de exportar | RV-S01, ML-F05 | Mitigado en el flujo, riesgo de detección abierto |
| ML02 | El primer intento del evaluador final duplicó el argumento macro al generar el CSV | Media para la evidencia | Unificar la clave en la fila. Repetir con la misma referencia, pesos y parámetros de 6dc323e | 48 filas de resultados y tres recorridos iguales por perfil en 4e226ce | Cerrado |

**Errores de diseño de casos (no son defectos del sistema).** Dos casos fallaron porque la salida esperada estaba mal calculada, no el programa: RV-S07 pedía agregar un símbolo en y = 600 en un plano de 480 px de alto (la API respondió 422, que es lo correcto), y EX-I08 esperaba que buscar «l_» no encontrara nada, pero «Local_2» sí contiene «l_» literalmente. En ambos se corrigió la entrada del caso y se volvió a ejecutar. Lo dejamos registrado porque muestra lo visto en clase: la salida esperada se calcula desde el requerimiento y se revisa igual que el código.

## 6. Cómo repetir

Ver el [README de la raíz](../../README.md). Con PostgreSQL de pruebas arriba (`python tools/lab6.py db`):

```powershell
$py = ".\.venv\Scripts\python.exe"
$env:LAB6_BROWSER_PYTHON = "C:\ruta\a\python-con-playwright.exe"   # recorridos en el navegador
$env:LAB6_CHROME = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"   # opcional
$env:LAB6_EXCEL = "1"                                               # opcional, requiere Excel
& $py tools/lab6.py test
node --test frontend/tests/visor.test.mjs frontend/tests/revision.test.mjs frontend/tests/exportacion.test.mjs
npm --prefix frontend run build
```

Sin esas variables se omiten solo los casos que las necesitan. No ejecutar dos suites a la vez sobre `lab6_pytest`.

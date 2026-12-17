# LAB6 · Exportación, historial y catálogo (T12 a T15)

Boris Troncoso · Rama `feature/lab6-boris` · 17-12-2026 · [Plan de pruebas](PLAN-PRUEBAS.md) · [Evidencia](evidencia/) · [Plan del equipo](../PLAN.md)

## Qué faltaba

Con la revisión de Jon (T05 a T11) el proyectista ya podía corregir y confirmar una cubicación, pero el resultado se quedaba en la pantalla. Faltaba justo lo que le sirve para presupuestar: sacar las cantidades a una planilla (RF-12). Tampoco había forma de volver a una cubicación confirmada otro día, que es lo que agregamos en el informe de cambios del 27-10 (historial y reexportación), y el catálogo de componentes (RF-13) seguía como un enlace inactivo en el encabezado.

Mi parte fueron las tareas T12 a T15 del [plan](../PLAN.md). En el LAB5 yo tenía la carga y validación del plano y la tabla de resultados (P2), así que esto sigue el mismo camino: ahora el resultado sale del sistema.

## Qué se puede hacer ahora

1. **Descargar la planilla (RF-12).** Cuando la cubicación está Revisada, la Pantalla 03 muestra «Descargar planilla (XLSX)». Si la cubicación no está revisada no hay botón, y si alguien llama a la API igual responde 409 con el motivo. Si la descarga falla (por ejemplo, se cae la red), el error aparece junto al botón y se puede reintentar: descargar no cambia nada.
2. **Historial (Pantalla 04).** Lista solo las cubicaciones confirmadas, la más reciente primero, con fecha, cantidades por categoría, total y número de correcciones. Se puede buscar por nombre del proyecto, abrir cada una en solo lectura y volver a descargar su planilla. No necesita el plano (ya se borró al confirmar) ni vuelve a ejecutar el modelo.
3. **Catálogo de componentes (Pantalla 05).** El administrador elige qué categorías se registran en los análisis siguientes. Tiene que quedar al menos una; «Cancelar» vuelve a lo guardado sin enviar nada. Si hay categorías deshabilitadas, la Pantalla 02 lo avisa para que el proyectista no piense que el modelo falló.

La planilla tiene dos hojas:

| Hoja | Contenido |
|---|---|
| Cubicación | Nombre del proyecto, N.º de proyecto, nombre del plano, fecha de revisión y de generación (hora de Chile). Tabla con Partida, Descripción, Unidad y Cantidad para Luminaria, Enchufe e Interruptor, y la fila Total |
| Detalle | Una fila por símbolo: ID, tipo, X e Y en píxeles del plano, origen (Modelo o Manual), estado (Vigente o Excluida) y tipo original si se reclasificó. Sirve para auditar de dónde salen las cantidades |

## Cómo lo resolví y por qué

**Exportar en ServicioCubicacion y el archivo en ExportadorXLSX.** En el LAB4 dejamos escrito que ServicioCubicacion «coordina … confirmar o cancelar, y exportar cubicaciones revisadas», y que ExportadorXLSX está en infraestructura y «genera la planilla a partir de los ítems». Lo hice tal cual: `ServicioCubicacion.exportar()` revisa el estado (el `Cubicacion.estaRevisada()` del LAB3) y junta los datos; `ExportadorXLSX` (`services/exportador_xlsx.py`) solo arma el archivo con openpyxl. El exportador no sabe de estados ni de base de datos, así que se prueba solo con datos de entrada.

**Una sola fuente para las cantidades (RNF-04).** La planilla toma las cantidades de `item_cubicacion`, las mismas filas que Jon guarda al confirmar y que usa `/results`. El exportador no cuenta detecciones. Por eso lo que dice la pantalla, el historial y el XLSX coincide siempre, y lo comprobé celda por celda en las pruebas (EX-I01/I02, EX-S01, EX-S04).

**Números, no fórmulas.** El total va como número ya sumado y no como `=SUMA(D10:D12)`. Una fórmula solo tiene valor cuando el programa la recalcula; algunos lectores (incluido openpyxl) ven la celda vacía. Así el total es el mismo que se confirmó, en cualquier programa.

**El nombre siempre como texto.** Si alguien llama a un proyecto `=HYPERLINK("http://…";"Casa")` o `=1+1`, Excel lo ejecutaría como fórmula (lo que se conoce como inyección de fórmulas). El exportador fuerza el tipo texto en el nombre del proyecto y del plano, y quita caracteres de control que rompen el XML. Lo probé con 8 nombres peligrosos (EX-U04) y abriendo el archivo en Excel (EX-S03).

**Fechas en hora de Chile.** La API guarda todo en UTC (corrección D09 de Jon). En la planilla eso confundiría, así que el exportador convierte a `America/Santiago`, con horario de verano e invierno (EX-U05). En Windows Python no trae la base de zonas horarias, por eso agregué `tzdata` a `requirements.txt`.

**Nombre del archivo.** `cubicacion-{id}-{nombre}.xlsx`, sin tildes ni símbolos, para que funcione en cualquier sistema de archivos. El frontend lo lee del encabezado `Content-Disposition` y además limpia rutas como `../../x.xlsx` por si acaso (EX-U13).

**Historial sin plano ni modelo.** `RepositorioCubicaciones.listar_revisadas()` (el `listar()` del LAB3) consulta solo cubicaciones REVISADA con sus ítems, ordenadas por fecha de revisión. La búsqueda no distingue mayúsculas y trata `%` y `_` como texto, no como comodines de SQL (EX-I08). Reexportar usa `obtenerPorId()` y el mismo exportador; lo probé borrando el plano y reiniciando la API (EX-I05, EX-S01).

**Catálogo: deshabilitar, no borrar.** En el diagrama de clases del LAB3 CatalogoComponentes agrega Categoria porque «las categorías existen por sí mismas aunque el administrador las deshabilite». Agregué la tabla `categoria` con la columna `habilitada`. Si la tabla está vacía (una base que viene del LAB5), las tres cuentan como habilitadas, así que no hizo falta una migración como la M001 de Jon: `create_all` crea las tablas que faltan al iniciar la API, y esta es una tabla nueva, no columnas nuevas. El acceso va por `RepositorioCubicaciones.catalogo()`, que era el punto que quedó pendiente en la Figura 3b del LAB4.

**El filtro se aplica al analizar.** El diagrama de secuencia del LAB3 dice que el análisis «pide al catálogo las categorías habilitadas». Eso hace ahora `routers/analisis.py`: el modelo sigue detectando las tres clases y solo se registran las habilitadas. Deshabilitar no enseña ni quita clases al modelo (decisión 4 de [REQUISITOS](../REQUISITOS.md)). En ese archivo, que es del área de Bryan, solo agregué la dependencia del catálogo y una línea que filtra.

**Lo confirmado no cambia.** Las cubicaciones revisadas guardan sus ítems por categoría, así que cambiar el catálogo no las toca: el historial y la reexportación siguen dando lo mismo (EX-I11). La planilla siempre muestra las tres partidas, con 0 si corresponde, para que el formato no cambie entre proyectos.

**Las correcciones manuales siguen con las tres categorías.** El catálogo decide qué registra el análisis automático. Si el proyectista ve en el plano un interruptor que el catálogo dejó fuera, lo puede agregar a mano: la revisión humana es la que manda (CU-03).

## Contrato REST

| Método y ruta | Cuerpo o parámetros | Respuesta |
|---|---|---|
| `GET /api/projects/{id}/export` | — | 200 con el XLSX (`Content-Disposition: attachment; filename="cubicacion-…xlsx"`, `Cache-Control: no-store`). 404 si no existe, 409 si no está revisada (con el motivo según el estado), 422 si el ID no es válido |
| `GET /api/history` | `q` (hasta 100 caracteres, opcional), `limit` (1 a 500, por defecto 100) | 200 con `{"items": [{project_id, name, file_name, reviewed_at, counts, total, corrections}]}` |
| `GET /api/catalog` | — | 200 con `{"categories": [{key, name, enabled}], "enabled": [...]}` |
| `PUT /api/catalog` | `{"enabled": ["luminaria", "enchufe"]}` | 200 con el catálogo guardado. 422 si la lista está vacía, trae una clave desconocida, otro tipo de dato o campos extra |

La API expone `Content-Disposition` en CORS para que el navegador pueda leer el nombre del archivo.

## Trazabilidad

| Requerimiento | Caso de uso | Diseño (LAB3/LAB4) | Implementación | Pruebas |
|---|---|---|---|---|
| RF-12 Exportar planilla | Exportar cubicación a planilla | `ExportadorXLSX.exportar()`, `Cubicacion.estaRevisada()`, ServicioCubicacion | `exportar()`, `GET /export`, BotonDescarga en la Pantalla 03 | EX-U01 a U09, EX-U13, EX-I01 a I06, EX-I12, EX-S01, EX-S03 a S05 |
| Historial (informe de cambios) | Consultar historial | `ApiRest.listarHistorial()`, `RepositorioCubicaciones.listar()` | `listar_revisadas()`, `GET /history`, Pantalla 04 | EX-U12, EX-I07, EX-I08, EX-S01, EX-S06 |
| Reexportar (informe de cambios) | Reexportar cubicación | `RepositorioCubicaciones.obtenerPorId()`, `ExportadorXLSX.exportar()` | Mismo `exportar()` desde la Pantalla 04 | EX-I05, EX-I11, EX-S01, EX-S06 |
| RF-13 Configurar catálogo | Configurar tipos de componentes | `CatalogoComponentes.actualizar()`, `Categoria.habilitar()`, ServicioCatalogo | Tabla `categoria`, `ServicioCatalogo`, `GET/PUT /catalog`, Pantalla 05 | EX-U10, EX-U11, EX-U14, EX-I09 a I11, EX-S02, EX-S07 |
| RNF-02 Integridad | — | Copia temporal del LAB4 | La exportación no necesita la copia | EX-I05, EX-S01 |
| RNF-03 Usabilidad | — | Familiaridad, uniformidad y recuperabilidad | Mensajes con motivo, reintento, Cancelar en el catálogo | EX-S05, EX-S07, EX-S08 |
| RNF-04 Consistencia | — | Ítems como única fuente | El exportador no recalcula | EX-U09, EX-I01/I02/I06/I11, EX-S01, EX-S04 |
| RNF-06 Compatibilidad | — | XLSX estándar | openpyxl, sin fórmulas ni macros | EX-U01, EX-S03 (Excel). Calc no verificado |

## Resultados

La regresión completa del 17-12 terminó con 315 pruebas aprobadas, 4 omitidas y 0 fallidas. De mi parte son 62 unitarias, 40 de integración (cada una en SQLite y PostgreSQL) y 4 de sistema, más 14 en Node. Las de sistema no usan dobles: la API corre en otro proceso con PostgreSQL y YOLO real, y el navegador hace lo mismo que haría el proyectista. Encontré y corregí un defecto propio (D11, la Pantalla 04 se desbordaba en el teléfono), y la verificación en Excel quedó aprobada una vez y después bloqueada por el equipo de prueba (D12). Los recorridos de Bryan y Jon siguieron aprobados con mis cambios. Todo está en el [plan de pruebas](PLAN-PRUEBAS.md#5-resultados-de-la-ejecución) y el [registro de ejecución](evidencia/regresion.txt).

![Historial con la cubicación confirmada](evidencia/10_historial.png)

## Lo que queda

- **LibreOffice Calc (RNF-06).** El XLSX se abrió en Microsoft Excel 16 con las mismas cifras (EX-S03), pero en mi equipo no hay LibreOffice, así que la parte de Calc de S04 no se ejecutó. Para cerrarla basta abrir `evidencia/corregida.xlsx` en Calc y comparar con la tabla 4.3 del plan.
- **T16 (PDF) y T17 (DXF rasterizado)** no se hicieron. Son extensiones que el plan deja fuera de la ruta crítica, y T18 y T19 son del área del modelo (Bryan).
- **Categorías nuevas.** El catálogo habilita o deshabilita las tres que el modelo conoce. Agregar un tipo nuevo exige entrenar el modelo, que está fuera del alcance de esta etapa.
- **Sin usuarios.** Igual que en el resto de la versión local, el administrador es un rol y no hay inicio de sesión. Cualquiera que abra la aplicación puede cambiar el catálogo.

# Plan propuesto para LAB 6

[Estado verificado](README.md) · [Requisitos y decisiones](REQUISITOS.md)

El enunciado evalúa el plan y su ejecución, la documentación integrada y la calidad de la entrega. No exige implementar todas las extensiones enumeradas en el diagnóstico. Conviene iniciar T00–T02 y abrir T20 desde el primer día. Si el equipo aprueba ampliar el producto, la primera entrega vertical útil es poder cotejar una detección con el plano, corregirla, confirmar y exportar. Mantener PDF, DXF y futuros experimentos fuera de esa ruta crítica.

## Cierre local integrado · 17/12/2026

Se integró origin/main ec0564b mediante e272f75. La tabla de tareas original se mantiene como línea base. Prevalece el siguiente estado para la entrega.

| Tareas | Estado actual | Evidencia |
|---|---|---|
| T00–T15 | Integradas. La regresión cubrió carga, análisis, revisión, confirmación, exportación, historial y catálogo | [Regresión final](PLAN-PRUEBAS.md) |
| T16 y T17 | Parciales. Herramientas de rasterización verificadas por separado, sin carga web ni conteo por bloques | [Adaptadores](ml/adaptadores.md) |
| T18 | Cerrada la evaluación. Cuatro recortes y tres perfiles fijados antes de inferir. El riesgo ML01 persiste | [Protocolo](ml/final/protocolo.md) y [resultados](ml/final/README.md) |
| T19 | Parcial. Adaptador opcional y comparación disponibles. Pendientes mínimos por clase y aprobación de pesos. Prohibido ajustar con esta reserva | [Alternativa y retorno al publicado](ml/final/README.md) |
| T20 | Documento y pruebas consolidados localmente. Pendientes revisión del equipo y decisión de publicación | [Documento técnico](DOCUMENTO-FINAL.md) |

## Estado al cierre de T04

[Resultados, defectos y capturas del incremento 1](incremento-1/README.md). Se conserva el plan inicial debajo para contrastar el diagnóstico con las nuevas ejecuciones.

| Tarea | Estado | Evidencia de cierre |
|---|---|---|
| T00 | Completada | 4b8c121 y d82153b. Clon limpio con PostgreSQL existente y cinco controles de aislamiento |
| T01 | Completada | 4a6c7c6 y 2408359. Plan de Persona 3, pruebas con CPU y PostgreSQL, persistencia y límites |
| T02 | Completada | c5e29b9. S01 y S02 aprobadas en la nueva ejecución. D01 cerrado |
| T03 | Completada | 95760d9 y bf92d5a. Imagen por ID, validación de ruta, archivo ausente y copia nula |
| T04 | Completada | 9b79df0 y 2408359. Visor, localización y superposición comprobados en Chromium |

## Estado al cierre de T11 · revisión (Jon)

[Qué se hizo y por qué](revision/README.md) · [Plan de pruebas y defectos](revision/PLAN-PRUEBAS.md) · rama `feature/lab6-jon`.

| Tarea | Estado | Evidencia de cierre |
|---|---|---|
| T05 | Completada | Origen, tipo original y exclusión en `deteccion`, versión y fecha en `cubicacion`, migración M001 sobre base poblada. RV-I01/I02 |
| T06 | Completada | PATCH de tipo, mismo ID y centro, reanálisis bloqueado si hay correcciones. RV-I03/I04/I14, RV-S01/S02 |
| T07 | Completada | Excluir y restaurar sin restar dos veces. RV-U07, RV-I05 |
| T08 | Completada | Alta manual por clic, también con plano vacío, doble envío rechazado. RV-U10, RV-I06/I07, RV-S05 |
| T09 | Completada | REVISADA con ítems y fecha en una transacción, confirmación doble rechazada. RV-I09–I11/I16 |
| T10 | Completada | Diálogo con cantidades, solo lectura tras F5, cancelar el diálogo no cambia nada. RV-S01/S04 |
| T11 | Completada | Copia retirada tras confirmar o cancelar, conservada si falla el guardado, reintento al iniciar. RV-U09, RV-I11–I13/I15 |

S03 quedó ejecutada y aprobada (RV-I09, RV-S01 y RV-S07). Defectos nuevos D07, D09 y D10 corregidos y D08 abierto por ambiente. T12 y siguientes continúan fuera de este incremento.

## Estado al cierre de T15 · exportación, historial y catálogo (Boris)

[Qué se hizo y por qué](exportacion/README.md) · [Plan de pruebas y defectos](exportacion/PLAN-PRUEBAS.md) · rama `feature/lab6-boris`.

| Tarea | Estado | Evidencia de cierre |
|---|---|---|
| T12 | Completada | ExportadorXLSX con proyecto, plano, fechas en hora de Chile, partida, descripción, unidad, cantidad y total; hoja Detalle. Cantidades enteras sin fórmulas, nombre como texto. EX-U01–U07, EX-I12 |
| T13 | Completada | `GET /export` solo para REVISADA (409 con motivo en los otros cuatro estados), mismos valores que `/results`, error de red recuperable en la Pantalla 03. Excel 16 lee lo mismo. EX-U08/U09/U13, EX-I01–I06, EX-S03–S05 |
| T14 | Completada | Pantalla 04: solo confirmadas, la más reciente primero, búsqueda por nombre, solo lectura y reexportación idéntica tras borrar el plano y reiniciar. EX-U12, EX-I05/I07/I08, EX-S01/S06 |
| T15 | Completada | Tabla `categoria`, ServicioCatalogo y Pantalla 05: al menos una, Cancelar no guarda, el análisis registra solo las habilitadas y lo confirmado no cambia. EX-U10/U11/U14, EX-I09–I11, EX-S02/S07 |

S04 quedó ejecutada con Excel (EX-S03 y EX-S04) y S05 aprobada (EX-S01 y EX-S06). En este incremento faltaba LibreOffice Calc. La verificación posterior de S04 en Calc se registró como EX-C01 en el [plan consolidado](PLAN-PRUEBAS.md). Defecto nuevo D11 corregido. T16 y T17 no se abordaron (extensiones fuera de la ruta crítica); T18 y T19 corresponden al área del modelo.

## Orden y estimación

P0 indica integridad, riesgo de pérdida o evidencia indispensable. P1 cubre el flujo principal, P2 mejoras y P3 exploración. El orden respeta dependencias aunque un paso de soporte preceda a otro de prioridad superior. S estima hasta media jornada, M entre media y una jornada, L entre una y dos jornadas por persona. Son estimaciones iniciales, no fechas comprometidas. U = unitaria, I = integración, S = sistema. Rutas abreviadas desde backend/app y frontend/src. Los módulos aún inexistentes son propuestas.

| ID | Requisitos | Módulos a revisar o crear | Depende | Prioridad y esfuerzo | Criterio de aceptación | Prueba mínima |
|---|---|---|---|---|---|---|
| T00 Fijar base | RNF-05, RF-01/04 | README, .env.example, compose.yaml, tools | — | P0 M | Arranque reproducible en un clon sin secretos publicados. ML, CORS, API y PostgreSQL coherentes. Rechazar base real en ejecutor destructivo | I arranque limpio, S carga y GET tras reinicio |
| T01 Regresión integrada | RF-01/02/04–07, RNF-01/02 | backend/tests, tests, docs/lab5, docs/lab6 | T00 | P0 M | Vincular los casos faltantes de Persona 3 y separar dobles de PostgreSQL + CPU real. Registrar versión, ambiente y resultado | U límites y contador, I SQL y concurrencia, S CP-01/11/12/15/16 |
| T02 Interfaz estrecha | RNF-03 | Encabezado y CSS compartido | T01 | P2 S | Páginas 01 y 02 sin desbordamiento horizontal de documento a 375 px. Las tablas pueden desplazarse dentro del panel | S repetir PF-06 a 375 y control a 1440 px |
| T03 Servir imagen | RF-03, RNF-02 | servicio_planos, routers/carga, repositorio | T00 | P1 M | Entregar solo la imagen del proyecto activo mediante ID. Conservar píxeles originales, sin exponer rutas | I PNG, JPEG, ausente, ID inválido, hash |
| T04 Visor y marcadores | RF-03/05/07 | PaginaAnalisis, ListaSimbolos, visor SVG, api.ts | T03 | P1 M | Plano visible tras carga y recarga. Seleccionar un ID destaca su centro. Misma alineación al ajustar tamaño | U transformación ida/vuelta, S bordes, dimensiones distintas y plano vacío |
| T05 Estado de edición | RF-05/06/08–10, RNF-04 | models/deteccion, repositorio, counter, respuesta, SQL versionado | T01 | P0 M | Origen automático/manual, exclusión y cambios identificables. Filas previas activas. Contar solo vigentes y mantener tres ceros | U filtros y clasificación, I actualizar esquema sobre copia poblada y revertir fallo |
| T06 Reclasificación | RF-08/06 | ServicioCubicacion, router revisión, api.ts, ListaSimbolos | T05 | P1 M | Cambio válido sobre pendiente conserva ID y coordenadas. Rechazar tipo ajeno o detección de otro proyecto. Evitar reanálisis silencioso tras editar | I cambio y concurrencia, S selector y F5 |
| T07 Excluir y restaurar | RF-09/06 | Revisión, repositorio, ListaSimbolos | T06 | P1 S | Excluir resta una vez, restaurar repone y el registro sigue visible con su estado | U operación repetida, I GET, S excluir el último |
| T08 Incorporación manual | RF-10/05/06 | Visor, revisión, Deteccion | T04,T06 | P1 M | Clic válido guarda categoría, centro en píxeles fuente y origen manual. Funciona sin detecciones previas | U coordenadas fuera de rango, I doble envío, S alta con plano vacío |
| T09 Confirmación transaccional | RF-11, RNF-04 | Cubicacion, ItemCubicacion, repositorio, revisión | T07,T08 | P0 M | Guardar fecha, nombre y totales revisados atómicamente. Rechazar análisis pendiente/fallido, ediciones posteriores y confirmación duplicada | U transiciones, I rollback y dos confirmaciones simultáneas |
| T10 Confirmar en interfaz | RF-11, RNF-03 | PaginaAnalisis, estados.ts, api.ts, vista de resumen | T09 | P1 S | Mostrar cantidades antes de aceptar. Al recargar queda revisada sin acciones de edición. Cancelar el diálogo no cambia datos | S corregir, confirmar, F5, intento de cambio |
| T11 Cancelación y temporales | RNF-02, RF-11 | ServicioPlanos, revisión, repositorio | T09 | P0 M | Retirar solo la copia de trabajo tras confirmar o cancelar. Conservarla si falla el guardado. Reintento seguro si falla la limpieza | I pérdida de acceso a archivo y rollback, S hash original e historial intactos |
| T12 Generador de planilla | RF-12, RNF-04/06 | ExportadorXLSX, dependencias backend | T09 | P1 M | Diseño acordado con proyecto, fecha, partida, descripción, unidad, cantidad por categoría y total. Cantidades enteras numéricas. Nombre tratado como texto | U abrir con openpyxl, ceros, acentos, encabezados, suma y nombre que comienza con = |
| T13 Descarga revisada | RF-12, RNF-02/03/04/06 | Router exportación, api.ts, pantalla 03 | T10,T12 | P0 M | Solo descargar una revisada. Mismos valores que resumen confirmado. Error recuperable sin cambiar estado | I bloqueo antes de revisar, S Excel y Calc con caso normal, corregido y sin componentes |
| T14 Historial y reexportación | Adiciones LAB 3, RF-07/12, RNF-04 | Repositorio, App.tsx, Encabezado, pantalla 04 | T11,T13 | P1 M | Listar solo confirmadas por nombre y fecha, consultar y volver a exportar sin el plano, sin edición ni nueva inferencia | I persistencia y orden, S reiniciar y comparar archivos por celdas |
| T15 Catálogo configurable | RF-13/04/06 | Categoria, CatalogoComponentes, análisis, pantalla 05 | T05,T09 | P2 M | Habilitar al menos una de las tres clases. Guardar para próximos análisis y preservar históricos. Cancelar mantiene selección | U selección vacía, I filtro, S cambio y reexportación previa |
| T16 PDF directo | Extensión RF-01–05, RNF-01/02 | ServicioPlanos, rasterizador, PaginaCarga, visor | T04 | P2 L | Elegir página y zona útil. Renderizar a 300 dpi con tope de píxeles. Solo analizar lo que se previsualiza | I vectorial, escaneado, girado, protegido, exceso de tamaño, S excluir leyenda y comprobar centros |
| T17 DXF rasterizado | RF-01–05, RF-14 descartado | ServicioPlanos, adaptador gráfico ezdxf, visor | T04 | P2 L | Definir extensión, capas visibles y escala. Convertir a imagen y pasarla por el detector intacto. Ningún conteo por nombres de bloque | I geometría vacía, unidades y referencias ausentes, S comparar render y posiciones con referencia |
| T18 Calidad del modelo | RF-04/05, RNF-01 | Evaluador y anotaciones externas | T01 | P2 M | Separar planos independientes por proyecto, congelar criterio y obtener TP/FP/FN, precisión, recall y F1 por clase. Sin entrenar | U correspondencia uno a uno, I detectar duplicados y comprobar hashes |
| T19 Evaluar mejora futura | RF-04/05 | Protocolo ML externo al repositorio | T18 y autorización posterior | P3 M | Acordar mínimos por clase, coste CPU, criterio de rechazo y respaldo. No sustituir pesos ni iniciar entrenamiento en esta etapa | I comparar contra referencia independiente cuando haya un candidato autorizado |
| T20 Informe integrador | RNF-05 y todos los RF/RNF | docs/lab6, README, diagramas y registro | T00, cierre tras T01 y alcance aprobado | P0 M | Cada requisito conduce a diseño, código, prueba y evidencia o a una brecha explícita. Incluir correcciones y nuevas ejecuciones | Revisión cruzada de enlaces, IDs, versión, sumas y reproducción desde clon |

## Plan de pruebas y riesgo · línea base de etapa 0

El [CSV](evidencia/pruebas.csv) conserva nombres parametrizados, duración y resultado de los 96 casos existentes. La asociación y el nivel son propuestas de trazabilidad. Un validador heredado DXF que acepta DXF y rechaza PNG no verifica la configuración ML. Las pruebas del generador son soporte y no acreditan por sí solas un requisito. Las pruebas de sistema se registran aparte.

| Caso y nivel | Riesgo y trazabilidad | Entrada / acción | Resultado exigido | Estado de partida |
|---|---|---|---|---|
| U01 | Alto · RF-02 | PP-01–04, 0, 1, L y L+1 bytes | Rechazar vacío y exceso. Continuar validando lo demás | Aprobado en validador |
| U02 | Alto · RF-05/06 | PD-11–13, NMS, bordes y duplicados | Conteo coherente, sin repetir centros, rechazar tipo desconocido | Aprobado en alcance inicial |
| I01 | Alto · RF-04–07 | Cinco PNG, JPG y modelo real | Contrato, categoría, coordenadas y consulta estables | Aprobado, [sistema](evidencia/sistema.json) |
| I02 | Crítico · RF-05/06/07 | CP-11/16, reinicio de FastAPI y dos solicitudes al mismo proyecto | Recuperar mismo JSON antes de reanalizar. Mantener 6 filas después | Aprobado, [concurrencia](evidencia/concurrente.json) |
| I03 | Alto · RF-02/04 | CP-14, copia dañada y pesos ausentes mediante pruebas aisladas | Informar 422 o 503 sin mostrar resultados obsoletos | Aprobado en suite. No se retiraron pesos reales |
| S01 | Alto · RF-01/04–07, RNF-03 | Chromium, sencillo y vacío. Analizar, F5 y reanalizar | 2/2/2 y 0/0/0, detalle coherente | Aprobado, [navegador](evidencia/navegador.json) |
| S02 | Medio · RNF-03 | PF-06 a 375 px | Sin desbordamiento de documento | Fallido, D01 |
| S03 | Alto · RF-03/08–11 | Sobre 2/2/2 cambiar una luminaria a enchufe, excluir otro enchufe, añadir interruptor, confirmar | 1/2/3 y 6 vigentes. Persisten tras F5 | Aprobado 16/12, [RV-S01](revision/PLAN-PRUEBAS.md) |
| S04 | Crítico · RF-12, RNF-04/06 | Intentar exportar pendiente y comparar tres revisadas en Excel y Calc | Bloqueo previo. 2/2/2, 1/2/3 y 0/0/0 idénticos en pantalla y XLSX | Aprobado 17/12 en Excel 16, [EX-S01/S03/S05](exportacion/PLAN-PRUEBAS.md). Calc verificado posteriormente en [EX-C01](PLAN-PRUEBAS.md). La repetición de EX-S03 sigue pendiente |
| S05 | Alto · historial, RNF-02/04 | Confirmar, limpiar temporales, reiniciar, filtrar y reexportar | Mismos ítems, sin depender de plano ni modelo | Aprobado 17/12, [EX-S01/S06](exportacion/PLAN-PRUEBAS.md) |

## Registro inicial de defectos, decisiones y nuevas ejecuciones

| ID | Evidencia reproducible | Criticidad y acción propuesta | Corrección y nueva ejecución |
|---|---|---|---|
| D01 | PF-06. Abrir proyecto 1 en 375 px, ancho documentado 473 px. [Captura](evidencia/PF-06.png) | Media. T02 revisar menú compartido y anchos mínimos. Histórico de LAB 5 también fallaba | Abierto. Repetir S02 y S01 después del cambio |
| D02 | Configuración de ejemplo admite DXF y la UI ofrece PNG/JPG. El lanzador ML y CORS exigen ajustes coordinados | Alta en instalación limpia. T00 unificar arranque. La sesión aislada funciona con configuración explícita | Mitigación local verificada en S01. Falta corregir valores predeterminados y repetir en clon limpio |
| D03 | Falta la sección de análisis en docs/lab5/plan-pruebas.md. El archivo casos-carga.md cubre validadores DXF históricos | Alta para trazabilidad. T01 asociar evidencias del modo de entrega y diferenciar dobles de flujos reales | Propuesta en esta matriz. Pendiente revisión del equipo |
| D04 | Advertencia StarletteDeprecationWarning sobre httpx en TestClient | Baja. Verificar compatibilidad en mantenimiento antes de cambiar dependencias | Sin cambio. Repetir suite tras actualizar |
| ML01 | Intermedio 11/12 y planta de iluminación sin los cuatro interruptores. No hay cambio respecto de LAB 5 | Alta para cantidades definitivas. T04–10 revisión humana y T18 evaluación independiente | Abierto. T05–T11 permiten agregar faltantes y excluir falsas detecciones antes de confirmar. Se conserva el detector publicado |
| D07 | Ampliar el contrato rompió 8 pruebas que exigían las claves exactas de LAB 5 | Media. Ajustar aserciones al contrato nuevo, sin relajarlas | Corregido 16/12. Regresión 209 aprobadas |
| D08 | test_ml_fixtures compara bytes de PNG; en Linux difieren, también en main | Baja, ambiente | Abierto. Pasa en Windows |
| D09 | reviewed_at con y sin zona horaria entre /confirm y /results | Alta, RNF-04. Normalizar a UTC | Corregido 16/12. RV-I09 aprobado en SQLite y PostgreSQL |
| D10 | El visor saltaba a 2× al agregar y la fecha mostraba «p. m..» | Baja, usabilidad | Corregido 16/12. RV-S01–S06 repetidos |
| D11 | EX-S08: la Pantalla 04 medía 682 px de ancho en un teléfono de 375 px. El texto oculto para lectores de pantalla de la tabla escapaba del panel con desplazamiento | Media, RNF-03 | Corregido 17/12 con `position: relative` en el panel. EX-S04–S08 repetidos |

Al corregir, agregar una fila por ejecución con fecha, hash del código, versión del modelo, datos, pasos, resultado esperado y real, evidencia, responsable y estado. Vincular al defecto y conservar el registro inicial. Si falla, reabrir y repetir el caso afectado y la regresión relacionada. Las funcionalidades pendientes no cuentan como pruebas aprobadas ni como regresiones.

## Cierre académico

El peso mayor corresponde al documento integrador (35 %), seguido de evidencia y ciclo de corrección (25 %), plan por niveles y riesgo (20 %) y calidad general (20 %). Preparar un documento continuo que siga al proyectista desde el problema y la ERS hasta el UML, decisiones web y ML, implementación, pruebas y límites. Incluir al menos un recorrido de éxito y uno de fallo con referencias cruzadas. Conservar el enlace al commit evaluado y la matriz de cobertura. La entrega por UVirtual y la publicación en GitHub quedan fuera de esta etapa.

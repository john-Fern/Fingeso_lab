# Trazabilidad de requisitos · LAB 6

[Diagnóstico y evidencia](README.md) · [Tareas propuestas](PLAN.md)

La necesidad original es reducir el tiempo y los errores de contar símbolos en presupuestos de instalaciones. El proyectista debe poder comprobar el resultado antes de entregarlo. El sistema no calcula precios, presupuestos completos ni cumplimiento normativo. El administrador es un rol funcional. Para esta versión local se asumió un usuario sin autenticación.

## Verificación integrada de ML · 17/12/2026

El [plan consolidado](PLAN-PRUEBAS.md) enlaza RF-04 con la ejecución en CPU (ML-F01), RF-05 con la proyección y persistencia de centros (ML-F02), RF-06 con las cantidades vigentes tras correcciones (ML-F03) y RNF-01 con el tiempo HTTP y la comparación CPU (ML-F04). Una función implementada puede omitir símbolos. La [evaluación independiente](ml/final/README.md) documenta este riesgo y la necesidad de revisión. La decisión de cambiar de pesos sigue pendiente.

## De la formulación a la entrega

| Fuente local consultada | Aporte y cambio respecto al incremento |
|---|---|
| LAB 1, L1 - Boris Troncoso - Jonathan Fernandez - Bryan Alcarruz.pdf, pp. 1–3 | Problema, conteo DXF inicial, proceso incremental y riesgos de reconocimiento. La presentación sobre cubicación también contempla la alternativa ML |
| LAB 2, LAB2_BryanBorisJonathan.pdf, pp. 1–5 | 14 RF, 6 RNF, cinco casos de uso. Se mantienen prioridades e identificadores originales |
| Informe de cambios.pdf, 27 de octubre | Aplicación de escritorio sustituida por web local. PostgreSQL, conservación de resultados confirmados, historial y reexportación. El archivo de trabajo es temporal |
| LAB 3, LAB3_Diagramas_UML.pdf, pp. 2–7 | Plano, Cubicacion, Deteccion, ItemCubicacion, Categoria y repositorio. Secuencias de análisis y de exportación condicionada a REVISADA. Historial y reexportación se agregan al flujo |
| LAB 4, LAB4.pdf, pp. 4–16 | ServicioPlanos, ServicioAnalisis y ServicioCubicacion separan archivos, inferencia y revisión. Pantallas 01 a 06, marcadores, restauración y estados. Mantener una sola fuente para totales revisados |
| LAB 5, Informe_LAB5.pdf de la entrega, pp. 1–7 | Prototipo ML CPU y persistencia. El router de análisis coordina directamente la inferencia y el repositorio. No existe todavía todo el dominio propuesto |
| Enunciado LAB6 - Plan de pruebas y documentación técnica final.pdf, §§ 3–5 | Plan ejecutado a tres niveles, trazabilidad, resultados y defectos, documento integrador y enlace al repositorio. El plazo impreso es 07/12/2026 a las 23:59. No se verificó una prórroga en UVirtual |

No falta una fuente esencial para el diagnóstico. Para cerrar la entrega conviene confirmar con el equipo cualquier actualización posterior del enunciado, el formato de planilla aceptado y el alcance de los formatos adicionales. El informe de cambios no asigna nuevos números a historial y reexportación. Se mantienen por nombre y se indican vínculos, sin inventar identificadores de la ERS.

## Estado funcional comprobado

Actualizado hasta T15. [Exportación, historial y catálogo T12–T15](exportacion/README.md) · [Revisión T05–T11](revision/README.md) · [Ejecución del primer incremento](incremento-1/README.md) · [Diagnóstico anterior](README.md).

Los identificadores CP corresponden al informe de LAB 5, los PA, PD y PF al plan del equipo. Una referencia a un caso pendiente identifica su criterio, no una ejecución satisfactoria. Los módulos se indican respecto de backend/app, frontend/src y p3_detector_ml.

| ID / prioridad ERS | Estado | Caso de uso, diseño y evidencia | Trabajo |
|---|---|---|---|
| RF-01 P1 Cargar | Parcial | Pantalla 01 → routers/carga.py → ServicioPlanos. CP-01 PNG y JPG 201. [PDF y DXF](ml/adaptadores.md) solo se rasterizan fuera de la aplicación | T16 y T17 parciales |
| RF-02 P1 Validar | Implementado para imágenes | CP-02/03 y PP-01 a PP-04. Rechazos por tamaño, extensión y contenido. Falta ampliar al admitir formatos nuevos | T16–17 |
| RF-03 P1 Visualizar | Implementado para PNG/JPEG | CP-04. Miniatura, GET image por ID, visor con zoom, ajuste y desplazamiento, centros y recuperación tras F5. [Evidencia](incremento-1/README.md) | T03–04 completadas |
| RF-04 P1 Iniciar análisis | Implementado | Pantalla 02 → routers/analisis.py → detector.detect. CP-05 CPU real y CP-14 fallos ensayados con pruebas aisladas | T01 |
| RF-05 P1 Registrar | Implementado | Deteccion y RepositorioCubicaciones. CP-06 y PA-14. ID, tipo, x e y guardados. T04 presenta centros sin modificar el contrato. No persiste caja ni confianza, opcionales para esta ERS | T05 |
| RF-06 P1 Contar vigentes | Implementado | PD-11 a PD-13 y CP-07/08. Desde T05 respuesta.py cuenta solo las no excluidas y una revisada usa sus ítems. RV-U05, RV-I05 | T05–07 completadas |
| RF-07 P1 Consultar | Implementado | GET results, TablaResultados y ListaSimbolos. CP-09/10/11. Listado y totales sobreviven al reinicio. Desde T04 se puede localizar cada ID con coordenadas. Desde T14 las confirmadas también se consultan desde el historial. EX-I07, EX-S06 | T14 completada |
| RF-08 P2 Reclasificar | Implementado | CU-03 → Pantalla 02 → PATCH /symbols/{id} → ServicioCubicacion.reclasificar. Conserva ID y centro. RV-U07, RV-I03/I04, RV-S01/S03 | T06 completada |
| RF-09 P2 Excluir | Implementado | Exclusión lógica con Restaurar. RV-U07, RV-I05, RV-S01/S02 | T07 completada |
| RF-10 P2 Agregar faltante | Implementado | Clic en el visor → POST /symbols con origen MANUAL, validado contra el tamaño real del plano. RV-U02/U10, RV-I06/I07, RV-S05 | T08 completada |
| RF-11 P1 Confirmar | Implementado | Estado REVISADA, fecha e ItemCubicacion en una transacción; Pantalla 03 de solo lectura. RV-U08, RV-I09–I11/I16, RV-S01/S04/S07 | T09–11 completadas |
| RF-12 P1 Exportar | Implementado | CU «Exportar cubicación a planilla» → Pantalla 03 → GET /export → ServicioCubicacion.exportar → ExportadorXLSX. Solo REVISADA, cantidades desde ItemCubicacion, nombre como texto, hora de Chile. EX-U01–U09/U13, EX-I01–I06/I12, EX-S01/S03–S05 | T12–13 completadas |
| RF-13 P2 Catálogo | Implementado | CU «Configurar tipos de componentes» → Pantalla 05 → GET/PUT /catalog → ServicioCatalogo → tabla `categoria`. Al menos una habilitada; el análisis registra solo las habilitadas; lo confirmado no cambia. EX-U10/U11/U14, EX-I09–I11, EX-S02/S07 | T15 completada |
| RF-14 P3 Bloques DXF | Descartado | Estrategia condicional de LAB 2 sustituida por ML. El validador heredado ezdxf no es un detector. Rasterizar DXF se asocia a RF-01/02/04, sin reactivar RF-14 | T17 |
| Persistencia añadida | Implementado | CP-11/16 y RV-S07. Lo provisional queda en `deteccion` y lo confirmado en `item_cubicacion` con estado REVISADA | T09–11 completadas |
| Historial y reexportación añadidos | Implementado | Pantalla 04 → GET /history → RepositorioCubicaciones.listar_revisadas. Solo confirmadas, búsqueda por nombre, solo lectura y reexportación sin plano ni modelo. EX-U12, EX-I05/I07/I08/I11, EX-S01/S06 | T14 completada |
| Entrada PDF | Ampliación pendiente | No exigida en la ERS inicial. Actualmente se rechaza. Depende de límites, página y recorte de leyendas | T16 |

## Estado no funcional

| ID | Estado y evidencia | Cierre propuesto |
|---|---|---|
| RNF-01 Rendimiento | Modificado y verificado en entorno local. El informe de cambios conserva 120 s, traslada la medición al backend local. CP-15 con tres POST de 1920 × 1080 por debajo de 0,15 s cada uno en etapa 0 y 0,18 s en el incremento 1 | Conservar la imagen y su hash. Si se exige comparar con Windows de cuatro núcleos y 8 GB, falta repetir en ese perfil |
| RNF-02 Integridad | Implementado. CP-12 SHA-256 sin cambios hasta el análisis. Desde T11 la copia se retira al confirmar o cancelar, se conserva si falla el guardado y nunca se borra un archivo fuera de la carpeta de cargas (RV-U09, RV-I11/I12/I15). La exportación y la reexportación no necesitan la copia (EX-I05, EX-S01) | T11–14 completadas |
| RNF-03 Usabilidad | Implementado en la versión local. Carga, análisis, revisión, confirmación, descarga, historial y catálogo en el navegador sin consola (RV-S01–S06, EX-S04–S07), sin desborde a 375 px en las cinco pantallas (RV-S06, EX-S08, D11 corregido) | — |
| RNF-04 Consistencia | Implementado. Las rutas de revisión responden con el mismo armar_respuesta de GET, la versión impide pisar cambios y los totales revisados salen solo de ItemCubicacion (RV-I03/I08/I09, RV-S03/S07). Pantalla, historial y XLSX coinciden celda por celda, también tras reiniciar y cambiar el catálogo (EX-I01/I02/I11, EX-S01/S04) | — |
| RNF-05 Versionado | Implementado en LAB 5. CP-13, historial y PR acreditados. Material local de LAB 6 aún sin publicar | T00 y T20. Registrar versión exacta de cada nueva ejecución |
| RNF-06 Compatibilidad | Verificado en ejecuciones separadas. Las tres planillas de S04 (2/2/2, 1/2/3 y 0/0/0) se abrieron en Microsoft Excel 16 con las mismas cifras, como números y sin fórmulas (EX-S03). Calc 26.8 leyó y regrabó las tres planillas con idénticos totales en EX-C01 | Conservar evidencias por entorno. La repetición Excel COM sigue pendiente en este equipo |

## Decisiones que evitan pérdida de trabajo

1. El visor usa los centros originales y lee las dimensiones de la copia temporal sin modificarla durante la revisión. No hace falta cambiar los pesos ni almacenar todas las cajas.
2. Reanalizar reemplaza todas las detecciones. Resuelto en T06: con correcciones la API responde 409 salvo `discard_changes=true`, que la interfaz pide en un diálogo, y una cubicación revisada o cancelada no se puede reanalizar.
3. Separar estado de trabajo recuperable de historial confirmado. Al confirmar se guardan nombre, fecha e ítems finales en una transacción. Limpiar después la copia temporal con reintento seguro. La reexportación usa ítems guardados, no necesita el plano ni ejecutar YOLO.
4. El catálogo habilita clases conocidas para análisis futuros. Un nombre nuevo no enseña al modelo una clase nueva. Conservar los nombres históricos al reexportar. Resuelto en T15: el filtro se aplica al registrar el análisis y las confirmadas guardan sus ítems por categoría, así que el historial no cambia (EX-I11).
5. La planilla no recalcula. ExportadorXLSX escribe los ítems confirmados como números (sin fórmulas) y el nombre del proyecto siempre como texto, para que lo que se abre en Excel sea lo mismo que se confirmó y un nombre que empieza con «=» no se ejecute (T12, EX-U04, EX-I12).

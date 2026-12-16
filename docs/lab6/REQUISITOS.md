# Trazabilidad de requisitos · LAB 6

[Diagnóstico y evidencia](README.md) · [Tareas propuestas](PLAN.md)

La necesidad original es reducir el tiempo y los errores de contar símbolos en presupuestos de instalaciones. El proyectista debe poder comprobar el resultado antes de entregarlo. El sistema no calcula precios, presupuestos completos ni cumplimiento normativo. El administrador es un rol funcional. Para esta versión local se asumió un usuario sin autenticación.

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

Actualizado hasta T04. [Ejecución del primer incremento](incremento-1/README.md) · [Diagnóstico anterior](README.md).

Los identificadores CP corresponden al informe de LAB 5, los PA, PD y PF al plan del equipo. Una referencia a un caso pendiente identifica su criterio, no una ejecución satisfactoria. Los módulos se indican respecto de backend/app, frontend/src y p3_detector_ml.

| ID / prioridad ERS | Estado | Caso de uso, diseño y evidencia | Trabajo |
|---|---|---|---|
| RF-01 P1 Cargar | Parcial | Pantalla 01 → routers/carga.py → ServicioPlanos. CP-01 PNG y JPG 201. DXF no entra en la ruta ML | T17 |
| RF-02 P1 Validar | Implementado para imágenes | CP-02/03 y PP-01 a PP-04. Rechazos por tamaño, extensión y contenido. Falta ampliar al admitir formatos nuevos | T16–17 |
| RF-03 P1 Visualizar | Implementado para PNG/JPEG | CP-04. Miniatura, GET image por ID, visor con zoom, ajuste y desplazamiento, centros y recuperación tras F5. [Evidencia](incremento-1/README.md) | T03–04 completadas |
| RF-04 P1 Iniciar análisis | Implementado | Pantalla 02 → routers/analisis.py → detector.detect. CP-05 CPU real y CP-14 fallos ensayados con pruebas aisladas | T01 |
| RF-05 P1 Registrar | Implementado | Deteccion y RepositorioCubicaciones. CP-06 y PA-14. ID, tipo, x e y guardados. T04 presenta centros sin modificar el contrato. No persiste caja ni confianza, opcionales para esta ERS | T05 |
| RF-06 P1 Contar vigentes | Parcial | PD-11 a PD-13 y CP-07/08. counter.py y respuesta.py cuentan todas las filas y devuelven ceros. No existen exclusiones | T05–07 |
| RF-07 P1 Consultar | Implementado para el análisis | GET results, TablaResultados y ListaSimbolos. CP-09/10/11. Listado y totales sobreviven al reinicio. Desde T04 se puede localizar cada ID con coordenadas | T14 |
| RF-08 P2 Reclasificar | Pendiente | Pantalla 02 y ServicioCubicacion. Sin edición de categoría en API o UI | T06 |
| RF-09 P2 Excluir | Pendiente | Deteccion carece de estado de exclusión. El wireframe prevé restauración | T07 |
| RF-10 P2 Agregar faltante | Pendiente | No hay alta manual con coordenadas y origen MANUAL | T08 |
| RF-11 P1 Confirmar | Pendiente | Cubicacion solo admite PENDIENTE_ANALISIS, PENDIENTE_REVISION y FALLIDA. No hay estado REVISADA ni ítems finales | T09–11 |
| RF-12 P1 Exportar | Pendiente | Pantalla 03 y ExportadorXLSX no implementados. Requiere revisión confirmada | T12–13 |
| RF-13 P2 Catálogo | Pendiente | Encabezado inactivo. Tres categorías fijas en models/deteccion.py y constants/categorias.ts | T15 |
| RF-14 P3 Bloques DXF | Descartado | Estrategia condicional de LAB 2 sustituida por ML. El validador heredado ezdxf no es un detector. Rasterizar DXF se asocia a RF-01/02/04, sin reactivar RF-14 | T17 |
| Persistencia añadida | Parcial | CP-11/16. PostgreSQL guarda pendientes y detecciones, útil para recuperar la sesión. Falta distinguir el resultado definitivo de lo provisional | T09–11 |
| Historial y reexportación añadidos | Pendiente | Pantalla 04. GET por ID recupera un análisis, pero no lista confirmadas ni regenera archivos | T14 |
| Entrada PDF | Ampliación pendiente | No exigida en la ERS inicial. Actualmente se rechaza. Depende de límites, página y recorte de leyendas | T16 |

## Estado no funcional

| ID | Estado y evidencia | Cierre propuesto |
|---|---|---|
| RNF-01 Rendimiento | Modificado y verificado en entorno local. El informe de cambios conserva 120 s, traslada la medición al backend local. CP-15 con tres POST de 1920 × 1080 por debajo de 0,15 s cada uno en etapa 0 y 0,18 s en el incremento 1 | Conservar la imagen y su hash. Si se exige comparar con Windows de cuatro núcleos y 8 GB, falta repetir en ese perfil |
| RNF-02 Integridad | Parcial. CP-12 SHA-256 sin cambios para ocho entradas y sus copias hasta el análisis. Falta exportación y retirada de copias al confirmar o cancelar | T11–13. No borrar el original del usuario |
| RNF-03 Usabilidad | Parcial. Carga, análisis y consulta en Chromium. Falta revisar y exportar sin consola. PF-06 corregido en T02 y repetido con el visor a 375 y 1440 px | T02–13 |
| RNF-04 Consistencia | Pendiente de verificación completa. Coinciden SQL, POST, GET y UI para casos ensayados. Aún no se puede comparar con XLSX | T09–14. Probar tres escenarios con cambios |
| RNF-05 Versionado | Implementado en LAB 5. CP-13, historial y PR acreditados. Material local de LAB 6 aún sin publicar | T00 y T20. Registrar versión exacta de cada nueva ejecución |
| RNF-06 Compatibilidad | Pendiente. Sin archivo generado que abrir | T12–13. Abrir el mismo XLSX en Excel y LibreOffice Calc, contrastar categorías y cantidades |

## Decisiones que evitan pérdida de trabajo

1. El visor usa los centros originales y lee las dimensiones de la copia temporal sin modificarla durante la revisión. No hace falta cambiar los pesos ni almacenar todas las cajas.
2. Reanalizar hoy reemplaza todas las detecciones. Antes de ofrecer correcciones, acordar el bloqueo del reanálisis tras editar o pedir confirmación explícita para descartar cambios. No permitir que un resultado tardío sobrescriba una revisión confirmada.
3. Separar estado de trabajo recuperable de historial confirmado. Al confirmar se guardan nombre, fecha e ítems finales en una transacción. Limpiar después la copia temporal con reintento seguro. La reexportación usa ítems guardados, no necesita el plano ni ejecutar YOLO.
4. El catálogo habilita clases conocidas para análisis futuros. Un nombre nuevo no enseña al modelo una clase nueva. Conservar los nombres históricos al reexportar.

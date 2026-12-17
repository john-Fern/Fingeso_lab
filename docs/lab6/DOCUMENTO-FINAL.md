# CubicaPlanos · Documento técnico final

**Fundamentos de Ingeniería de Software · LAB6 · Plan de pruebas y documentación técnica final**

Universidad de Santiago de Chile · Profesor Joaquín Macías Cáceres

Equipo: Bryan Alcarruz (análisis y modelo), Jonathan Fernández (revisión de la cubicación), Boris Troncoso (resultados, exportación, historial y catálogo)

Repositorio: <https://github.com/john-Fern/Fingeso_lab> · 17-12-2026

Este documento junta en un solo recorrido lo que hicimos durante el semestre: el problema, la ERS, el diseño UML, la arquitectura, la implementación y las pruebas. Está pensado para que alguien que no participó pueda seguir el sistema desde el problema hasta la evidencia, y es la base de la presentación del LAB7. Cada sección enlaza al detalle que vive en el repositorio.

## Índice

1. [Problema y contexto](#1-problema-y-contexto)
2. [Requerimientos (ERS)](#2-requerimientos-ers)
3. [Modelo UML](#3-modelo-uml)
4. [Arquitectura y diseño orientado a objetos](#4-arquitectura-y-diseño-orientado-a-objetos)
5. [Implementación](#5-implementación)
6. [Pruebas](#6-pruebas)
7. [Recorridos de éxito y de falla](#7-recorridos-de-éxito-y-de-falla)
8. [Matriz de cobertura](#8-matriz-de-cobertura)
9. [Limitaciones y trabajo futuro](#9-limitaciones-y-trabajo-futuro)
10. [Fuentes y cómo reproducir](#10-fuentes-y-cómo-reproducir)

## 1. Problema y contexto

Para presupuestar una instalación eléctrica, el proyectista cuenta a mano en el plano cuántas luminarias, enchufes e interruptores hay. Ese conteo (la cubicación) toma tiempo y es fácil equivocarse: un símbolo que se pasa por alto o se cuenta dos veces cambia el presupuesto. CubicaPlanos reconoce esos símbolos en el plano, propone las cantidades por categoría y deja que el proyectista las revise antes de exportarlas a una planilla.

El sistema **no** calcula precios ni presupuestos completos ni revisa el cumplimiento normativo. Solo entrega cantidades revisadas por una persona.

**Actores.** El *proyectista* carga el plano, revisa y confirma la cubicación y la exporta. El *administrador* define qué categorías se reconocen. En esta versión local no hay inicio de sesión: el administrador es un rol funcional. El *mandante* recibe la planilla, pero no usa el sistema.

**Cómo cambió el proyecto.** En el LAB1 la idea era contar bloques de AutoCAD en archivos DXF. En el LAB2 dejamos esa estrategia como alternativa (RF-14) y elegimos reconocer los símbolos en una imagen con un modelo de aprendizaje automático, porque muchos planos llegan como imagen o PDF y los bloques no siempre tienen nombres confiables. El informe de cambios del 27-10 reemplazó la aplicación de escritorio por una aplicación web local con PostgreSQL, y agregó guardar las cubicaciones confirmadas, el historial y la reexportación. El archivo del plano pasó a ser temporal.

**Por qué importa la revisión humana.** El modelo se equivoca: en el plano intermedio de prueba omite una luminaria y en un plano real (Casa C) no detectó los cuatro interruptores (defecto ML01). Por eso el flujo obliga a revisar y confirmar antes de exportar, y la planilla sale solo de lo confirmado.

## 2. Requerimientos (ERS)

Los requerimientos son los del LAB2, con los identificadores y prioridades originales (P1 esencial, P2 deseable, P3 opcional). La última columna dice dónde quedaron al cierre del LAB6; el detalle está en [REQUISITOS.md](REQUISITOS.md).

### 2.1 Funcionales

| ID | Requerimiento | Prioridad | Caso de uso | Estado final |
|---|---|---|---|---|
| RF-01 | Cargar plano | P1 | Cargar y visualizar plano | Implementado para PNG y JPEG (DXF fuera de la ruta ML) |
| RF-02 | Validar archivo (formato, tamaño, contenido) | P1 | Cargar y visualizar plano | Implementado para imágenes, máximo 10 MiB |
| RF-03 | Visualizar plano | P1 | Cargar y visualizar plano | Implementado: visor con zoom, desplazamiento y marcadores |
| RF-04 | Iniciar análisis | P1 | Analizar símbolos y obtener cantidades | Implementado, YOLO11n en CPU |
| RF-05 | Registrar detecciones (tipo y ubicación) | P1 | Analizar símbolos y obtener cantidades | Implementado |
| RF-06 | Calcular cantidades por categoría | P1 | Analizar símbolos y obtener cantidades | Implementado, cuenta solo las vigentes |
| RF-07 | Consultar resultados | P1 | Revisar y confirmar cubicación | Implementado, también desde el historial |
| RF-08 | Reclasificar detección | P2 | Revisar y confirmar cubicación (CU-03) | Implementado |
| RF-09 | Excluir detección | P2 | CU-03 | Implementado, con restaurar |
| RF-10 | Agregar símbolo faltante | P2 | CU-03 | Implementado, con un clic en el plano |
| RF-11 | Confirmar revisión | P1 | CU-03 | Implementado |
| RF-12 | Exportar planilla XLSX | P1 | Exportar cubicación a planilla | Implementado |
| RF-13 | Configurar catálogo de componentes | P2 | Configurar tipos de componentes | Implementado |
| RF-14 | Análisis por bloques DXF | P3 | Analizar símbolos y obtener cantidades | Descartado (reemplazado por ML) |
| — | Guardar cubicación confirmada (informe de cambios) | — | CU-03 ampliado | Implementado |
| — | Consultar historial (informe de cambios) | — | Consultar historial | Implementado |
| — | Reexportar cubicación (informe de cambios) | — | Reexportar cubicación | Implementado |

### 2.2 No funcionales

| ID | Requerimiento | Cómo se verifica | Estado final |
|---|---|---|---|
| RNF-01 | Rendimiento: análisis en 120 s o menos | Tres análisis de un PNG de 1920 × 1080 (CP-15) | Cumple en el equipo local (0,15 a 0,18 s con el modelo cargado) |
| RNF-02 | Integridad y manejo temporal del plano | Hash del original, copia temporal retirada al confirmar o cancelar | Cumple |
| RNF-03 | Usabilidad | Recorridos en el navegador sin consola, mensajes con salida, 375 px | Cumple en la versión local |
| RNF-04 | Consistencia de resultados | Pantalla, historial y planilla iguales; control de versión | Cumple |
| RNF-05 | Versionado | Git, ramas por persona y PR | Cumple |
| RNF-06 | Compatibilidad con Excel y LibreOffice Calc | Abrir las tres planillas y contrastar cantidades | Excel 16 en la prueba histórica de Boris y Calc 26.8 en la verificación actual sin interfaz |

### 2.3 Casos de uso

El LAB2 definió cinco casos de uso y el informe de cambios agregó dos:

1. **Cargar y visualizar plano** (RF-01 a RF-03).
2. **Analizar símbolos y obtener cantidades** (RF-04 a RF-06).
3. **CU-03 · Revisar y confirmar cubicación** (RF-07 a RF-11).
4. **Exportar cubicación a planilla** (RF-12). Precondición: la cubicación está revisada.
5. **Configurar tipos de componentes** (RF-13), del administrador.
6. **Consultar historial** (informe de cambios).
7. **Reexportar cubicación** (informe de cambios). Precondición: la cubicación está en el historial.

## 3. Modelo UML

El LAB3 propuso el modelo de contexto, el diagrama de clases y la secuencia de «Analizar símbolos y obtener cantidades». Los diagramas de esta sección muestran el modelo **tal como quedó implementado**; las diferencias con el LAB3 se explican en 4.4.

### 3.1 Clases del dominio y su persistencia

```mermaid
classDiagram
    direction LR
    class Plano {
        id
        nombre
        archivo_original
        ruta_temporal [0..1]
    }
    class Cubicacion {
        id
        estado : EstadoCubicacion
        version
        fecha_revision
        motivo_error
    }
    class Deteccion {
        id
        tipo
        x, y
        origen : OrigenDeteccion
        tipo_original
        excluida
    }
    class ItemCubicacion {
        categoria
        cantidad
    }
    class Categoria {
        clave
        nombre
        habilitada
    }
    class CatalogoComponentes {
        consultar()
        actualizar(claves)
        habilitadas()
    }
    class EstadoCubicacion {
        <<enumeration>>
        PENDIENTE_ANALISIS
        PENDIENTE_REVISION
        FALLIDA
        REVISADA
        CANCELADA
    }
    class OrigenDeteccion {
        <<enumeration>>
        AUTO
        MANUAL
    }
    Plano "1" -- "1" Cubicacion
    Cubicacion "1" *-- "0..*" Deteccion
    Cubicacion "1" *-- "0..3" ItemCubicacion
    CatalogoComponentes "1" o-- "1..3" Categoria
    Cubicacion ..> EstadoCubicacion
    Deteccion ..> OrigenDeteccion
```

- **Composición** Cubicacion → Deteccion e ItemCubicacion: no existen sin su cubicación.
- **Agregación** CatalogoComponentes → Categoria: una categoría sigue existiendo aunque se deshabilite (por eso se deshabilita y no se borra).
- La **ruta temporal** del plano queda nula después de confirmar o cancelar: una cubicación del historial conserva el nombre del plano y la fecha, pero ya no el archivo (RNF-02).
- **ItemCubicacion** guarda las cantidades confirmadas, una fila por categoría. Es la única fuente del historial y de la planilla (RNF-04).

### 3.2 Estados de la cubicación

```mermaid
stateDiagram-v2
    [*] --> PENDIENTE_ANALISIS : cargar plano (RF-01/02)
    PENDIENTE_ANALISIS --> PENDIENTE_REVISION : analizar (RF-04 a RF-06)
    PENDIENTE_ANALISIS --> FALLIDA : el detector no puede leer el plano
    FALLIDA --> PENDIENTE_REVISION : volver a analizar
    PENDIENTE_REVISION --> PENDIENTE_REVISION : reclasificar, excluir, agregar (RF-08 a RF-10)
    PENDIENTE_REVISION --> REVISADA : confirmar (RF-11)
    PENDIENTE_REVISION --> CANCELADA : cancelar
    REVISADA --> REVISADA : exportar o reexportar (RF-12, sin cambios)
    REVISADA --> [*]
    CANCELADA --> [*]
```

Solo PENDIENTE_REVISION admite cambios y solo REVISADA se puede exportar. Cada estado que no corresponde responde 409 con un mensaje propio. Esto se probó estado por estado (RV-U03, EX-U08, EX-I04).

### 3.3 Secuencia de «Exportar cubicación a planilla»

```mermaid
sequenceDiagram
    participant F as Frontend
    participant A as ApiRest
    participant S as ServicioCubicacion
    participant R as Repositorio
    participant X as ExportadorXLSX
    F->>A: GET /export
    A->>S: exportar(id)
    S->>R: buscar_cubicacion(id)
    alt no existe
        A-->>F: 404
    else no está REVISADA
        S-->>A: EstadoNoPermitido
        A-->>F: 409 con el motivo
    else REVISADA
        S->>R: items_confirmados(id)
        S->>X: exportar(datos)
        X-->>S: bytes XLSX
        S-->>A: Planilla
        A-->>F: 200 y el archivo
    end
```

El proyectista presiona «Descargar planilla (XLSX)» en la Pantalla 03 o en el historial (Pantalla 04). La ruta está en `routers/exportacion.py`; si la cubicación no existe o no está revisada responde 404 o 409 sin cambiar nada, y si está revisada entrega `cubicacion-{id}-{nombre}.xlsx`, que el navegador guarda como una descarga normal.

La reexportación desde el historial usa exactamente la misma secuencia: no necesita el plano ni ejecutar el modelo.

## 4. Arquitectura y diseño orientado a objetos

### 4.1 Estilo

En el LAB4 elegimos **cliente-servidor en capas con un repositorio central**. El navegador ejecuta la interfaz React y habla solo con la API REST. El backend se divide en API, aplicación, dominio e infraestructura, y PostgreSQL es el repositorio que comparten todos los servicios. Descartamos el monolito sin capas (cambiar el detector afectaría todo) y los microservicios (mucha operación para un equipo de tres y difícil asegurar que lo revisado sea lo exportado).

```mermaid
flowchart LR
    subgraph Navegador
        UI["React + TypeScript<br/>Pantallas 01 a 05"]
    end
    subgraph Backend["Backend FastAPI (un proceso)"]
        API["ApiRest<br/>routers/*.py"]
        SP["ServicioPlanos"]
        SA["Análisis<br/>routers/analisis.py"]
        SC["ServicioCubicacion"]
        SCat["ServicioCatalogo"]
        DET["Detector YOLO11n<br/>p3_detector_ml"]
        EXP["ExportadorXLSX"]
        REP["RepositorioCubicaciones<br/>y catálogo"]
        TMP[("Carpeta temporal<br/>de planos")]
    end
    DB[("PostgreSQL 16")]
    UI -- "HTTP, JSON y multipart" --> API
    API -- "XLSX" --> UI
    API --> SP & SA & SC & SCat
    SP --> TMP
    SA --> DET
    SA --> REP
    SC --> EXP
    SC --> REP
    SCat --> REP
    REP -- SQL --> DB
```

### 4.2 Componentes y dónde están en el código

| Capa | Componente del LAB4 | Implementación | Responsable |
|---|---|---|---|
| Presentación | Frontend | `frontend/src`: Pantalla 01 `PaginaCarga`, 02 y 03 `PaginaAnalisis` (+ `VisorPlano`, `ListaSimbolos`, `TablaResultados`), 04 `PaginaHistorial`, 05 `PaginaCatalogo`; cliente REST en `services/api.ts` | Todos |
| API | ApiRest | `backend/app/routers`: `carga`, `analisis`, `resultados`, `revision`, `exportacion`, `historial`, `catalogo` | Todos |
| Aplicación | ServicioPlanos | `services/servicio_planos.py`: valida, guarda y retira la copia temporal | Jon (LAB5), Bryan (T03), Jon (T11) |
| Aplicación | ServicioAnalisis | `routers/analisis.py`: ejecuta el detector, filtra por catálogo y registra (ver 4.4) | Bryan, Boris (filtro T15) |
| Aplicación | ServicioCubicacion | `services/servicio_cubicacion.py`: reclasificar, excluir, agregar, confirmar, cancelar y exportar | Jon (T05–T11), Boris (T13) |
| Aplicación | ServicioCatalogo | `services/servicio_catalogo.py` | Boris (T15) |
| Dominio | Plano, Cubicacion, Deteccion, ItemCubicacion, Categoria | `models/*.py` (SQLAlchemy) y reglas en `services/respuesta.py` (conteo de vigentes) | Boris (LAB5), Jon (T05), Boris (T15) |
| Infraestructura | Detector | `p3_detector_ml`: YOLO11n en CPU con pesos del repositorio | Bryan |
| Infraestructura | ExportadorXLSX | `services/exportador_xlsx.py` con openpyxl | Boris (T12) |
| Infraestructura | Repositorios | `database/repositorio.py`, `repositorio_catalogo.py`, migraciones en `migraciones.py` | Boris (LAB5), Jon (T05), Boris (T14–T15) |

### 4.3 Contrato REST

| Ruta | Para qué | Caso de uso |
|---|---|---|
| `POST /api/projects` | Subir el plano (multipart) | Cargar y visualizar |
| `GET /api/projects/{id}/image` | Ver el plano por ID | Cargar y visualizar |
| `POST /api/projects/{id}/analyze` | Analizar (`discard_changes=true` si hay correcciones) | Analizar |
| `GET /api/projects/{id}/results` | Cantidades, símbolos, estado y versión | Analizar, CU-03 |
| `PATCH /api/projects/{id}/symbols/{sid}` | Reclasificar o excluir/restaurar | CU-03 |
| `POST /api/projects/{id}/symbols` | Agregar faltante | CU-03 |
| `POST /api/projects/{id}/confirm` y `/cancel` | Cerrar la cubicación | CU-03 |
| `GET /api/projects/{id}/export` | Descargar la planilla XLSX | Exportar y reexportar |
| `GET /api/history?q=&limit=` | Confirmadas, la más reciente primero | Consultar historial |
| `GET` y `PUT /api/catalog` | Ver y guardar las categorías habilitadas | Configurar tipos de componentes |

Todas las rutas que cambian una cubicación reciben la `version` que el cliente está viendo; si no coincide responden 409. La documentación interactiva queda en `http://127.0.0.1:8006/docs`.

### 4.4 Decisiones de diseño y diferencias con el LAB3/LAB4

| Decisión | Por qué | Requerimiento |
|---|---|---|
| Detector YOLO11n local en CPU en vez de un proveedor externo | Sin costo por uso, sin enviar planos a terceros y medible; el LAB3 dejaba abierto el proveedor | RF-04/05, RNF-01 |
| RF-14 (bloques DXF) descartado; DetectorBloquesDXF no se implementó | Los nombres de bloque no son confiables y la ruta ML cubre imágenes | RF-14 |
| El análisis se coordina en `routers/analisis.py` y no en una clase ServicioAnalisis | Decisión del LAB5 para llegar al prototipo; las responsabilidades (catálogo, detector, registro) son las del LAB4 | RF-04 a RF-06 |
| Exclusión lógica y origen de cada detección | Se puede restaurar (recuperabilidad del wireframe) y cada cambio queda identificable | RF-09/10 |
| Campo `version` y bloqueo `SELECT … FOR UPDATE` | Dos pestañas, doble clic o confirmar algo distinto de lo que se vio | RNF-04 |
| Totales confirmados en ItemCubicacion | Una sola fuente para pantalla, historial y planilla | RNF-04 |
| Migración versionada M001 en vez de recrear tablas | La base del equipo ya tenía datos | RNF-05 |
| Copia temporal retirada después de confirmar, con reintento | Si el guardado falla no se pierde el plano; nunca se borra un archivo fuera de la carpeta de cargas | RNF-02 |
| Planilla con números (sin fórmulas) y nombres como texto | El total es el mismo en cualquier programa y un nombre como `=1+1` no se ejecuta | RF-12, RNF-04/06 |
| Catálogo con `habilitada` y tabla vacía = todas habilitadas | No se borran categorías (agregación del LAB3) y una base del LAB5 funciona sin migrar | RF-13 |
| El catálogo filtra al analizar; la revisión manual usa las tres categorías | Es lo que dice la secuencia del LAB3; la persona tiene la última palabra | RF-13, CU-03 |

## 5. Implementación

### 5.1 Tecnologías

Python 3.12, FastAPI, SQLAlchemy 2.1 y PostgreSQL 16 en el backend; ultralytics con YOLO11n y PyTorch para CPU en el detector; openpyxl y tzdata para la planilla; React 19, TypeScript y Vite 8 en el frontend. Las pruebas usan pytest, `node --test` y Playwright. PostgreSQL corre en Docker en `127.0.0.1:55436` con la base `lab6_local` para la aplicación y `lab6_pytest` para las pruebas, que se recrea en cada ejecución.

### 5.2 Cómo se construyó

Trabajamos con ramas por persona y PR a `main`, siguiendo el [plan del LAB6](PLAN.md) (tareas T00 a T20).

| Incremento | Tareas | Qué agregó | Detalle |
|---|---|---|---|
| LAB5 | Prototipo | Carga, validación, análisis con YOLO, persistencia y tabla de resultados | [Plan de pruebas LAB5](../lab5/plan-pruebas.md) |
| 1 (Bryan) | T00–T04 | Arranque reproducible, regresión con PostgreSQL y CPU real, interfaz a 375 px, plano por ID y visor con marcadores | [incremento-1](incremento-1/README.md) |
| 2 (Jon) | T05–T11 | Reclasificar, excluir, agregar, confirmar, cancelar, versión y copia temporal | [revision](revision/README.md) |
| 3 (Boris) | T12–T15 | Planilla XLSX, descarga, historial, reexportación y catálogo | [exportacion](exportacion/README.md) |
| Cierre | T20 | Este documento y el [plan de pruebas consolidado](PLAN-PRUEBAS.md) | — |

En T16 y T17 se probaron adaptadores independientes sin cambiar el formulario de carga. T18 cerró con la comparación de reserva y T19 queda pendiente de decisión sobre el despliegue.

### 5.3 La aplicación funcionando

| Pantalla | Qué hace | Captura |
|---|---|---|
| 01 · Nueva cubicación | Nombre del proyecto y plano PNG/JPEG con vista previa y validación | [carga](incremento-1/carga.png) |
| 02 · Análisis y revisión | Visor con marcadores, cantidades por categoría y lista de símbolos con reclasificar, excluir y agregar | [corregido](revision/evidencia/02_corregido.png) |
| 03 · Cubicación revisada | Solo lectura, descarga de la planilla y enlace al historial | [descarga](exportacion/evidencia/08_pantalla03_descarga.png) |
| 04 · Historial | Confirmadas con búsqueda, abrir y volver a descargar | [historial](exportacion/evidencia/10_historial.png) |
| 05 · Catálogo de componentes | Habilitar o deshabilitar categorías | [catálogo](exportacion/evidencia/12_catalogo_sin_interruptores.png) |

![Pantalla 02 con correcciones](revision/evidencia/02_corregido.png)

### 5.4 La planilla

La planilla `cubicacion-{id}-{nombre}.xlsx` tiene la hoja **Cubicación** (proyecto, N.º, plano, fecha de revisión y de generación en hora de Chile, y la tabla Partida / Descripción / Unidad / Cantidad con Luminaria, Enchufe, Interruptor y Total) y la hoja **Detalle** (cada símbolo con su ID, tipo, posición, origen, estado y tipo original). Hay ejemplos reales en [exportacion/evidencia](exportacion/evidencia/).

### 5.5 Detección y revisión de cantidades

Elegimos YOLO11n por su tamaño, su inferencia local en CPU y la posibilidad de localizar las tres clases en una pasada por segmento. El aprendizaje por transferencia partió de pesos COCO y adaptó el detector a la simbología eléctrica. Se generaron 300 escenas a partir de once referencias de Casa C y se amplió el conjunto a 420 con negativos difíciles. El modelo de LAB5 conservó doce épocas iniciales y seis de continuación. Se mantienen la [procedencia y licencia](../../p3_detector_ml/models/model.json).

El detector publicado recorre segmentos de 640 × 640 con solape de 128 px. Traslada las cajas a las coordenadas del plano, asigna a cada centro una única región y elimina solapamientos redundantes con NMS global a IoU 0,45. Los cortes de luminarias, enchufes e interruptores son 0,35, 0,35 y 0,25. El backend filtra el catálogo y registra los centros. La pantalla de revisión permite cotejar el plano y corregir clase, exclusiones y faltantes. Solo las cantidades confirmadas llegan al historial y al XLSX.

El laboratorio amplió los fondos, escalas, contrastes, grosores y orientaciones. Al candidato de 660 imágenes y ocho épocas siguieron Contexto A y B con 1.536 imágenes y seis y ocho épocas. La combinación mantuvo 2.196 imágenes de entrenamiento y 222 de validación. Se detuvo en la época 22 y conservó la 17. Los [85 símbolos de desarrollo](ml/combinado/README.md) sirvieron para seleccionar los perfiles. Esta integración no entrenó ni recalibró modelos.

En la [evaluación independiente](ml/final/README.md), Especialistas L+I obtuvo F1 micro 0,311 sobre los dos colegios, frente a 0,169 del publicado. Omitió 118 de 157 símbolos. En Casa E, de la familia de Casa C, el combinado individual obtuvo 0,933. Se preparó un adaptador de Especialistas para evaluación local. La versión entregable sigue utilizando el detector publicado y requiere cotejo humano.

## 6. Pruebas

El plan completo, con los casos de todo el equipo, está en el [plan de pruebas consolidado](PLAN-PRUEBAS.md). Aquí va el resumen.

**Estrategia.** Modelo en V con tres niveles. Las *unitarias* prueban reglas con dobles (fake de repositorio, stub y mock de ServicioPlanos). Las de *integración* pasan por la API REST, los servicios y una base real, cada una en SQLite y en PostgreSQL 16, con el detector reemplazado por predicciones reales guardadas. Las de *sistema* no usan dobles: API en otro proceso, PostgreSQL, YOLO en CPU, React en el navegador y la planilla abierta en Excel. Cada nivel tiene casos de validación (uso normal) y de defectos (particiones de equivalencia, valores límite y las guías de Whittaker).

**Prioridad por riesgo.** Primero lo que haría más daño: que la planilla o el historial digan algo distinto de lo que se revisó, que se exporte algo sin revisar o que se pierda una revisión. Después pérdida de datos al migrar, ediciones que se pisan y el borrado del original; luego entradas inválidas y mensajes; al final la presentación.

**Regresión integrada de 4e226ce.** En Windows con PostgreSQL 16.16 y el detector publicado pasaron 376 pruebas Python, 52 subpruebas y 27 pruebas Node. Hubo cuatro omisiones y cero fallos. La compilación finalizó correctamente. Se verificaron las tres planillas en Calc. El [plan consolidado](PLAN-PRUEBAS.md) distingue esta ejecución de la evidencia histórica de Excel.

**Ejecución anterior del equipo.** La regresión del 17-12-2026 previa a integrar ML terminó con **315 pruebas aprobadas, 4 omitidas y 0 fallidas** en pytest (357,84 s, con PostgreSQL 16.16 y YOLO en CPU), y 27 de 27 en Node. Las omitidas son tres casos que solo aplican a PostgreSQL en su variante SQLite, y la verificación en Excel (EX-S03), que se aprobó en una ejecución anterior y después quedó bloqueada por el equipo de prueba (D12). En esa ejecución quedó pendiente la comprobación de S04 en LibreOffice Calc. La prueba posterior EX-C01 verificó las tres planillas en Calc. La evidencia de Excel 16 corresponde a EX-S03 en el entorno anterior.

| Parte | Aprobadas | Omitidas | Fallidas |
|---|---|---|---|
| Carga, análisis, resultados y visor (LAB5 y Bryan) | 109 | 1 | 0 |
| Revisión (Jon) | 101 | 2 | 0 |
| Exportación, historial y catálogo (Boris) | 105 | 1 | 0 |
| Frontend en Node | 27 | 0 | 0 |

**Defectos y riesgo residual.** Durante el LAB 6 se registraron D01 a D12, ML01 y ML02. Se corrigieron y volvieron a probar los defectos de severidad media o alta de D01 a D12 y el error del evaluador ML02. Siguen abiertos D04 (aviso de obsolescencia), D08 (diferencias de bytes en PNG en Linux) y D12 (automatización de Excel en el entorno de prueba). ML01 sigue abierto con severidad alta para las cantidades. La revisión manual permite corregir omisiones y falsos positivos antes de confirmar. El detector conserva sus limitaciones y el criterio de término del plan sigue pendiente. El ciclo completo está en la sección 5 del [plan consolidado](PLAN-PRUEBAS.md#5-defectos-y-ciclo-de-corrección).

## 7. Recorridos de éxito y de falla

### 7.1 Éxito: de un plano a la planilla

«El proyectista analiza el plano de una casa sencilla. El modelo detecta 2 luminarias, 2 enchufes y 2 interruptores, pero una luminaria en realidad es un enchufe, un enchufe está repetido y falta un interruptor».

| Paso | Qué hace el proyectista | Qué pasa en el sistema | Prueba |
|---|---|---|---|
| 1 | Sube `01_sencillo.png` con un nombre | `POST /projects` valida tipo, tamaño y contenido y guarda una copia temporal. Estado PENDIENTE_ANALISIS | CP-01, S01 |
| 2 | Presiona «Analizar plano» | YOLO detecta 6 símbolos; se registran los de categorías habilitadas. 2/2/2 | CP-05/07, RV-S01 |
| 3 | Cambia una luminaria a enchufe, excluye un enchufe y agrega un interruptor con un clic | Cada cambio sube la versión. 1/3/2 → 1/2/2 → 1/2/3. Se ve tras F5 | RV-S01 |
| 4 | «Confirmar revisión» y revisa el resumen | En una transacción: REVISADA, fecha e ítems 1/2/3. Se borra la copia del plano | RV-I09, RV-S07 |
| 5 | «Descargar planilla (XLSX)» | La planilla dice 1/2/3/6, lo mismo que la pantalla | EX-I02, EX-S01, EX-S04 |
| 6 | Una semana después, Historial → buscar → «Descargar XLSX» | Sin plano ni modelo, la reexportación es idéntica celda por celda, también tras reiniciar la API | EX-S01, EX-S06 |

![Pantalla 03 con la descarga](exportacion/evidencia/08_pantalla03_descarga.png)

### 7.2 Fallas y cómo responde el sistema

| Situación | Respuesta esperada | Resultado | Prueba |
|---|---|---|---|
| Se sube un PDF, un archivo vacío o uno de más de 10 MiB | 422 o 413 con el motivo, sin crear el proyecto | Correcto | CP-02/03, PP-01–04 |
| El detector no puede leer el plano | Estado FALLIDA con el motivo; se puede volver a analizar | Correcto | CP-14, PA-30 |
| Dos pestañas editan la misma cubicación | La segunda recibe 409, se avisa y se carga la versión vigente | Correcto | RV-S03 |
| Se intenta exportar antes de confirmar | No hay botón; la API responde 409 «Confirma la revisión antes de exportar la planilla» | Correcto | EX-I04, EX-S05 |
| Se corta la red al descargar | Error junto al botón; reintentar descarga y la cubicación no cambia | Correcto | EX-S05 |
| Falla el guardado al confirmar | Rollback: sigue pendiente y la copia del plano no se borra | Correcto | RV-I11 |
| Un proyecto se llama `=HYPERLINK(...)` | La planilla lo muestra como texto, no como fórmula | Correcto | EX-U04, EX-I12 |
| El administrador deja el catálogo vacío | Guardar se desactiva y la API responde 422 | Correcto | EX-I09, EX-S07 |
| El modelo omite símbolos o propone falsos positivos (ML01) | El proyectista compara el listado con el plano, agrega faltantes y excluye errores antes de confirmar | Abierto, con mitigación manual | RV-S01, ML-F05 |

![Error de red al descargar, con reintento](exportacion/evidencia/09_descarga_sin_conexion.png)

## 8. Matriz de cobertura

Cada requerimiento lleva a su diseño, su código y sus pruebas. ✔ = probado y aprobado en la regresión final, ◐ = parcial, — = no aplica.

| Requerimiento | Diseño (LAB3/LAB4) | Código | Unitarias | Integración | Sistema | Estado |
|---|---|---|---|---|---|---|
| RF-01 | ServicioPlanos, Plano | `routers/carga.py`, `servicio_planos.py` | PP-01–09 | PA-01–07, PA-23 | CP-01, S01 | ✔ |
| RF-02 | Plano.validar() | `servicio_planos.py`, `utils/archivo.ts` | PP-01–09, U01 | CP-02/03 | S01 | ✔ |
| RF-03 | PlanoImagen.obtenerImagen() | `GET /image`, `VisorPlano` | visor.test.mjs | CP-04 | T04 (navegador) | ✔ |
| RF-04 | ServicioAnalisis, Detector | `routers/analisis.py`, `p3_detector_ml` | — | CP-05/14, PA-16/28/30, EX-I10 | S01, CP-15, ML-F01 | ✔ |
| RF-05 | Deteccion, Cubicacion.agregarDeteccion() | `repositorio.py` | U02, EX-U11 | PA-14/17/18, CP-06 | S01, ML-F02 | ✔ |
| RF-06 | Cubicacion.calcularTotales() | `respuesta.py`, `counter.py` | PD-11–13, RV-U05 | RV-I05 | CP-07/08, ML-F03 | ✔ |
| RF-07 | ApiRest | `GET /results`, `TablaResultados` | — | PA-24–32, CP-09–11, EX-I07 | PF-01–05, EX-S06 | ✔ |
| RF-08 | Deteccion.reclasificar() | `ServicioCubicacion.reclasificar` | RV-U07 | RV-I03/I04 | RV-S01/S03 | ✔ |
| RF-09 | Deteccion.excluir() | `cambiar_exclusion` | RV-U05/U07 | RV-I05 | RV-S01/S02 | ✔ |
| RF-10 | OrigenDeteccion.MANUAL | `agregar_faltante`, `utils/visor.ts` | RV-U02/U10 | RV-I06/I07 | RV-S01/S05 | ✔ |
| RF-11 | Cubicacion.confirmar(), ItemCubicacion | `confirmar` | RV-U03/U08 | RV-I09–I11/I16 | RV-S01/S04/S07 | ✔ |
| RF-12 | ExportadorXLSX, Cubicacion.estaRevisada() | `exportador_xlsx.py`, `exportar`, `BotonDescarga` | EX-U01–U09/U13 | EX-I01–I06/I12 | EX-S01/S03–S05 | ✔ |
| RF-13 | CatalogoComponentes, Categoria | `servicio_catalogo.py`, `PaginaCatalogo` | EX-U10/U11/U14 | EX-I09–I11 | EX-S02/S07 | ✔ |
| RF-14 | DetectorBloquesDXF | — | — | — | — | Descartado |
| Historial | RepositorioCubicaciones.listar() | `listar_revisadas`, `PaginaHistorial` | EX-U12 | EX-I07/I08 | EX-S01/S06 | ✔ |
| Reexportar | obtenerPorId(), ExportadorXLSX | `exportar` desde la Pantalla 04 | — | EX-I05/I11 | EX-S01/S06 | ✔ |
| RNF-01 | Detector en CPU | `p3_detector_ml` | — | — | CP-15, ML-F04 | ✔ (equipo local) |
| RNF-02 | Almacenamiento temporal | `retirar_copia`, `limpiar_pendientes` | RV-U09 | CP-12, RV-I11/I12/I15, EX-I05 | RV-S07, EX-S01 | ✔ |
| RNF-03 | Wireframe LAB4 | CSS y componentes comunes | — | — | S02, RV-S06, EX-S05/S07/S08 | ✔ |
| RNF-04 | Ítems como única fuente | `armar_respuesta`, `version`, `exportar` | RV-U04, EX-U09 | PA-19/21, RV-I03/I08/I09, EX-I01/I02/I06/I11 | RV-S03/S07, EX-S01/S04 | ✔ |
| RNF-05 | Git y PR | Repositorio, ramas por persona | — | Aislamiento T00 | — | ✔ |
| RNF-06 | XLSX estándar | `exportador_xlsx.py` | EX-U01 | — | EX-S03 (Excel) | Excel histórico y Calc actual (EX-C01) |

## 9. Limitaciones y trabajo futuro

- **ML01.** En Isabel ningún perfil recuperó los doce interruptores. El conteo refleja las detecciones vigentes y puede diferir de la instalación real. T18 cuantifica el riesgo. T19 requiere aceptación por clase y revisión del equipo antes de sustituir el modelo.
- **Formatos.** La interfaz admite PNG/JPEG. Los [adaptadores de PDF y DXF](ml/adaptadores.md) rasterizan regiones en local. Siguen pendientes selección y previsualización web, límites del servicio e integración. RF-14 por bloques sigue descartado.
- **Compatibilidad.** Excel 16 se comprobó anteriormente. Se verificó la lectura y regrabación en Calc 26.8 sin interfaz. Esta prueba no evalúa la apariencia al imprimir.
- **Sin usuarios ni permisos.** Es una versión local para un puesto; cualquiera puede cambiar el catálogo.
- **Categorías nuevas.** El catálogo habilita o deshabilita las tres que el modelo conoce. Una categoría nueva exige entrenar el modelo.
- **Rendimiento medido en un solo equipo.** RNF-01 se cumple con holgura en el equipo local, pero no se repitió en el equipo mínimo de la ERS.

## 10. Fuentes y cómo reproducir

**Fuentes del proyecto.** LAB1 (problema y alcance), LAB2 (ERS y casos de uso), Informe de cambios del 27-10, LAB3 (UML), LAB4 (arquitectura y wireframe), LAB5 (prototipo y plan de pruebas) y el enunciado del LAB6. En el repositorio: [README](../../README.md), [PLAN](PLAN.md), [REQUISITOS](REQUISITOS.md), [plan de pruebas consolidado](PLAN-PRUEBAS.md) y los README de cada incremento.

**Reproducir.** Seguir el [README de la raíz](../../README.md): crear el entorno, `python tools/lab6.py db`, `python tools/lab6.py test` y los dos lanzadores. Las variables `LAB6_BROWSER_PYTHON`, `LAB6_CHROME` y `LAB6_EXCEL` activan las pruebas del navegador y de Excel (ver la sección 7 del [plan de pruebas de exportación](exportacion/PLAN-PRUEBAS.md#7-cómo-repetir-las-pruebas)).

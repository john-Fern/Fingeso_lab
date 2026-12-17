# LAB6 · Revisión de la cubicación (T05 a T11)

Jonathan Fernández · Rama `feature/lab6-jon` · 16-12-2026 · [Plan de pruebas](PLAN-PRUEBAS.md) · [Evidencia](evidencia/) · [Plan del equipo](../PLAN.md)

## Qué faltaba

Después del LAB5 y del primer incremento de Bryan (T00 a T04), el sistema ya analizaba el plano y mostraba los centros detectados, pero el proyectista solo podía mirar. No podía corregir lo que el modelo confundió u omitió ni dejar la cubicación cerrada. Esto pesa porque el modelo sí se equivoca: en el plano intermedio omite una luminaria y en la Casa C no detecta los cuatro interruptores (ML01). La revisión humana es el control principal ante esos errores, y sin ella no se puede exportar nada confiable.

Mi parte fueron las tareas T05 a T11 del [plan](../PLAN.md), que cubren RF-08 a RF-11 y el caso de uso CU-03 «Revisar y confirmar cubicación». En el LAB5 yo tenía el ticket opcional P1-07 «PATCH de corrección», así que esto es su continuación.

## Qué se puede hacer ahora

En la Pantalla 02, después de analizar:

1. **Reclasificar (RF-08).** Cada fila de la lista tiene un selector de tipo. El símbolo conserva su ID y su centro, y queda marcado «antes: Luminaria».
2. **Excluir y restaurar (RF-09).** «Excluir» deja de contar el símbolo, pero no lo borra: aparece tachado y con «Restaurar».
3. **Agregar faltante (RF-10).** Se elige L, E o I en el panel Revisión y se hace clic en el plano donde está el símbolo. Se guarda con origen manual y se dibuja como un cuadrado.
4. **Confirmar (RF-11).** Un diálogo muestra las cantidades que se van a guardar. Al aceptar, la cubicación queda Revisada y de solo lectura (Pantalla 03), y se borra la copia temporal del plano.
5. **Cancelar.** Descarta la cubicación y también borra la copia temporal.

Si hay correcciones y se presiona «Volver a analizar», la pantalla avisa que se perderán y pide confirmarlo. Las cantidades siempre las calcula el backend, que cuenta solo las detecciones vigentes.

## Cómo lo resolví y por qué

**Reglas en ServicioCubicacion.** En el LAB4 dividimos el servicio original en tres: ServicioPlanos, ServicioAnalisis y ServicioCubicacion. Al último le tocaba «reclasificar, excluir, agregar faltantes, recalcular, confirmar o cancelar», así que lo implementé tal cual en `backend/app/services/servicio_cubicacion.py`. El router `routers/revision.py` solo valida el JSON y delega, y el repositorio solo guarda. Así se mantienen la alta cohesión y el bajo acoplamiento del LAB4, y las reglas se pueden probar sin base de datos.

**Modelo de estados.** Agregué REVISADA y CANCELADA a EstadoCubicacion, los dos estados que faltaban del LAB3. Solo PENDIENTE_REVISION admite cambios. Antes, un reanálisis podía reemplazar una revisión sin avisar. Ahora la API responde 409 si la cubicación ya está cerrada o si tiene correcciones y no se confirmó que se descartan.

**Exclusión lógica y origen.** La tabla `deteccion` ahora guarda `origen` (la enumeración OrigenDeteccion del LAB3), `tipo_original` y `excluida`. No borro las excluidas por dos razones: se pueden restaurar (el principio de recuperabilidad que usamos en el wireframe) y cada cambio queda identificable. Una detección cuenta como corrección si es manual, si está excluida o si su tipo difiere del original.

**Versión para no pisar cambios.** Cada cambio sube un número `version` en la cubicación, y el cliente envía la versión que está viendo. Si no coincide, la API responde 409 y la pantalla carga la versión vigente. Esto resuelve tres casos de una vez: dos pestañas abiertas, el doble clic al agregar y confirmar algo distinto de lo que se vio. Además, las operaciones bloquean la fila (`SELECT … FOR UPDATE`) en PostgreSQL, igual que el análisis de Bryan.

**Totales confirmados en ItemCubicacion.** Al confirmar se guardan la fecha y una fila por categoría en `item_cubicacion`, todo en una transacción. Desde ahí, las cantidades de una cubicación revisada salen de esos ítems y no se recalculan. Así la exportación (T12 y T13) y el historial (T14) tienen una sola fuente, que es lo que pide RNF-04. El repositorio ofrece `items_confirmados()` para eso.

**Migración en vez de recrear tablas.** `create_all` no agrega columnas a tablas existentes, y la base `lab6_local` del equipo ya tiene datos. Por eso escribí `database/migraciones.py` con una migración versionada (M001) que se aplica sola al iniciar la API. Agrega las columnas sin tocar filas, marca las detecciones antiguas como automáticas y se revierte completa si algo falla.

**Copia temporal (RNF-02).** La copia se borra después de confirmar o cancelar, no antes. Si la confirmación falla, la transacción se revierte y la copia sigue ahí para reintentar. Si lo que falla es el borrado (por ejemplo, el archivo está abierto en Windows), la confirmación igual queda guardada y la API reintenta la limpieza la próxima vez que inicia. Nunca se borra un archivo que esté fuera de la carpeta de cargas, así que el original del usuario no corre riesgo.

## Contrato REST

Las cinco rutas devuelven la cubicación completa con el mismo `armar_respuesta` de `/results`.

| Método y ruta | Cuerpo | Respuesta |
|---|---|---|
| `PATCH /api/projects/{id}/symbols/{symbol_id}` | `{"type": "enchufe", "version": 3}` o `{"excluded": true, "version": 3}` | 200. 404 si el símbolo no es del proyecto, 409 por estado o versión, 422 si el cuerpo es inválido |
| `POST /api/projects/{id}/symbols` | `{"type": "interruptor", "x": 320, "y": 420, "version": 4}` | 201 con `created_id`. 422 si el punto está fuera del plano |
| `POST /api/projects/{id}/confirm` | `{"version": 5}` | 200 con `status: "reviewed"` y `reviewed_at` |
| `POST /api/projects/{id}/cancel` | `{"version": 5}` | 200 con `status: "cancelled"` |
| `POST /api/projects/{id}/analyze?discard_changes=true` | — | Necesario si hay correcciones. Sin él responde 409 |

El JSON mantiene todas las claves del LAB5 y suma `version`, `reviewed_at` y `corrections`. En cada símbolo agrega `origin`, `excluded` y `original_type`.

## Trazabilidad

| Requerimiento (LAB2) | Caso de uso (LAB2) | Diseño (LAB3/LAB4) | Implementación | Pruebas |
|---|---|---|---|---|
| RF-08 Reclasificar | CU-03 | ServicioCubicacion, Deteccion, Pantalla 02 | `reclasificar`, `PATCH /symbols/{id}`, selector en ListaSimbolos | RV-U07, RV-I03, RV-I04, RV-S01, RV-S03 |
| RF-09 Excluir detección | CU-03 | Deteccion (excluida), restaurar del wireframe | `cambiar_exclusion`, botones Excluir y Restaurar | RV-U05, RV-U07, RV-I05, RV-S01, RV-S02 |
| RF-10 Agregar faltante | CU-03 | OrigenDeteccion MANUAL, modo «Agregar faltante» | `agregar_faltante`, `POST /symbols`, `puntoEnPlano` en el visor | RV-U02, RV-U10, RV-I06, RV-I07, RV-S01, RV-S05 |
| RF-11 Confirmar revisión | CU-03 | EstadoCubicacion REVISADA, ItemCubicacion, Pantalla 03 | `confirmar`, `POST /confirm`, diálogo de confirmación | RV-U03, RV-U08, RV-I09 a RV-I11, RV-I16, RV-S01, RV-S04, RV-S07 |
| RF-06 Contar vigentes | CU-02, CU-03 | Cubicacion recalcula | `vigentes()` en `respuesta.py` | RV-U05, RV-I05 |
| RNF-02 Integridad | — | Copia temporal del LAB4 | `retirar_copia`, `limpiar_pendientes` | RV-U09, RV-I11, RV-I12, RV-I15, RV-S07 |
| RNF-04 Consistencia | — | Una sola fuente de totales | `armar_respuesta`, `version`, `fecha_iso` | RV-U04, RV-I03, RV-I08, RV-I09, RV-S03, RV-S07 |
| RNF-03 Usabilidad | — | Familiaridad, uniformidad y recuperabilidad | Panel Revisión, diálogos, marcas | RV-S04, RV-S06 |

## Resultados

La regresión completa del 16-12 terminó con 209 pruebas aprobadas, 3 omitidas (solo aplican a PostgreSQL y se saltan en SQLite) y 1 fallida por el ambiente (D08). De esas, 47 son unitarias, 52 de integración y 2 de sistema de esta parte. En Node pasaron 13 de 13, y el recorrido de Bryan en el navegador (T04) siguió aprobado con la nueva pantalla. Encontré y corregí tres defectos propios (D07, D09 y D10). Todo está en el [plan de pruebas](PLAN-PRUEBAS.md#5-defectos-y-ciclo-de-corrección).

![Pantalla 02 con correcciones](evidencia/02_corregido.png)

## Lo que queda para las tareas siguientes

- T12 a T14 (planilla XLSX, descarga e historial) pueden leer `items_confirmados()` y el estado `reviewed`. No implementé la exportación porque no era parte de T05 a T11.
- El wireframe tenía un botón «Deshacer». No lo agregué: Restaurar y volver a elegir el tipo cubren la recuperación, y un deshacer general necesitaría guardar un historial de cambios.
- **Para el equipo:** la próxima vez que inicien la API sobre `lab6_local` se aplicará la migración M001. No borra datos, pero conviene respaldar antes con `docker exec fingeso-lab6-db pg_dump -U lab6 lab6_local > respaldo.sql`.

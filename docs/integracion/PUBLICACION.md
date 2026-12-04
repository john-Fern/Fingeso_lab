# Revisión de publicación de la integración ML

Rama: `feature/lab5-integracion-ml`. Fecha: 03-12-2026.

## Revisión del remoto y alcance

Se actualizaron las referencias con `git fetch origin`. No hay cambios nuevos respecto de la base integrada: `feature/lab5-carga` sigue en `1ae4b1f`, `base/esqueletos` en `7e279ba`, y `main`/`lab5` en `99a7ac8`. La rama de destino no existía al revisarla.

La publicación se limita a esta rama, mediante push normal con refspec explícito, sin merges ni reescritura del historial. El respaldo del detector se conserva en su rama original.

## Archivos revisados

No se incluyen entornos virtuales, node_modules, builds, cachés, uploads, archivos .env reales, copias experimentales ni PDF originales. Se conservan pruebas, métricas y capturas útiles. Se consolidaron las reglas duplicadas de .gitignore sin retirar exclusiones.

Los ejemplos de configuración no contienen credenciales reales. La referencia al secreto administrado por GitHub en el workflow no es un token publicado. Ese workflow heredado no se activa al hacer push a esta rama y no se modificó para desplegar nada.

## Memoria solo para pruebas

El repositorio temporal se habilita únicamente con `LAB5_LOCAL_ML=1`; el ejemplo configura 0. Sin activación explícita, permanece el 503 de persistencia pendiente y no se registra el GET temporal. Los scripts de demo lo activan deliberadamente. Es memoria de un solo proceso, se pierde al reiniciar y no sustituye PostgreSQL de Boris.

## Modelo distribuible

Con autorización de Bryan se quitaron seis rutas locales de los metadatos de una copia. El original se conserva fuera de esta rama. No se cambiaron valores aprendidos, clases, umbrales, segmentación ni NMS.

- 508 entradas ZIP ajenas a los metadatos permanecen idénticas byte a byte.
- Los 499 tensores del state_dict conservan dtype y valores exactos.
- Las predicciones CPU de los cinco planos son exactamente iguales, incluidas categorías, cajas, centros y confianza.
- SHA original: `7016d11c691c8c85cd45407cc1967e130a6f0a1d7bbe0549f417b8e3af736411`.
- SHA de distribución: `48881e9266bda42244ebb418cce1618c13d1a1bc85441e7fe71100ff5f3e1ebe`.

El hash del archivo cambia por sus metadatos. El manifiesto y la comprobación de integridad del detector se actualizaron a la copia distribuible. Las evidencias anteriores conservan el hash original como registro histórico.

Procedimiento: `tools/prepare_model_distribution.py ORIGINAL.pt COPIA_NUEVA.pt`. Requiere el original aprobado, rechaza sobrescrituras y verifica las demás entradas ZIP. Véase [modelo-distribucion.json](modelo-distribucion.json).

## Pruebas

- 35 pruebas del backend aprobadas con la copia saneada y YOLO real en CPU.
- 16 pruebas del detector y los planos aprobadas.
- Compilación TypeScript/Vite aprobada.
- Sin conflictos Git pendientes ni errores de whitespace.

Se mantiene una advertencia de deprecación del cliente HTTP de pruebas de Starlette, sin fallos asociados. No se entrenó ni se instaló otro modelo.

## Limitaciones conservadas

Siguen pendientes PostgreSQL, repositorio transaccional, contador/respuesta y resultados definitivos de Boris. La vista actual es un resumen funcional, no toda la revisión, edición o exportación de P2. El modelo mantiene baja sensibilidad a interruptores en planos reales; el conjunto sintético no demuestra generalización.

Licencia y procedencia: `p3_detector_ml/models/` y `docs/P3-03.md`. El informe INTEGRACION-LOCAL.md y los JSON previos documentan el estado histórico de sus verificaciones; este informe añade la revisión para distribución y publicación.

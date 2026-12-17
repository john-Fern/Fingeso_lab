# Entrega técnica · PDF y DXF para inferencia

16/12/2026 · T16/T17 · Extensión de RF-01–05, RNF-01/02. [Código de los adaptadores](../../../tools/ml6/raster.py) · [Pruebas](../../../tests/test_ml6_raster.py)

La aplicación publicada acepta PNG/JPEG. Estos adaptadores se ejecutan fuera del servidor y producen un PNG para el mismo detector. Ningún nombre de bloque, capa o entidad decide la clase eléctrica. Las capas sirven para limitar el dibujo visible.

## Ejecución local

Desde la raíz, con Python 3.12 y entorno aislado. Si el detector CPU ya funciona, basta con instalar el archivo de dependencias opcionales. Se probaron PyMuPDF 1.27.2.3 y ezdxf 1.4.5. Antes de distribuir el conversor, revisar las condiciones de uso de PyMuPDF y del material recibido.

```powershell
python -m pip install -r requirements-cpu.txt
python -m pip install -e .
python -m pip install -r tools/ml6/requirements-inputs.txt
python -m pip install pytest
python -m pytest tests/test_ml6_raster.py -q
```

Ejemplo con archivos autorizados del equipo. Ajustar página y región al plano concreto. En DXF se indica el denominador de escala del dibujo. El directorio y los nombres de salida son privados y nuevos en cada ejecución.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.ml6.raster import render_pdf, render_dxf
from p3_detector_ml import detect

with TemporaryDirectory() as tmp:
    out = Path(tmp)
    pdf = render_pdf("planta.pdf", out/"planta.png",
                     page=1, roi=(100, 120, 560, 540), dpi=300)
    cad = render_dxf("instalacion.dxf", out/"cad.png", scale=50, dpi=300)
    for raster in (pdf, cad):
        print(raster.width, raster.height, raster.dpi)
        for d in detect(raster.path):
            original = raster.source(d["x"], d["y"])
            print(d["type"], d["x"], d["y"], original)
```

- **PDF**. Página desde 1. `roi=(x0,y0,x1,y1)` en puntos de la hoja ya rotada, origen superior izquierdo, Y creciente hacia abajo. Sin región se intenta la página completa. Elegir una planta sin leyenda ni tablas. Se omiten las anotaciones PDF. Una hoja escaneada conserva las limitaciones del original, incluso a mayor resolución.
- **DXF**. Espacio modelo 2D, Y hacia arriba. Región en unidades CAD. Sin región se usa la extensión visible más un margen del 2 %. `scale=50` representa 1 a 50. Si faltan unidades indicar `mm_per_unit=1` para milímetros o `1000` para metros, previa confirmación del autor. Se puede pasar `layers=["ARCH_WAND"]` para entidades de primer nivel en capas visibles con nombre exacto. Se representan las inserciones geométricamente en negro sobre blanco. Comprobar fuentes, capas anidadas y entidades especiales con una referencia visual.
- **Salida**. `Raster(path,width,height,dpi,sx,sy,tx,ty)`. `pixel(x,y)` aplica `(sx*x+tx,sy*y+ty)` y `source(u,v)` invierte esa transformación. En PDF se incluye el redondeo del recorte y en DXF se invierte Y. Conservar el raster, la página, región, escala y transformación mientras se necesiten. Para visualizar marcadores reutilizar sobre el mismo PNG los centros x/y del contrato. Para una caja en coordenadas CAD invertir las esquinas y reordenar sus mínimos y máximos.
- **Responsabilidades futuras**. El servicio deberá controlar acceso, tipo, tamaño, conversión, tiempo y memoria del proceso y custodiar el original y el PNG. El cliente deberá mostrar la página y región elegidas y colocar los marcadores sobre ese PNG. El directorio temporal del ejemplo desaparece al salir del bloque. En una integración con revisión diferida habrá que aplicar el ciclo de vida del proyecto. Nunca devolver rutas privadas al cliente.

## Fallos y límites

| Situación | Respuesta recomendada para la integración |
|---|---|
| `ValueError` por archivo vacío, extensión, formato ilegible, PDF protegido, página o región inválida | Solicitar archivo legible sin contraseña, una página existente y región válida |
| Región vacía, unidades ausentes, escala inválida, capas invisibles o referencia externa | Pedir unidades, escala y capas correctas o un DXF autocontenido en espacio modelo |
| Entrada mayor de 32 MiB, DPI fuera de 72–600, más de 10.000 px por lado o 16 MP de salida | Seleccionar una región menor o reducir DPI. Validar dimensiones antes de abrir el detector |
| PDF con imagen interna mayor de 40 MP, DXF con más de 100.000 entidades registradas o matriz de más de 10.000 inserciones | Rechazar la conversión y solicitar una versión simplificada. Los topes no sustituyen el aislamiento del proceso |
| Destino existente, `OSError`, `ImportError` o error nativo de biblioteca | Usar otro destino privado, verificar espacio y entorno. Registrar diagnóstico interno sin exponer trazas al usuario |
| `ModeloNoDisponibleError`, `DependenciaNoDisponibleError`, `InferenciaError` o `PlanoIlegibleError` | Distinguir error del detector de raster inválido. Conservar el diagnóstico y evitar guardar un cero ficticio |
| `detect` devuelve `[]` sin excepción | Procesamiento válido sin coincidencias. Permitir inspección del plano |

## Evidencia de terceros a 300 dpi

Acceso público consultado el 16/12/2026. Mantener los originales, PNG y huellas exclusivamente en `.runtime/inferencia/`. Los vínculos son para trazabilidad y no acreditan licencia de redistribución. Los denominadores empleados son de ensayo, sin certificación de escala de obra.

| Fuente | Escala | Salida en px | Comprobación |
|---|---:|---:|---|
| [Instalación eléctrica de Rau Elektrik](https://github.com/Rau-Elektrik/elektroplan/blob/9bf49d83cff7a20d476a039be82b9316ceb469ee/beispiele/Beispiel%20Installationsplan%20CAD.dxf) | 50 | 2538 × 2371 | 117 entidades de modelo, 39 inserciones. 123/123 puntos de muros sobre trazos. Solo tres capas eléctricas, 2388 × 2225 |
| [Planta arquitectónica de JSCAD](https://github.com/jscad/sample-files/blob/master/dxf/dxf-parser/floorplan.dxf) | 6 | 1967 × 1867 | 191/191 puntos sobre trazos de muro |
| [Geometría georreferenciada de ezdxf](https://github.com/mozman/ezdxf/blob/aa64a27b38efce32af0a696d817efce61eb3e516/tests/test_01_dxf_entities/houses_of_parliament_georeferenced.dxf) | 1500 | 1942 × 2321 | Extensión y trazos visibles |
| Ejemplos conceptuales de 20vision, [cabaña](https://raw.githubusercontent.com/20vision/house-plans/45652185832bb97ccd45fd67f560263f5b5f962b/plans/1-bedroom-cottage-house-plans/plan-level1.dxf) y [nivel 2](https://raw.githubusercontent.com/20vision/house-plans/45652185832bb97ccd45fd67f560263f5b5f962b/plans/1-5-story-house-plans/plan-level2.dxf) | 100 | 2288 × 1859 y 2592 × 2225 | Controles adicionales, excluidos de la evidencia de obra real |

Ejecutar `python -m tools.ml6.check_cad .runtime/inferencia/fuentes` con `instalacion.dxf` y `floorplan.dxf`. Se comprueba una ventana de 5 × 5 px sobre cada punto medio de segmentos rectos consecutivos, trazo con gris menor de 240 y retorno a coordenadas fuente con error máximo de 1e-6 unidades. Los 314 controles pasaron. En JSCAD variaron 29 píxeles en una repetición y 24 en otra, hasta 2 niveles de gris. Comparar geometría en vez de exigir igualdad binaria. Los otros cuatro PNG se reprodujeron byte a byte en la segunda ejecución.

El detector publicado procesó la instalación completa y devolvió 3 enchufes y 1 luminaria. La muestra alemana no tiene anotaciones chilenas de referencia. Este control prueba el recorrido DXF → PNG → detector. Sigue pendiente disponer de un DXF eléctrico chileno de obra con referencia manual.

## PDF preparados para otra evaluación

Página 1 en Casa E y Colegio Isabel la Católica. Página 9 en Fernando Durán. Los recortes se generaron a 300 dpi sin pasar por el modelo. Las coordenadas, dimensiones, URL y SHA-256 están en `.runtime/inferencia/fuentes.json`.

| Fuente | Región en puntos | PNG |
|---|---|---|
| [Casa E](https://demoinmobiliaria.cl/storage/2025/03/ELEC-PL-05-AS-BUILT-IL-EN-C.C-Y-E.U-CASA-TIPO-E.pdf), enchufes | 370,205,1105,710 | 3064 × 2105 |
| Misma lámina, alumbrado | 370,916,1105,1430 | 3064 × 2143 |
| [Colegio Isabel la Católica, San Fernando, MOP 115966](https://aph.mop.gob.cl/wp-content/plugins/planimetria/inc/pdf/115966.pdf), ala norte del segundo nivel | 562,248,2470,599 | 7951 × 1463 |
| [Conservación Fernando Durán, CMQ](https://cmq.cl/site/wp-content/uploads/2020/12/PROYECTO-DE-CONSERVACION-FERNANDO-DURAN.pdf#page=9), enchufes del primer nivel, bloque A | 296,460,452,1318 | 651 × 3576 |

Casa E comparte familia gráfica con Casa C y se había mencionado en el trabajo histórico. Tratarla como control de transferencia. Isabel la Católica aporta una planta escaneada. Fernando Durán incluye una zona con tomas muy próximas, útil para evaluar la supresión de duplicados. Los documentos [106284](https://aph.mop.gob.cl/wp-content/plugins/planimetria/inc/pdf/106284.pdf) y [106288](https://aph.mop.gob.cl/wp-content/plugins/planimetria/inc/pdf/106288.pdf) se descartaron por no aportar otra planta interior adecuada. Antes de evaluar, fijar parámetros, elaborar la referencia humana sin ver detecciones y reportar cada proyecto por separado.

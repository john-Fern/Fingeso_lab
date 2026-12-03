# Dependencias para comenzar P3-04

Revisión del remoto realizada al retomar P3-02 el 30-11-2026 mediante GitHub y `git fetch`/`git ls-remote --heads origin`.

## Estado observado

- Remoto: `john-Fern/Fingeso_lab`, única rama publicada `main`.
- HEAD remoto: `99a7ac8df7f60d46cd2c774e102449f0a9ef8763`.
- Único archivo publicado: `README.md`. Sin pull requests encontrados.
- No están publicadas `lab5`, `base/esqueletos`, `base/datos` ni las ramas de funcionalidades.
- Rama local con P3-02/P3-03: la rama local de respaldo P3-03; cambios locales sin commit ni push.
- Los issues #2, #4, #8 y #13 siguen abiertos, con criterios pendientes. Esto describe lo publicado, no demuestra ausencia de trabajo local de los compañeros.

## Insumos listos de Bryan

- P3-03: `detect(ruta)` en CPU, salida exacta `type/x/y`, pesos seleccionados incluidos, carga única, errores de archivo/modelo, sin dependencia de CUDA.
- P3-02: cinco PNG con referencias, capturas del contrato, métricas e instrucciones de integración. El caso intermedio tiene una omisión ML conocida: 11 detecciones frente a 12 componentes reales.
- El método del motor no necesita FastAPI ni PostgreSQL para sus pruebas. P3-04 sí requiere los módulos compartidos siguientes; no se crearon sustitutos en este cierre.

## Dependencias del equipo

| Responsable / ticket | Entrega necesaria | Uso en P3-04 |
|---|---|---|
| Equipo / T00 | Rama `lab5` y estructura base acordada | Elegir la base de integración y la ubicación definitiva de imports sin inventar otra arquitectura |
| Jon / [P1-01 #2](https://github.com/john-Fern/Fingeso_lab/issues/2) | FastAPI, configuración, router de análisis y dependencias compartidas | Incorporar posteriormente el endpoint en la aplicación existente |
| Jon / carga de archivos | Aceptar PNG/JPEG, validar contenido y almacenar una ruta recuperable | El detector ML no acepta el DXF que aún describen los tickets originales; PDF exige un acuerdo de renderizado previo |
| Boris / [P2-01 #4](https://github.com/john-Fern/Fingeso_lab/issues/4) | PostgreSQL, sesión/transacciones, modelos y repositorio | Recuperar el proyecto/cubicación y reemplazar detecciones sin duplicar filas |
| Boris / [P2-03 #8](https://github.com/john-Fern/Fingeso_lab/issues/8) | `count_components` y `armar_respuesta(cubicacion)` | Devolver las tres categorías, total e IDs persistentes desde los datos guardados |

El repositorio de Boris debe exponer o acordar las firmas de `buscar_cubicacion`, `reemplazar_detecciones` y acceso a la ruta del plano. Los estados acordados en el issue son `PENDIENTE_ANALISIS`, `PENDIENTE_REVISION` y `FALLIDA`, con equivalentes API `uploaded`, `analyzed` y `failed`. Falta verificar esas interfaces contra código publicado.

## Contrato del ticket P3-04 que queda pendiente

[P3-04 #13](https://github.com/john-Fern/Fingeso_lab/issues/13) solicita `POST /api/projects/{id}/analyze`, con dependencia explícita de P3-03 y P2-03:

1. Proyecto inexistente: 404.
2. Invocar `detect(ruta)` y reemplazar las detecciones mediante el repositorio en una transacción; repetir análisis no debe duplicar filas.
3. Plano ilegible: estado `FALLIDA`, motivo y respuesta 422. Un error de instalación/pesos no es un archivo de usuario ilegible; acordar su manejo separado.
4. Responder con `armar_respuesta()` usando datos persistidos.

El issue menciona una respuesta simulada transitoria. No se implementó aquí ni se considera equivalente a una integración funcional. La UI y una futura exportación deben reflejar detecciones persistidas, no sustituirlas por la verdad de referencia de los fixtures.

## Dependencias de ejecución

El motor conserva su `pyproject.toml` y `requirements-cpu.txt`: Ultralytics, Pillow y runtime PyTorch/torchvision CPU. Jon deberá incorporar o instalar este paquete en el entorno del backend cuando exista la base. FastAPI, Uvicorn, SQLAlchemy, psycopg y PostgreSQL pertenecen a la base compartida, no fueron añadidos en P3-02. No se incorpora ezdxf al detector ML.

P3-04 no comenzó. P3-02 se detiene con documentación y evidencias listas, sin mensajes enviados a compañeros, modificaciones remotas, commits ni push.

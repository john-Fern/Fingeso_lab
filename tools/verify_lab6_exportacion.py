"""LAB6 · Exportación, historial y catálogo (Boris) · Pruebas del SISTEMA en el navegador (caja negra).

Se invoca desde backend/tests/test_sistema_exportacion.py con la API real (PostgreSQL lab6_pytest
y YOLO en CPU). Recorre la interfaz como el proyectista y el administrador, sin mirar el código:

- EX-S04 (RF-12): confirmar una cubicación y descargar la planilla desde la Pantalla 03. Lo que
  dice el XLSX es lo mismo que la tabla en pantalla.
- EX-S05 (RF-12, defectos): sin confirmar no hay descarga y la API responde 409; si la red falla al
  descargar, se ve el error junto al botón y al reintentar funciona, sin cambiar la cubicación.
- EX-S06 (historial y reexportación): encontrar la cubicación en la Pantalla 04, filtrarla, abrirla
  en solo lectura y volver a descargarla.
- EX-S07 (RF-13): en la Pantalla 05, Cancelar no guarda, no se puede dejar el catálogo vacío y, sin
  interruptores, el mismo plano da 2/2/0 con YOLO real. Al final se deja como estaba.
- EX-S08 (RNF-03): Pantallas 03, 04 y 05 sin desborde horizontal a 375 px.

Guarda capturas, planillas y un registro en .runtime/exportacion/.
"""
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen

from openpyxl import load_workbook
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SALIDA = ROOT / ".runtime/exportacion"
PUERTO_WEB = int(os.getenv("LAB6_EXPORTACION_WEB_PORT", "15178"))
WEB = f"http://127.0.0.1:{PUERTO_WEB}"
PLANO = ROOT / "tests/fixtures/ml/01_sencillo.png"


def preparar(pagina, errores):
    pagina.on("pageerror", lambda error: errores.append(str(error)))
    pagina.set_default_timeout(15000)
    pagina.set_viewport_size({"width": 1440, "height": 950})


def captura(pagina, nombre):
    pagina.screenshot(path=SALIDA / f"{nombre}.png", full_page=True, animations="disabled")


def conteo(pagina):
    tabla = pagina.locator(".tabla-resultados").first
    expect(tabla).to_be_visible()
    return [int(t) for t in tabla.locator("tbody td").all_text_contents()] + [
        int(tabla.locator("tfoot td").text_content())]


def esperar_conteo(pagina, esperado):
    expect(pagina.locator(".tabla-resultados").first.locator("tfoot td")).to_have_text(str(esperado[-1]))
    for _ in range(50):
        if conteo(pagina) == esperado:
            return
        time.sleep(.1)
    assert conteo(pagina) == esperado, (conteo(pagina), esperado)


def nuevo_proyecto(pagina, api, nombre, esperado):
    pagina.goto(WEB + "/cargar")
    pagina.get_by_label("Nombre del proyecto").fill(nombre)
    pagina.get_by_test_id("selector-archivo").set_input_files(PLANO)
    pagina.get_by_role("button", name="Subir plano").click()
    expect(pagina.locator(".visor__plano img")).to_be_visible()
    pid = pagina.url.rstrip("/").split("/")[-1]
    with pagina.expect_response(f"{api}/api/projects/{pid}/analyze", timeout=120000) as respuesta:
        pagina.get_by_role("button", name="Analizar plano", exact=True).click()
    assert respuesta.value.ok
    esperar_conteo(pagina, esperado)
    return pid


def confirmar_en_pantalla(pagina, api, pid):
    pagina.get_by_role("button", name="Confirmar revisión").click()
    with pagina.expect_response(f"{api}/api/projects/{pid}/confirm"):
        pagina.get_by_role("dialog").get_by_role("button", name="Confirmar", exact=True).click()
    expect(pagina.get_by_text("Cubicación revisada", exact=True)).to_be_visible()


def descargar(pagina, boton, nombre_local):
    with pagina.expect_download() as descarga:
        boton.click()
    archivo = SALIDA / nombre_local
    descarga.value.save_as(archivo)
    return descarga.value.suggested_filename, archivo


def partidas(archivo):
    hoja = load_workbook(BytesIO(archivo.read_bytes()))["Cubicación"]
    return [hoja.cell(row=f, column=4).value for f in range(10, 14)]


def sin_desborde(pagina, registro, etapa):
    pagina.set_viewport_size({"width": 375, "height": 900})
    pagina.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    real = pagina.evaluate("document.documentElement.scrollWidth")
    registro[f"EX-S08 {etapa} 375 px"] = real
    assert real == 375, (etapa, real)
    pagina.set_viewport_size({"width": 1440, "height": 950})


def ex_s04_s05(navegador, api, registro, errores):
    pagina = navegador.new_page(accept_downloads=True)
    preparar(pagina, errores)
    pid = nuevo_proyecto(pagina, api, "EX-S04 Casa sencilla", [2, 2, 2, 6])
    ruta = f"{api}/api/projects/{pid}"

    # EX-S05a: sin confirmar no hay botón de descarga y la API lo rechaza con su motivo.
    expect(pagina.get_by_role("button", name="Descargar planilla (XLSX)")).to_have_count(0)
    bloqueo = pagina.request.get(ruta + "/export")
    assert bloqueo.status == 409 and "Confirma la revisión" in bloqueo.json()["detail"]
    registro["EX-S05 exportar sin confirmar"] = {"status": bloqueo.status, "detail": bloqueo.json()["detail"]}

    # EX-S04: confirmar y descargar desde la Pantalla 03.
    confirmar_en_pantalla(pagina, api, pid)
    en_pantalla = conteo(pagina)
    boton = pagina.get_by_role("button", name="Descargar planilla (XLSX)")
    sugerido, archivo = descargar(pagina, boton, "ex-s04.xlsx")
    assert sugerido == f"cubicacion-{pid}-ex-s04-casa-sencilla.xlsx", sugerido
    assert partidas(archivo) == en_pantalla == [2, 2, 2, 6]
    captura(pagina, "08_pantalla03_descarga")
    registro["EX-S04 descarga Pantalla 03"] = {"archivo": sugerido, "partidas": partidas(archivo)}

    # EX-S05b: la red falla al descargar → error visible; reintentar funciona y nada cambió.
    version = pagina.request.get(ruta + "/results").json()["version"]
    pagina.route("**/export", lambda r: r.abort("internetdisconnected"))
    boton.click()
    expect(pagina.get_by_role("alert")).to_contain_text("No se pudo conectar con el servidor")
    captura(pagina, "09_descarga_sin_conexion")
    pagina.unroute("**/export")
    _, reintento = descargar(pagina, boton, "ex-s05-reintento.xlsx")
    assert partidas(reintento) == [2, 2, 2, 6]
    assert pagina.request.get(ruta + "/results").json()["version"] == version
    registro["EX-S05 fallo de red y reintento"] = "OK, versión sin cambios"
    sin_desborde(pagina, registro, "Pantalla 03")
    pagina.close()
    return pid


def ex_s06(navegador, api, registro, errores, pid):
    pagina = navegador.new_page(accept_downloads=True)
    preparar(pagina, errores)
    pagina.goto(WEB + "/cargar")
    pagina.get_by_role("link", name="Historial").click()
    expect(pagina.get_by_role("heading", name="Historial de cubicaciones")).to_be_visible()
    primera = pagina.locator("tbody tr").first
    expect(primera).to_have_attribute("data-proyecto", str(pid))
    celdas = [t.strip() for t in primera.locator("td").all_text_contents()]
    assert celdas[1:5] == ["2", "2", "2", "6"], celdas
    captura(pagina, "10_historial")

    # Filtro: sin distinguir mayúsculas, sin resultados y volver a ver todas.
    buscador = pagina.get_by_label("Buscar por nombre del proyecto")
    buscador.fill("ex-s04 casa")
    pagina.get_by_role("button", name="Buscar").click()
    expect(pagina.locator("tbody tr")).to_have_count(1)
    buscador.fill("no existe")
    pagina.get_by_role("button", name="Buscar").click()
    expect(pagina.get_by_text("Sin coincidencias")).to_be_visible()
    pagina.get_by_role("button", name="Ver todas").click()
    expect(pagina.locator("tbody tr").first).to_be_visible()

    # Reexportar desde el historial (sin plano ni modelo).
    sugerido, archivo = descargar(pagina, pagina.get_by_role(
        "button", name="Descargar planilla de EX-S04 Casa sencilla"), "ex-s06-reexportada.xlsx")
    assert partidas(archivo) == [2, 2, 2, 6]
    sin_desborde(pagina, registro, "Pantalla 04")

    # Abrir en solo lectura.
    pagina.get_by_role("link", name="EX-S04 Casa sencilla").click()
    expect(pagina.get_by_text("Cubicación revisada", exact=True)).to_be_visible()
    esperar_conteo(pagina, [2, 2, 2, 6])
    expect(pagina.locator("select")).to_have_count(0)
    expect(pagina.locator(".visor")).to_have_count(0)
    registro["EX-S06 historial"] = {"primera_fila": celdas, "reexportada": sugerido}
    pagina.close()


def ex_s07(navegador, api, registro, errores):
    pagina = navegador.new_page()
    preparar(pagina, errores)
    pagina.goto(WEB + "/catalogo")
    interruptor = pagina.get_by_role("checkbox", name="Interruptor")
    guardar = pagina.get_by_role("button", name="Guardar cambios")
    cancelar = pagina.get_by_role("button", name="Cancelar")
    expect(interruptor).to_be_checked()
    expect(guardar).to_be_disabled()

    # Cancelar vuelve a lo guardado sin enviar nada.
    interruptor.uncheck()
    expect(guardar).to_be_enabled()
    cancelar.click()
    expect(interruptor).to_be_checked()
    assert pagina.request.get(api + "/api/catalog").json()["enabled"] == ["luminaria", "enchufe", "interruptor"]

    # No se puede dejar vacío.
    for nombre in ("Luminaria", "Enchufe", "Interruptor"):
        pagina.get_by_role("checkbox", name=nombre).uncheck()
    expect(pagina.get_by_text("Habilita al menos una categoría")).to_be_visible()
    expect(guardar).to_be_disabled()
    captura(pagina, "11_catalogo_vacio")

    # Guardar sin interruptores y comprobar tras F5.
    pagina.get_by_role("checkbox", name="Luminaria").check()
    pagina.get_by_role("checkbox", name="Enchufe").check()
    with pagina.expect_response(lambda r: r.request.method == "PUT"):
        guardar.click()
    expect(pagina.get_by_text("Catálogo guardado")).to_be_visible()
    pagina.reload()
    expect(pagina.get_by_role("checkbox", name="Interruptor")).not_to_be_checked()
    captura(pagina, "12_catalogo_sin_interruptores")
    sin_desborde(pagina, registro, "Pantalla 05")

    try:
        # El mismo plano con YOLO real ahora da 2/2/0 y la pantalla avisa por qué.
        pid = nuevo_proyecto(pagina, api, "EX-S07 Sin interruptores", [2, 2, 0, 4])
        expect(pagina.get_by_text("Los análisis no registran interruptor")).to_be_visible()
        captura(pagina, "13_analisis_sin_interruptores")
        registro["EX-S07 catálogo"] = {"proyecto": pid, "conteo": conteo(pagina)}
    finally:
        pagina.request.put(api + "/api/catalog", data={"enabled": ["luminaria", "enchufe", "interruptor"]})
    pagina.close()


def main(api):
    SALIDA.mkdir(parents=True, exist_ok=True)
    entorno = dict(os.environ, VITE_API_URL=api, VITE_USE_MOCK="false")
    vite = subprocess.Popen(["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1",
                             "--port", str(PUERTO_WEB), "--strictPort", "--mode", "test"],
                            cwd=ROOT / "frontend", env=entorno)
    registro, errores = {}, []
    try:
        for _ in range(60):
            if vite.poll() is not None:
                raise RuntimeError("Vite no inició")
            try:
                with urlopen(WEB, timeout=1):
                    break
            except OSError:
                time.sleep(.25)
        else:
            raise RuntimeError("Vite no respondió")
        with sync_playwright() as pw:
            navegador = pw.chromium.launch(executable_path=os.getenv("LAB6_CHROME") or None)
            pid = ex_s04_s05(navegador, api, registro, errores)
            ex_s06(navegador, api, registro, errores, pid)
            ex_s07(navegador, api, registro, errores)
            registro["navegador"] = navegador.version
            navegador.close()
        assert not errores, errores
        registro["errores_js"] = errores
        (SALIDA / "navegador.json").write_text(json.dumps(registro, indent=2, ensure_ascii=False), encoding="utf8")
    finally:
        vite.terminate()
        vite.wait(timeout=10)


if __name__ == "__main__":
    main(sys.argv[1])

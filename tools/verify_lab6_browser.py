"""T02/T04. Se invoca desde test_sistema_ml con la API de lab6_pytest."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SALIDA = ROOT / ".runtime/visor"
WEB = "http://127.0.0.1:15176"


def comprobar(pagina, api):
    registro = {}
    errores = []
    pagina.on("pageerror", lambda error: errores.append(str(error)))
    pagina.set_default_timeout(12000)
    img = pagina.locator(".visor__plano img")
    area = pagina.locator(".visor__area")
    marcas = pagina.locator("svg g[data-id]")
    tabla = pagina.locator(".tabla-resultados")

    def captura(nombre):
        pagina.screenshot(path=SALIDA / (nombre + ".png"), full_page=True, animations="disabled")

    def ancho(pantalla, px):
        pagina.set_viewport_size({"width": px, "height": 900})
        pagina.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        real = pagina.evaluate("document.documentElement.scrollWidth")
        assert real == px, (pantalla, px, real)
        registro[f"PF-06 {pantalla} {px}"] = real

    def posiciones(etapa, datos):
        # RF-03/05/07. Comparar píxeles CSS observados con los centros del JSON sin redondear.
        expect(marcas).to_have_count(datos["total"])
        caja = img.bounding_box()
        w, h = img.evaluate("i => [i.naturalWidth, i.naturalHeight]")
        assert abs(caja["height"] - caja["width"] * h / w) < 1
        desviaciones = []
        for s in datos["symbols"]:
            marca = pagina.locator(f'g[data-id="{s["id"]}"] circle').first.bounding_box()
            for eje, largo, original in [("x", "width", w), ("y", "height", h)]:
                esperado = caja[eje] + caja[largo] * s[eje] / original
                desviaciones.append(abs(marca[eje] + marca[largo] / 2 - esperado))
        registro[etapa] = {"imagen": [w, h], "centros": datos["total"],
                           "error_max_px": round(max(desviaciones, default=0), 4)}
        assert max(desviaciones, default=0) < 1, registro[etapa]

    def revisar(conteo):
        expect(tabla).to_be_visible()
        expect(img).to_be_visible()
        assert [int(s) for s in tabla.locator("tbody td").all_text_contents()] == conteo
        expect(tabla.locator("tfoot td")).to_have_text(str(sum(conteo)))
        expect(pagina.locator(".lista-simbolos tbody tr")).to_have_count(sum(conteo))

    for nombre, conteo in [("01_sencillo", [2, 2, 2]), ("04_sin_componentes", [0, 0, 0]),
                           ("02_intermedio", [4, 4, 3]), ("03_muchos_componentes", [10, 8, 6]),
                           ("05_distractores", [2, 2, 2])]:
        pagina.goto(WEB + "/cargar")
        archivo = ROOT / "tests/fixtures/ml" / (nombre + ".png")
        pagina.get_by_label("Nombre del proyecto").fill(nombre)
        pagina.get_by_test_id("selector-archivo").set_input_files(archivo)
        expect(pagina.locator(".carga__previa")).to_be_visible()
        ancho("carga", 375)
        ancho("carga", 1440)
        if nombre == "01_sencillo":
            captura("carga")
        pagina.get_by_role("button", name="Subir plano").click()
        expect(img).to_be_visible()
        expect(marcas).to_have_count(0)
        if nombre == "01_sencillo":
            captura("previa")
            pagina.reload()
            expect(img).to_be_visible()
            expect(pagina.get_by_text("Pendiente de análisis", exact=True)).to_be_visible()
        ruta = api + "/api/projects/" + pagina.url.split("/")[-1]
        assert pagina.request.get(ruta + "/image").body() == archivo.read_bytes()
        with pagina.expect_response(ruta + "/analyze", timeout=120000) as respuesta:
            pagina.get_by_role("button", name="Analizar plano", exact=True).click()
        datos = respuesta.value.json()
        contrato = ROOT / "docs/p3-02/results" / (nombre + ".contract.json")
        referencia = json.loads(contrato.read_text(encoding="utf8"))
        for original, actual in zip(referencia, datos["symbols"], strict=True):
            assert original["type"] == actual["type"]
            assert max(abs(original[k] - actual[k]) for k in ("x", "y")) < .001
        revisar(conteo)
        posiciones(nombre, datos)
        pagina.reload()
        revisar(conteo)
        posiciones(nombre + " F5", datos)
        if nombre == "04_sin_componentes":
            expect(pagina.get_by_text("Sin símbolos", exact=True)).to_be_visible()
            captura("vacio")
            with pagina.expect_response(ruta + "/analyze") as repeticion:
                pagina.get_by_role("button", name="Volver a analizar").click()
            revisar(conteo)
            posiciones("vacío reanálisis", repeticion.value.json())
        if nombre != "01_sencillo":
            continue
        ancho("análisis", 1440)
        captura("detecciones")
        control = pagina.get_by_label("Marcadores", exact=True)
        control.uncheck()
        expect(marcas).to_have_count(0)
        revisar(conteo)
        control.check()
        pagina.get_by_role("button", name="Acercar").click()
        posiciones("2x", datos)
        pagina.get_by_role("button", name="Acercar").click()
        posiciones("4x", datos)
        caja = area.bounding_box()
        x, y = caja["x"] + caja["width"]/2, caja["y"] + caja["height"]/2
        anterior = img.bounding_box()
        pagina.mouse.move(x, y)
        pagina.mouse.down()
        pagina.mouse.move(x + 60, y + 30)
        pagina.mouse.up()
        posiciones("arrastre", datos)
        assert abs(img.bounding_box()["x"] - anterior["x"] - 60) < 1
        pagina.get_by_role("button", name="Alejar").click()
        control.uncheck()
        elegido = datos["symbols"][1]["id"]
        pagina.get_by_role("button", name=f"Localizar símbolo #{elegido}", exact=True).click()
        expect(control).to_be_checked()
        expect(pagina.locator("svg text")).to_have_text(f"#{elegido}")
        marca = pagina.locator(f'g[data-id="{elegido}"] circle').first.bounding_box()
        assert abs(marca["x"] + marca["width"]/2 - x) < 1
        assert abs(marca["y"] + marca["height"]/2 - y) < 1
        posiciones("selección", datos)
        captura("seleccion")
        ancho("análisis", 375)
        posiciones("móvil 2x", datos)
        pagina.get_by_role("button", name="Ajustar").click()
        posiciones("móvil 1x", datos)
        captura("movil")
        ancho("análisis", 1440)
        posiciones("ajustar", datos)
        with pagina.expect_response(ruta + "/analyze") as respuesta:
            pagina.get_by_role("button", name="Volver a analizar").click()
        revisar(conteo)
        posiciones("reanálisis", respuesta.value.json())
        # Solo se interrumpe la imagen. El análisis y los resultados son reales.
        pagina.route(ruta + "/image", lambda route: route.abort())
        pagina.reload()
        expect(pagina.get_by_text("Plano no disponible")).to_be_visible()
        expect(tabla).to_be_visible()
        expect(pagina.get_by_role("button", name="Volver a analizar")).to_be_disabled()
        pagina.unroute(ruta + "/image")
        pagina.get_by_role("button", name="Reintentar").click()
        revisar(conteo)
        registro["recuperación de imagen"] = "OK"
    pagina.goto(WEB + "/proyectos/999999")
    expect(pagina.get_by_text("El proyecto no existe.")).to_be_visible()
    expect(img).to_have_count(0)
    registro["proyecto inexistente"] = "OK"
    assert not errores, errores
    registro["errores_js"] = errores
    return registro


def main(api):
    SALIDA.mkdir(parents=True, exist_ok=True)
    entorno = dict(os.environ, VITE_API_URL=api, VITE_USE_MOCK="false")
    vite = subprocess.Popen(["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1",
                             "--port", "15176", "--strictPort", "--mode", "test"], cwd=ROOT / "frontend", env=entorno)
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
            navegador = pw.chromium.launch()
            registro = comprobar(navegador.new_page(), api)
            registro["chromium"] = navegador.version
            navegador.close()
        (SALIDA / "navegador.json").write_text(json.dumps(registro, indent=2, ensure_ascii=False), encoding="utf8")
    finally:
        vite.terminate()
        vite.wait(timeout=10)


if __name__ == "__main__":
    main(sys.argv[1])

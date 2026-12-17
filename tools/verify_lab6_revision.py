"""LAB6 · Revisión (Jon) · Pruebas del SISTEMA en el navegador (caja negra).

Se invoca desde backend/tests/test_sistema_revision.py con la API real (PostgreSQL lab6_pytest
y YOLO en CPU). Recorre la interfaz como lo haría el proyectista, sin mirar el código:

- RV-S01 escenario de validación (S03 del plan): sobre 2/2/2 cambiar una luminaria a enchufe,
  excluir un enchufe, agregar un interruptor en el plano y confirmar → 1/2/3, también tras F5.
- RV-S02 a RV-S06 casos de defectos (guías de Whittaker, semana 14): descartar correcciones al
  reanalizar, dos pestañas con versiones distintas, doble clic al agregar, cancelar el diálogo,
  cancelar la cubicación y ancho de 375 px.

Guarda capturas y un registro en .runtime/revision/.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SALIDA = ROOT / ".runtime/revision"
PUERTO_WEB = int(os.getenv("LAB6_REVISION_WEB_PORT", "15177"))
WEB = f"http://127.0.0.1:{PUERTO_WEB}"
PLANO = ROOT / "tests/fixtures/ml/01_sencillo.png"


def preparar(pagina, registro, errores):
    pagina.on("pageerror", lambda error: errores.append(str(error)))
    pagina.set_default_timeout(15000)
    pagina.set_viewport_size({"width": 1440, "height": 950})


def captura(pagina, nombre):
    pagina.screenshot(path=SALIDA / f"{nombre}.png", full_page=True, animations="disabled")


def conteo(pagina):
    tabla = pagina.locator(".tabla-resultados").first
    expect(tabla).to_be_visible()
    return [int(t) for t in tabla.locator("tbody td").all_text_contents()]


def esperar_conteo(pagina, esperado):
    expect(pagina.locator(".tabla-resultados").first.locator("tfoot td")).to_have_text(str(sum(esperado)))
    for _ in range(50):
        if conteo(pagina) == esperado:
            return
        time.sleep(.1)
    assert conteo(pagina) == esperado, (conteo(pagina), esperado)


def nuevo_proyecto(pagina, api, nombre):
    pagina.goto(WEB + "/cargar")
    pagina.get_by_label("Nombre del proyecto").fill(nombre)
    pagina.get_by_test_id("selector-archivo").set_input_files(PLANO)
    pagina.get_by_role("button", name="Subir plano").click()
    expect(pagina.locator(".visor__plano img")).to_be_visible()
    pid = pagina.url.rstrip("/").split("/")[-1]
    with pagina.expect_response(f"{api}/api/projects/{pid}/analyze", timeout=120000) as respuesta:
        pagina.get_by_role("button", name="Analizar plano", exact=True).click()
    assert respuesta.value.ok
    esperar_conteo(pagina, [2, 2, 2])
    return pid, respuesta.value.json()


def clic_en_plano(pagina, x, y, doble=False):
    """Clic en el punto (x, y) en píxeles del PNG original, usando el tamaño mostrado de la imagen."""
    img = pagina.locator(".visor__plano img")
    caja = img.bounding_box()
    ancho, alto = img.evaluate("i => [i.naturalWidth, i.naturalHeight]")
    px, py = caja["x"] + caja["width"] * x / ancho, caja["y"] + caja["height"] * y / alto
    if doble:
        pagina.mouse.dblclick(px, py)
    else:
        pagina.mouse.click(px, py)


def sin_desborde(pagina, registro, etapa):
    pagina.set_viewport_size({"width": 375, "height": 900})
    pagina.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    real = pagina.evaluate("document.documentElement.scrollWidth")
    registro[f"RV-S06 {etapa} 375 px"] = real
    assert real == 375, (etapa, real)
    pagina.set_viewport_size({"width": 1440, "height": 950})


def rv_s01(navegador, api, registro, errores):
    """Escenario: el proyectista corrige lo que el modelo confundió u omitió y confirma."""
    pagina = navegador.new_page()
    preparar(pagina, registro, errores)
    pid, datos = nuevo_proyecto(pagina, api, "RV-S01 Casa sencilla")
    ruta = f"{api}/api/projects/{pid}"
    luminaria = next(s for s in datos["symbols"] if s["type"] == "luminaria")
    enchufe = next(s for s in datos["symbols"] if s["type"] == "enchufe")
    captura(pagina, "01_analizado")

    # RF-08: reclasificar con el selector de la fila.
    with pagina.expect_response(lambda r: r.request.method == "PATCH"):
        pagina.get_by_label(f"Tipo del símbolo #{luminaria['id']}").select_option("enchufe")
    esperar_conteo(pagina, [1, 3, 2])
    expect(pagina.get_by_text("antes: Luminaria")).to_be_visible()

    # RF-09: excluir un enchufe que el modelo sí detectó.
    with pagina.expect_response(lambda r: r.request.method == "PATCH"):
        pagina.get_by_role("button", name=f"Excluir símbolo #{enchufe['id']}").click()
    esperar_conteo(pagina, [1, 2, 2])
    expect(pagina.locator("tr.fila-excluida")).to_have_count(1)

    # RF-10: agregar un interruptor haciendo clic sobre el plano.
    pagina.get_by_role("button", name="Agregar interruptor").click()
    expect(pagina.locator('.visor__area[data-agregando="true"]')).to_have_count(1)
    with pagina.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/symbols")) as alta:
        clic_en_plano(pagina, 320, 420)
    creado = alta.value.json()
    nuevo = next(s for s in creado["symbols"] if s["id"] == creado["created_id"])
    registro["RV-S01 punto agregado (px)"] = [round(nuevo["x"], 2), round(nuevo["y"], 2)]
    assert abs(nuevo["x"] - 320) < 3 and abs(nuevo["y"] - 420) < 3, nuevo
    esperar_conteo(pagina, [1, 2, 3])
    expect(pagina.locator('svg g[data-origen="manual"]')).to_have_count(1)
    expect(pagina.locator("svg g[data-id]")).to_have_count(7)
    pagina.get_by_role("button", name="Terminar de agregar").click()
    captura(pagina, "02_corregido")

    # Persisten tras F5 (RF-07) y la pantalla avisa cuántas correcciones hay.
    pagina.reload()
    esperar_conteo(pagina, [1, 2, 3])
    expect(pagina.get_by_text("3 correcciones.")).to_be_visible()
    expect(pagina.locator(".marca--manual")).to_have_count(1)
    expect(pagina.locator(".marca--excluida")).to_have_count(1)

    # RV-S04: abrir el diálogo y volver atrás no cambia nada.
    pagina.get_by_role("button", name="Confirmar revisión").click()
    dialogo = pagina.get_by_role("dialog")
    expect(dialogo).to_be_visible()
    assert [int(t) for t in dialogo.locator("tbody td").all_text_contents()] == [1, 2, 3]
    captura(pagina, "03_dialogo_confirmar")
    dialogo.get_by_role("button", name="Volver a revisar").click()
    expect(dialogo).to_have_count(0)
    expect(pagina.get_by_text("Pendiente de revisión", exact=True)).to_be_visible()
    pagina.get_by_role("button", name="Confirmar revisión").click()
    pagina.keyboard.press("Escape")
    expect(pagina.get_by_role("dialog")).to_have_count(0)
    assert pagina.request.get(ruta + "/results").json()["status"] == "analyzed"
    registro["RV-S04 cerrar diálogo sin cambios"] = "OK"

    # RF-11: confirmar.
    pagina.get_by_role("button", name="Confirmar revisión").click()
    with pagina.expect_response(ruta + "/confirm"):
        pagina.get_by_role("dialog").get_by_role("button", name="Confirmar", exact=True).click()
    expect(pagina.get_by_text("Revisada", exact=True)).to_be_visible()
    esperar_conteo(pagina, [1, 2, 3])
    expect(pagina.locator("select")).to_have_count(0)
    expect(pagina.get_by_role("button", name="Volver a analizar")).to_have_count(0)
    expect(pagina.locator(".visor")).to_have_count(0)
    captura(pagina, "04_revisada")
    sin_desborde(pagina, registro, "revisada")

    pagina.reload()
    expect(pagina.get_by_text("Cubicación revisada", exact=True)).to_be_visible()
    esperar_conteo(pagina, [1, 2, 3])
    final = pagina.request.get(ruta + "/results").json()
    assert final["status"] == "reviewed" and final["counts"] == {"luminaria": 1, "enchufe": 2, "interruptor": 3}
    assert pagina.request.get(ruta + "/image").status == 404  # T11: copia retirada
    registro["RV-S01 escenario S03"] = {"conteo": [1, 2, 3], "simbolos": len(final["symbols"]),
                                        "correcciones": final["corrections"], "reviewed_at": final["reviewed_at"]}
    pagina.close()


def rv_s02_s03_s05(navegador, api, registro, errores):
    pagina = navegador.new_page()
    preparar(pagina, registro, errores)
    pid, datos = nuevo_proyecto(pagina, api, "RV-S02 Casa sencilla")
    ruta = f"{api}/api/projects/{pid}"
    primera = next(s for s in datos["symbols"] if s["type"] == "luminaria")

    # RV-S02: reanalizar con correcciones pide confirmación y «Mantener» no pierde nada.
    with pagina.expect_response(lambda r: r.request.method == "PATCH"):
        pagina.get_by_role("button", name=f"Excluir símbolo #{primera['id']}").click()
    esperar_conteo(pagina, [1, 2, 2])
    pagina.get_by_role("button", name="Volver a analizar").click()
    dialogo = pagina.get_by_role("dialog")
    expect(dialogo).to_contain_text("Tienes 1 corrección")
    captura(pagina, "05_dialogo_reanalizar")
    dialogo.get_by_role("button", name="Mantener correcciones").click()
    esperar_conteo(pagina, [1, 2, 2])
    pagina.get_by_role("button", name="Volver a analizar").click()
    with pagina.expect_response(lambda r: "/analyze" in r.url, timeout=120000):
        pagina.get_by_role("dialog").get_by_role("button", name="Descartar y analizar").click()
    esperar_conteo(pagina, [2, 2, 2])
    expect(pagina.get_by_text("Sin correcciones todavía.")).to_be_visible()
    registro["RV-S02 reanálisis con confirmación"] = "OK"

    # RV-S03: dos pestañas. La segunda edita sobre una versión vieja y recibe la vigente.
    otra = navegador.new_page()
    preparar(otra, registro, errores)
    otra.goto(f"{WEB}/proyectos/{pid}")
    esperar_conteo(otra, [2, 2, 2])
    datos = pagina.request.get(ruta + "/results").json()
    enchufe = next(s for s in datos["symbols"] if s["type"] == "enchufe")
    with pagina.expect_response(lambda r: r.request.method == "PATCH"):
        pagina.get_by_role("button", name=f"Excluir símbolo #{enchufe['id']}").click()
    esperar_conteo(pagina, [2, 1, 2])
    interruptor = next(s for s in datos["symbols"] if s["type"] == "interruptor")
    with otra.expect_response(lambda r: r.request.method == "PATCH") as vieja:
        otra.get_by_label(f"Tipo del símbolo #{interruptor['id']}").select_option("luminaria")
    assert vieja.value.status == 409
    expect(otra.get_by_text("La cubicación cambió")).to_be_visible()
    esperar_conteo(otra, [2, 1, 2])  # la pestaña se puso al día, sin pisar la exclusión
    captura(otra, "06_conflicto_dos_pestanas")
    registro["RV-S03 versión desactualizada"] = {"status": vieja.value.status, "conteo_final": conteo(otra)}
    otra.close()

    # RV-S05a: doble clic en modo agregar crea un solo símbolo.
    pagina.get_by_role("button", name="Agregar luminaria").click()
    clic_en_plano(pagina, 100, 420, doble=True)
    esperar_conteo(pagina, [3, 1, 2])
    pagina.wait_for_timeout(800)
    manuales = [s for s in pagina.request.get(ruta + "/results").json()["symbols"] if s["origin"] == "manual"]
    assert len(manuales) == 1, manuales
    registro["RV-S05 doble clic al agregar"] = {"manuales": len(manuales)}
    pagina.get_by_role("button", name="Terminar de agregar").click()

    # RV-S05b: clic fuera de la imagen no agrega nada.
    pagina.get_by_role("button", name="Agregar enchufe").click()
    area = pagina.locator(".visor__area").bounding_box()
    img = pagina.locator(".visor__plano img").bounding_box()
    antes = pagina.request.get(ruta + "/results").json()["version"]
    if img["x"] - area["x"] > 6:
        pagina.mouse.click(area["x"] + 3, area["y"] + area["height"] / 2)
        pagina.wait_for_timeout(500)
        assert pagina.request.get(ruta + "/results").json()["version"] == antes
        registro["RV-S05 clic fuera del plano"] = "sin cambios"
    pagina.get_by_role("button", name="Terminar de agregar").click()
    sin_desborde(pagina, registro, "revisión")

    # RV-S05c: cancelar la cubicación deja todo de solo lectura.
    pagina.get_by_role("button", name="Cancelar cubicación").click()
    with pagina.expect_response(ruta + "/cancel"):
        pagina.get_by_role("dialog").get_by_role("button", name="Sí, cancelar").click()
    expect(pagina.get_by_text("Cubicación cancelada", exact=True)).to_be_visible()
    expect(pagina.locator("select")).to_have_count(0)
    assert pagina.request.post(ruta + "/analyze").status == 409
    captura(pagina, "07_cancelada")
    registro["RV-S05 cancelar cubicación"] = "OK"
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
            rv_s01(navegador, api, registro, errores)
            rv_s02_s03_s05(navegador, api, registro, errores)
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

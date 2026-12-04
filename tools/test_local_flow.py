"""Prueba de navegador contra servidores locales REALES (requiere playwright)."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


def run(frontend_url, api_url, output):
    output.mkdir(parents=True, exist_ok=True)
    records = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 950})
        page_errors = []
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        analyze_requests = []
        page.on("request", lambda request: analyze_requests.append(request.url)
                if request.method == "POST" and request.url.endswith("/analyze") else None)
        for case, expected_total in [("01_sencillo", 6), ("04_sin_componentes", 0)]:
            page.goto(frontend_url + "/cargar")
            expect(page.get_by_text("Modo simulado", exact=False)).to_have_count(0)
            page.get_by_label("Nombre del proyecto").fill("Prueba real " + case)
            page.get_by_test_id("selector-archivo").set_input_files(str(ROOT / f"tests/fixtures/ml/{case}.png"))
            with page.expect_response(lambda r: r.url == api_url + "/api/projects" and r.request.method == "POST") as created:
                page.get_by_role("button", name="Subir plano").click()
            assert created.value.status == 201
            project_id = created.value.json()["project_id"]
            expect(page.get_by_role("heading", name=f"Proyecto #{project_id}", exact=True)).to_be_visible()
            button = page.get_by_role("button", name="Analizar plano", exact=True)
            expect(button).to_be_enabled()
            before = len(analyze_requests)
            with page.expect_response(lambda r: r.url.endswith(f"/{project_id}/analyze"), timeout=120000) as analyzed:
                button.click()
            result = analyzed.value.json()
            assert analyzed.value.status == 200
            assert result["total"] == expected_total == len(result["symbols"])
            assert len(analyze_requests) == before + 1
            expect(page.get_by_text("Análisis completado", exact=True)).to_be_visible()
            if expected_total:
                expect(page.get_by_text("Total detectado: 6", exact=True)).to_be_visible()
                assert result["counts"] == {"luminaria": 2, "enchufe": 2, "interruptor": 2}
                page.get_by_text("Ver componentes detectados (6)", exact=True).click()
            else:
                expect(page.get_by_text("No se detectaron componentes eléctricos.", exact=True)).to_be_visible()
                assert all(count == 0 for count in result["counts"].values())
            page.screenshot(path=str(output / f"{case}-navegador.png"), full_page=True)
            page.reload()
            expect(page.get_by_text("Análisis completado", exact=True)).to_be_visible()
            with page.expect_response(lambda r: r.url.endswith(f"/{project_id}/analyze"), timeout=120000) as repeated:
                page.get_by_role("button", name="Volver a analizar").click()
            assert repeated.value.json()["total"] == expected_total
            records.append({"case": case, "create_status": 201, "analyze_status": 200,
                            "response": result, "reload_preserves_result": True,
                            "reanalysis_does_not_duplicate": True})
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(frontend_url + "/cargar")
        mobile_overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        page.screenshot(path=str(output / "carga-movil.png"), full_page=True)
        page.get_by_label("Nombre del proyecto").fill("Archivo corrupto")
        page.get_by_test_id("selector-archivo").set_input_files({
            "name": "corrupto.png", "mimeType": "image/png", "buffer": b"not an image"
        })
        with page.expect_response(lambda r: r.url == api_url + "/api/projects" and r.request.method == "POST") as invalid:
            page.get_by_role("button", name="Subir plano").click()
        assert invalid.value.status == 422
        expect(page.get_by_role("alert")).to_be_visible()
        page.goto(frontend_url + "/proyectos/999999")
        expect(page.get_by_role("alert")).to_contain_text("El proyecto no existe.")
        expect(page.get_by_role("button", name="Analizar plano")).to_be_disabled()
        assert not page_errors, page_errors
        browser.close()
    report = {"real_backend": api_url, "mock": False, "cases": records,
              "invalid_png_http": 422, "missing_project_http": 404,
              "mobile_horizontal_overflow": mobile_overflow, "page_errors": page_errors}
    (output / "navegador.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--frontend-url", default="http://127.0.0.1:5173")
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--output", type=Path, default=ROOT / ".runtime/browser-check")
    args = parser.parse_args()
    run(args.frontend_url, args.api_url, args.output)

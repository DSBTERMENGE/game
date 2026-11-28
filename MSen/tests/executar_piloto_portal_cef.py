import json
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from msen.services.playwright_portal_cef import (
    observar_area_assistida,
    testar_combinacao_piloto,
)


EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
PORTAL = "https://www.loteriasonline.caixa.gov.br/"
COMBINACAO_PILOTO = (1, 10, 20, 30, 40, 60)


def main() -> None:
    if not EDGE.exists():
        raise SystemExit("Microsoft Edge instalado não foi localizado.")
    with tempfile.TemporaryDirectory(prefix="msen-cef-piloto-") as perfil:
        with sync_playwright() as playwright:
            contexto = playwright.chromium.launch_persistent_context(
                perfil,
                executable_path=str(EDGE),
                headless=False,
                no_viewport=True,
            )
            try:
                pagina = contexto.pages[0]
                pagina.goto(PORTAL, wait_until="domcontentloaded", timeout=30_000)
                limite = time.monotonic() + 600
                volante_estavel = 0
                while time.monotonic() < limite:
                    if pagina.is_closed():
                        return
                    try:
                        estrutura = observar_area_assistida(pagina)
                    except Exception:
                        time.sleep(1)
                        continue
                    pronto = estrutura["url_final"].endswith("#/mega-sena") and (
                        estrutura["elementos_numericos"] >= 60
                    )
                    volante_estavel = volante_estavel + 1 if pronto else 0
                    if volante_estavel >= 3:
                        resultado = testar_combinacao_piloto(
                            pagina, COMBINACAO_PILOTO
                        )
                        print(
                            json.dumps(resultado, ensure_ascii=False, sort_keys=True),
                            flush=True,
                        )
                        time.sleep(5)
                        return
                    time.sleep(1)
            finally:
                contexto.close()


if __name__ == "__main__":
    main()

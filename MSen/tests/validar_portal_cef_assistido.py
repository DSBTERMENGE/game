import json
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from msen.services.playwright_portal_cef import observar_area_assistida


NAVEGADOR = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
PORTAL = "https://www.loteriasonline.caixa.gov.br/"
LIMITE_SEGUNDOS = 600


def main() -> None:
    if not NAVEGADOR.exists():
        raise SystemExit("Microsoft Edge instalado não foi localizado.")

    with tempfile.TemporaryDirectory(prefix="msen-cef-assistido-") as perfil:
        with sync_playwright() as playwright:
            contexto = playwright.chromium.launch_persistent_context(
                perfil,
                executable_path=str(NAVEGADOR),
                headless=False,
                no_viewport=True,
            )
            try:
                pagina = contexto.pages[0]
                pagina.goto(PORTAL, wait_until="domcontentloaded", timeout=30_000)
                ultimo = None
                inicio = time.monotonic()
                while time.monotonic() - inicio < LIMITE_SEGUNDOS:
                    if pagina.is_closed():
                        break
                    try:
                        atual = observar_area_assistida(pagina)
                    except Exception:
                        time.sleep(1)
                        continue
                    if atual != ultimo:
                        print(json.dumps(atual, ensure_ascii=False, sort_keys=True), flush=True)
                        ultimo = atual
                    if atual["referencias_mega_sena"] and (
                        atual["botoes_numericos"] >= 60
                        or atual["atributos_dezena"] >= 60
                        or atual["elementos_numericos"] >= 60
                    ):
                        print("ESTRUTURA_DE_VOLANTE_LOCALIZADA", flush=True)
                        time.sleep(5)
                        break
                    time.sleep(1)
            finally:
                contexto.close()


if __name__ == "__main__":
    main()

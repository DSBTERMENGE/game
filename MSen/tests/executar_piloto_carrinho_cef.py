import json
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from msen.services.playwright_portal_cef import (
    SeletoresPortalCefValidados,
    inspecionar_controles_remocao,
    observar_area_assistida,
    selecionar_combinacao_para_carrinho,
)


EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
PORTAL = "https://www.loteriasonline.caixa.gov.br/"
COMBINACAO = (1, 10, 20, 30, 40, 60)


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="msen-cef-carrinho-") as perfil:
        with sync_playwright() as playwright:
            contexto = playwright.chromium.launch_persistent_context(
                perfil, executable_path=str(EDGE), headless=False, no_viewport=True
            )
            try:
                pagina = contexto.pages[0]
                pagina.goto(PORTAL, wait_until="domcontentloaded", timeout=30_000)
                estavel = 0
                limite = time.monotonic() + 600
                while time.monotonic() < limite:
                    estrutura = observar_area_assistida(pagina)
                    pronto = estrutura["url_final"].endswith("#/mega-sena") and (
                        estrutura["elementos_numericos"] >= 60
                    )
                    estavel = estavel + 1 if pronto else 0
                    if estavel >= 3:
                        break
                    time.sleep(1)
                if estavel < 3:
                    raise RuntimeError("VOLANTE_NAO_ESTABILIZADO")
                if inspecionar_controles_remocao(pagina):
                    raise RuntimeError("CARRINHO_TEMPORARIO_NAO_ESTA_VAZIO")
                selecionar_combinacao_para_carrinho(pagina, COMBINACAO)
                pagina.wait_for_timeout(700)
                pagina.locator(
                    SeletoresPortalCefValidados().colocar_no_carrinho
                ).click()
                pagina.wait_for_timeout(1_500)
                candidatos = inspecionar_controles_remocao(pagina)
                print(
                    "CANDIDATOS_REMOCAO="
                    + json.dumps(candidatos, ensure_ascii=False, sort_keys=True),
                    flush=True,
                )
                comando = input().strip()
                if comando != "REMOVER" or len(candidatos) != 1:
                    print("REMOCAO_NAO_EXECUTADA", flush=True)
                    return
                pagina.locator('[data-msen-remover-piloto="0"]').click()
                pagina.wait_for_timeout(1_500)
                restantes = inspecionar_controles_remocao(pagina)
                print(
                    "CONTROLES_RESTANTES="
                    + json.dumps(restantes, ensure_ascii=False, sort_keys=True),
                    flush=True,
                )
                pagina.wait_for_timeout(3_000)
            finally:
                contexto.close()


if __name__ == "__main__":
    main()

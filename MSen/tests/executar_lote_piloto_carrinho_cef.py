import json
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from msen.services.playwright_portal_cef import (
    SeletoresPortalCefValidados,
    inspecionar_controles_remocao,
    inspecionar_resumo_carrinho,
    observar_area_assistida,
    selecionar_combinacao_para_carrinho,
)


EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
PORTAL = "https://www.loteriasonline.caixa.gov.br/"
COMBINACOES = (
    (1, 10, 20, 30, 40, 60),
    (2, 11, 21, 31, 41, 59),
    (3, 12, 22, 32, 42, 58),
)


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="msen-cef-lote-") as perfil:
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

                for indice, combinacao in enumerate(COMBINACOES, start=1):
                    selecionar_combinacao_para_carrinho(pagina, combinacao)
                    pagina.wait_for_timeout(700)
                    pagina.locator(
                        SeletoresPortalCefValidados().colocar_no_carrinho
                    ).click()
                    pagina.wait_for_timeout(1_200)
                    quantidade = len(inspecionar_controles_remocao(pagina))
                    if quantidade != indice:
                        raise RuntimeError(
                            f"QUANTIDADE_INESPERADA:{quantidade};esperada:{indice}"
                        )

                resumo = inspecionar_resumo_carrinho(pagina)
                if resumo["valor_total"] != "R$ 18,00":
                    raise RuntimeError(
                        f"VALOR_TOTAL_INESPERADO:{resumo['valor_total']}"
                    )
                candidatos = inspecionar_controles_remocao(pagina)
                print(
                    "LOTE_CARRINHO="
                    + json.dumps(
                        {"resumo": resumo, "controles": candidatos},
                        ensure_ascii=False,
                        sort_keys=True,
                    ),
                    flush=True,
                )
                comando = input().strip()
                if comando != "REMOVER_TODOS" or len(candidatos) != 3:
                    print("REMOCAO_NAO_EXECUTADA", flush=True)
                    return
                for _ in range(3):
                    atuais = inspecionar_controles_remocao(pagina)
                    if not atuais:
                        break
                    pagina.locator('[data-msen-remover-piloto="0"]').click()
                    pagina.wait_for_timeout(1_000)
                restantes = inspecionar_controles_remocao(pagina)
                print(f"ITENS_RESTANTES={len(restantes)}", flush=True)
                pagina.wait_for_timeout(3_000)
            finally:
                contexto.close()


if __name__ == "__main__":
    main()

"""Sessão visível e assistida; para antes de salvar o carrinho."""

from pathlib import Path
import tempfile
import time

from .adaptador_playwright_cef import AdaptadorPlaywrightCefAssistido
from .automacao_portal_cef import ErroAutomacaoPortalCef
from .playwright_portal_cef import observar_area_assistida


CAMINHOS_EDGE = (
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
)


def localizar_edge() -> Path:
    for caminho in CAMINHOS_EDGE:
        if caminho.exists():
            return caminho
    raise ErroAutomacaoPortalCef(
        "NAVEGADOR_NAO_ENCONTRADO", "O Microsoft Edge instalado não foi localizado."
    )


def executar_sessao_assistida(carga, parametros, notificar=lambda *_: None):
    """Abre o portal, aguarda o volante e preenche; nunca salva o carrinho."""
    from playwright.sync_api import sync_playwright

    edge = localizar_edge()
    with tempfile.TemporaryDirectory(prefix="msen-cef-real-") as perfil:
        with sync_playwright() as playwright:
            contexto = playwright.chromium.launch_persistent_context(
                perfil, executable_path=str(edge), headless=False, no_viewport=True
            )
            pagina = contexto.pages[0]
            try:
                notificar("ABRINDO_PORTAL", None)
                pagina.goto(parametros.url_portal, wait_until="domcontentloaded", timeout=30_000)
                notificar("AGUARDANDO_VOLANTE_MEGA_SENA", None)
                limite = time.monotonic() + 900
                estavel = 0
                while time.monotonic() < limite:
                    if pagina.is_closed():
                        raise ErroAutomacaoPortalCef(
                            "NAVEGADOR_FECHADO", "O navegador foi fechado antes do preenchimento."
                        )
                    try:
                        estrutura = observar_area_assistida(pagina)
                        pronto = pagina.url.endswith("#/mega-sena") and estrutura["elementos_numericos"] >= 60
                        estavel = estavel + 1 if pronto else 0
                    except Exception:
                        estavel = 0
                    if estavel >= 3:
                        break
                    pagina.wait_for_timeout(1_000)
                if estavel < 3:
                    raise ErroAutomacaoPortalCef(
                        "VOLANTE_NAO_LOCALIZADO", "O volante da Mega-Sena não foi localizado em 15 minutos."
                    )
                notificar("PREENCHENDO_CARRINHO", None)
                resultado = AdaptadorPlaywrightCefAssistido(
                    pagina, parametros, execucao_assistida_autorizada=True
                ).preencher_remessa(carga)
                notificar("PRONTA_PARA_SALVAR_CARRINHO", resultado)
                # Mantém a janela para revisão humana. Fechar a janela encerra a sessão.
                while not pagina.is_closed():
                    pagina.wait_for_timeout(1_000)
                return resultado
            finally:
                contexto.close()

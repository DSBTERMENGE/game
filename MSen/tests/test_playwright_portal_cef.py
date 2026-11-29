from pathlib import Path
from importlib.util import find_spec
import unittest

from msen.services.automacao_portal_cef import ErroAutomacaoPortalCef
from msen.services.playwright_portal_cef import (
    SeletoresPortalCefValidados,
    inspecionar_controles_remocao,
    inspecionar_resumo_carrinho,
    observar_area_assistida,
    preencher_fixture_controlada,
    testar_combinacao_piloto as _testar_combinacao_piloto,
    validar_url_oficial,
)


FIXTURE = Path(__file__).parent / "fixtures/portal_cef_controlado.html"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
PLAYWRIGHT_DISPONIVEL = find_spec("playwright") is not None


class PlaywrightPortalCefTest(unittest.TestCase):
    def test_seletores_reais_documentados_sem_acao(self):
        seletores = SeletoresPortalCefValidados()
        self.assertEqual("a:has(> span > span.ng-binding)", seletores.dezenas)
        self.assertIn("Colocar no Carrinho", seletores.colocar_no_carrinho)

    def test_valida_dominio_exato(self):
        validar_url_oficial("https://loteriasonline.caixa.gov.br/silce-web/")
        validar_url_oficial("https://www.loteriasonline.caixa.gov.br/")
        with self.assertRaises(ErroAutomacaoPortalCef):
            validar_url_oficial("https://loteriasonline.caixa.gov.br.exemplo.com/")

    @unittest.skipUnless(
        CHROME.exists() and PLAYWRIGHT_DISPONIVEL,
        "Chrome local ou Playwright não encontrado",
    )
    def test_preenche_fixture_captura_ids_e_nao_confirma_compra(self):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            navegador = playwright.chromium.launch(
                headless=True, executable_path=str(CHROME)
            )
            pagina = navegador.new_page()
            pagina.goto(FIXTURE.as_uri())
            itens = preencher_fixture_controlada(
                pagina,
                ((2, 11, 25, 36, 49, 53), (1, 10, 20, 30, 40, 60)),
            )
            self.assertEqual(("SIM-1", "SIM-2"), tuple(
                item["identificacao_externa"] for item in itens
            ))
            self.assertEqual(0, pagina.evaluate("window.confirmacoes"))
            pagina.route(
                "https://loteriasonline.caixa.gov.br/**",
                lambda rota: rota.fulfill(
                    status=200,
                    content_type="text/html",
                    body='<button>01</button><button>60</button><span>Mega-Sena</span>',
                ),
            )
            pagina.goto("https://loteriasonline.caixa.gov.br/teste-controlado")
            estrutura = observar_area_assistida(pagina)
            self.assertEqual(2, estrutura["botoes_numericos"])
            self.assertEqual(2, estrutura["elementos_numericos"])
            self.assertEqual(
                [{"seletor": "button", "quantidade": 2}],
                estrutura["assinaturas_numericas"],
            )
            self.assertEqual(1, estrutura["referencias_mega_sena"])
            self.assertEqual(0, estrutura["acoes_finais_visiveis"])
            navegador.close()

    @unittest.skipUnless(
        CHROME.exists() and PLAYWRIGHT_DISPONIVEL,
        "Chrome local ou Playwright não encontrado",
    )
    def test_piloto_seleciona_restaura_e_nao_aciona_carrinho(self):
        from playwright.sync_api import sync_playwright

        dezenas = "".join(
            f'<a onclick="this.classList.toggle(\'selecionada\')"><span><span class="ng-binding">{n:02d}</span></span></a>'
            for n in range(1, 61)
        )
        html = dezenas + '<button onclick="window.carrinho++">Colocar no Carrinho</button>'
        with sync_playwright() as playwright:
            navegador = playwright.chromium.launch(
                headless=True, executable_path=str(CHROME)
            )
            pagina = navegador.new_page()
            pagina.add_init_script("window.carrinho = 0")
            pagina.route(
                "https://loteriasonline.caixa.gov.br/**",
                lambda rota: rota.fulfill(status=200, content_type="text/html", body=html),
            )
            pagina.goto("https://loteriasonline.caixa.gov.br/silce-web/#/mega-sena")
            resultado = _testar_combinacao_piloto(
                pagina, (1, 10, 20, 30, 40, 60)
            )
            self.assertTrue(all(resultado["estado_alterado"]))
            self.assertTrue(all(resultado["estado_restaurado"]))
            self.assertFalse(resultado["carrinho_acionado"])
            pagina.evaluate(
                """() => {
                    const botao = document.createElement('button');
                    botao.title = 'Remover item';
                    botao.className = 'fa-trash';
                    document.body.appendChild(botao);
                }"""
            )
            controles = inspecionar_controles_remocao(pagina)
            self.assertEqual(1, len(controles))
            self.assertEqual("Remover item", controles[0]["titulo"])
            pagina.evaluate(
                """() => {
                    const caixa = document.createElement('div');
                    caixa.className = 'volantes-box';
                    caixa.innerHTML = '<a class="data-remover_aposta_carrinho_resumido"></a>'
                        + '<a class="data-remover_aposta_carrinho_resumido"></a>'
                        + '<span>Unitário R$ 6,00; total R$ 18,00</span>';
                    document.body.appendChild(caixa);
                }"""
            )
            resumo = inspecionar_resumo_carrinho(pagina)
            self.assertEqual(2, resumo["itens"])
            self.assertIn("R$ 18,00", resumo["valores"])
            self.assertEqual("R$ 6,00", resumo["valor_unitario"])
            self.assertEqual("R$ 18,00", resumo["valor_total"])
            navegador.close()


if __name__ == "__main__":
    unittest.main()

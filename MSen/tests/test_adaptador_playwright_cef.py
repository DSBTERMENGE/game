from datetime import datetime, timezone
from decimal import Decimal
import unittest
from unittest.mock import Mock, patch

from msen.database.remessas_integracao_cef_repository import (
    RepositorioRemessasIntegracaoCef,
)
from msen.services.adaptador_playwright_cef import (
    AdaptadorPlaywrightCefAssistido,
    CargaRemessaPortalCef,
    validar_carga_remessa_portal,
)
from msen.services.automacao_portal_cef import ErroAutomacaoPortalCef
from msen.services.integracao_cef import ParametrosIntegracaoCef, PrecoApostaCef


def parametros(**alteracoes):
    dados = {
        "url_portal": "https://loteriasonline.caixa.gov.br/",
        "valor_minimo_compra": Decimal("6.00"),
        "limite_valor_operacao": Decimal("60.00"),
        "limite_valor_diario": Decimal("120.00"),
        "maximo_jogos_remessa": 10,
        "tempo_espera_segundos": 1,
        "maximo_tentativas": 3,
        "fonte": "Conferência assistida",
        "conferida_em": datetime(2026, 11, 25, tzinfo=timezone.utc),
        "modo_real_habilitado": True,
        "precos": (PrecoApostaCef(6, Decimal("6.00")),),
    }
    dados.update(alteracoes)
    return ParametrosIntegracaoCef(**dados)


def carga(**alteracoes):
    dados = {
        "id_remessa": 7,
        "modo": "REAL",
        "estado": "VALIDADA",
        "quantidade_combinacoes": 2,
        "custo_previsto": Decimal("12.00"),
        "combinacoes": ((1, 2, 3, 4, 5, 6), (10, 20, 30, 40, 50, 60)),
    }
    dados.update(alteracoes)
    return CargaRemessaPortalCef(**dados)


class AdaptadorPlaywrightCefTest(unittest.TestCase):
    def test_valida_fotografia_da_remessa_e_custo_atual(self):
        self.assertEqual(Decimal("12.00"), validar_carga_remessa_portal(carga(), parametros()))

    def test_recusa_simulador_custo_divergente_e_limite_excedido(self):
        casos = (
            carga(modo="SIMULADOR"),
            carga(custo_previsto=Decimal("13.00")),
            carga(
                quantidade_combinacoes=2,
                combinacoes=((1, 2, 3, 4, 5, 6), (10, 20, 30, 40, 50, 60)),
            ),
        )
        with self.assertRaises(ErroAutomacaoPortalCef) as erro:
            validar_carga_remessa_portal(casos[0], parametros())
        self.assertEqual("REMESSA_NAO_ELEGIVEL", erro.exception.codigo)
        with self.assertRaises(ErroAutomacaoPortalCef) as erro:
            validar_carga_remessa_portal(casos[1], parametros())
        self.assertEqual("CUSTO_DIVERGENTE", erro.exception.codigo)
        with self.assertRaises(ErroAutomacaoPortalCef) as erro:
            validar_carga_remessa_portal(casos[2], parametros(maximo_jogos_remessa=1))
        self.assertEqual("LIMITE_REMESSA_EXCEDIDO", erro.exception.codigo)

    def test_exige_autorizacao_explicita(self):
        adaptador = AdaptadorPlaywrightCefAssistido(Mock(), parametros())
        with self.assertRaises(ErroAutomacaoPortalCef) as erro:
            adaptador.preencher_remessa(carga())
        self.assertEqual("EXECUCAO_NAO_AUTORIZADA", erro.exception.codigo)

    @patch("msen.services.adaptador_playwright_cef.inspecionar_resumo_carrinho")
    @patch("msen.services.adaptador_playwright_cef.selecionar_combinacao_para_carrinho")
    @patch("msen.services.adaptador_playwright_cef.inspecionar_controles_remocao")
    def test_para_antes_de_salvar_carrinho(self, remover, selecionar, resumo):
        remover.side_effect = ((), ({"item": 1},), ({"item": 1}, {"item": 2}))
        resumo.return_value = {"itens": 2}
        page = Mock()
        botao = Mock()
        page.locator.return_value = botao
        resultado = AdaptadorPlaywrightCefAssistido(
            page, parametros(), execucao_assistida_autorizada=True
        ).preencher_remessa(carga())
        self.assertEqual(2, selecionar.call_count)
        self.assertEqual(2, botao.click.call_count)
        self.assertEqual("PRONTA_PARA_SALVAR_CARRINHO", resultado.estado)
        self.assertFalse(resultado.salvamento_carrinho_acionado)


class CursorFalso:
    def __init__(self):
        self.consultas = []
        self._etapa = 0

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, sql, parametros_sql):
        self.consultas.append((sql, parametros_sql))

    def fetchone(self):
        self._etapa += 1
        return (7, "REAL", "VALIDADA", 2, Decimal("12.00"))

    def fetchall(self):
        return ((1, 2, 3, 4, 5, 6), (10, 20, 30, 40, 50, 60))


class ConexaoFalsa:
    def __init__(self):
        self.cursor_falso = CursorFalso()

    def cursor(self):
        return self.cursor_falso


class RepositorioCargaAdaptadorTest(unittest.TestCase):
    def test_carrega_remessa_e_combinacoes_em_ordem(self):
        conexao = ConexaoFalsa()
        item = RepositorioRemessasIntegracaoCef(conexao).carregar_para_adaptador(7)
        self.assertEqual("REAL", item.modo)
        self.assertEqual(2, len(item.combinacoes))
        self.assertIn("ORDER BY i.ordem_remessa", conexao.cursor_falso.consultas[1][0])


if __name__ == "__main__":
    unittest.main()

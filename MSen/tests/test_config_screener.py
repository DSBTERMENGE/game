import tempfile
from pathlib import Path
import unittest

from msen.screener import ErroConfiguracaoScreener, carregar_configuracao_screener


RAIZ = Path(__file__).resolve().parents[1]
PADRAO = RAIZ / "config" / "screener.toml"


class ConfiguracaoScreenerTestCase(unittest.TestCase):
    def test_carrega_somente_parametros_de_execucao(self):
        configuracao = carregar_configuracao_screener(PADRAO)
        self.assertEqual(1, configuracao.versao)
        self.assertEqual("amostra", configuracao.modo)
        self.assertEqual(5_000, configuracao.limite_combinacoes)
        self.assertEqual(20261027, configuracao.semente)
        self.assertFalse(configuracao.confirmacao_processamento_integral)
        self.assertFalse(hasattr(configuracao, "limite_raridade_percentual"))
        self.assertFalse(hasattr(configuracao, "regras"))

    def test_arquivo_local_substitui_semente(self):
        with tempfile.TemporaryDirectory() as pasta:
            local = Path(pasta) / "local.toml"
            local.write_text("[execucao]\nsemente = 42\n", encoding="utf-8")
            configuracao = carregar_configuracao_screener(PADRAO, local)
        self.assertEqual(42, configuracao.semente)

    def test_local_ausente_nao_impede_carregamento(self):
        configuracao = carregar_configuracao_screener(PADRAO, "inexistente.toml")
        self.assertEqual(5_000, configuracao.limite_combinacoes)

    def test_rejeita_limite_de_teste_diferente_de_5000(self):
        with tempfile.TemporaryDirectory() as pasta:
            local = Path(pasta) / "local.toml"
            local.write_text(
                "[execucao]\nlimite_combinacoes = 4999\n", encoding="utf-8"
            )
            with self.assertRaises(ErroConfiguracaoScreener):
                carregar_configuracao_screener(PADRAO, local)


if __name__ == "__main__":
    unittest.main()

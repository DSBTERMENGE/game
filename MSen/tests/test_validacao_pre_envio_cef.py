from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import unittest

from msen.services.integracao_cef import ParametrosIntegracaoCef, PrecoApostaCef
from msen.services.validacao_envio_cef import validar_pre_envio_cef


def parametros(**alteracoes):
    dados = dict(
        url_portal="https://loteriasonline.caixa.gov.br/",
        valor_minimo_compra=Decimal("30"),
        limite_valor_operacao=Decimal("600"),
        limite_valor_diario=Decimal("1200"),
        maximo_jogos_remessa=50,
        tempo_espera_segundos=30,
        maximo_tentativas=3,
        fonte="Portal oficial",
        conferida_em=datetime.now(timezone.utc),
        modo_real_habilitado=False,
        precos=(PrecoApostaCef(6, Decimal("6")),),
    )
    dados.update(alteracoes)
    return ParametrosIntegracaoCef(**dados)


class ValidacaoPreEnvioCefTest(unittest.TestCase):
    def setUp(self):
        self.lote = {"numero_concurso_alvo": 3070, "quantidade_pendente": 120, "quantidade_enviada": 0}

    def test_conexao_e_ultima_validacao(self):
        chamadas = []
        resultado = validar_pre_envio_cef(
            parametros(fonte=None), self.lote, Path("ignorada"),
            validar_pasta=lambda pasta: chamadas.append("pasta") or (True, None),
            testar_conexao=lambda url: chamadas.append("conexao") or (True, None),
        )
        self.assertFalse(resultado["pronto"])
        self.assertFalse(resultado["conexao_testada"])
        self.assertEqual([], chamadas)

    def test_rejeita_ausencia_de_combinacoes_pendentes(self):
        resultado = validar_pre_envio_cef(
            parametros(), {**self.lote, "quantidade_pendente": 0, "quantidade_enviada": 120}, Path("ignorada"),
            validar_pasta=lambda pasta: (True, None), testar_conexao=lambda url: (True, None),
        )
        self.assertEqual("SEM_COMBINACOES_PENDENTES", resultado["erros"][0]["codigo"])

    def test_valida_pasta_antes_de_testar_conexao(self):
        chamadas = []
        resultado = validar_pre_envio_cef(
            parametros(), self.lote, Path("ignorada"),
            validar_pasta=lambda pasta: chamadas.append("pasta") or (True, None),
            testar_conexao=lambda url: chamadas.append("conexao") or (True, None),
        )
        self.assertTrue(resultado["pronto"])
        self.assertEqual(["pasta", "conexao"], chamadas)

    def test_limite_diario_gera_aviso_sem_impedir_retomada_outro_dia(self):
        resultado = validar_pre_envio_cef(
            parametros(limite_valor_diario=Decimal("300")), self.lote, Path("ignorada"),
            validar_pasta=lambda pasta: (True, None), testar_conexao=lambda url: (True, None),
        )
        self.assertTrue(resultado["pronto"])
        self.assertEqual("ENVIO_EM_MAIS_DE_UM_DIA", resultado["avisos"][0]["codigo"])

    def test_falha_de_conexao_retorna_erro_estruturado(self):
        resultado = validar_pre_envio_cef(
            parametros(), self.lote, Path("ignorada"),
            validar_pasta=lambda pasta: (True, None),
            testar_conexao=lambda url: (False, "Portal indisponível."),
        )
        self.assertFalse(resultado["pronto"])
        self.assertEqual("CONEXAO_CEF_INDISPONIVEL", resultado["erros"][0]["codigo"])


if __name__ == "__main__":
    unittest.main()

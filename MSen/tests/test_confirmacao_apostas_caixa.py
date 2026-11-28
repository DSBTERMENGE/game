from datetime import datetime, timezone
import unittest

from msen.services.remessas_integracao_cef import (
    ErroRemessaIntegracaoCef,
    validar_confirmacoes_apostas_caixa,
)


class ConfirmacaoApostasCaixaTest(unittest.TestCase):
    def test_normaliza_confirmacao_com_identificacao_data_e_operacao(self):
        instante = datetime(2026, 11, 27, 10, 30, tzinfo=timezone.utc)
        codigo, data, itens = validar_confirmacoes_apostas_caixa(
            [{"ordem_jogo": 7, "id_aposta_caixa": "38491028471-01", "indice_aposta_caixa": "01"}],
            "38491028471", instante,
        )
        self.assertEqual("38491028471", codigo)
        self.assertEqual(instante, data)
        self.assertEqual("38491028471-01", itens[0].id_aposta_caixa)

    def test_rejeita_confirmacao_sem_data_com_fuso(self):
        with self.assertRaises(ErroRemessaIntegracaoCef) as contexto:
            validar_confirmacoes_apostas_caixa(
                [{"ordem_jogo": 1, "id_aposta_caixa": "OP-01", "indice_aposta_caixa": "01"}],
                "OP", datetime(2026, 11, 27, 10, 30),
            )
        self.assertEqual("DATA_ENVIO_INVALIDA", contexto.exception.codigo)

    def test_rejeita_identificacao_duplicada(self):
        with self.assertRaises(ErroRemessaIntegracaoCef) as contexto:
            validar_confirmacoes_apostas_caixa(
                [
                    {"ordem_jogo": 1, "id_aposta_caixa": "OP-01", "indice_aposta_caixa": "01"},
                    {"ordem_jogo": 2, "id_aposta_caixa": "OP-01", "indice_aposta_caixa": "02"},
                ],
                "OP", datetime.now(timezone.utc),
            )
        self.assertEqual("CONFIRMACAO_APOSTA_DUPLICADA", contexto.exception.codigo)

    def test_rejeita_confirmacao_vazia(self):
        with self.assertRaises(ErroRemessaIntegracaoCef) as contexto:
            validar_confirmacoes_apostas_caixa([], "OP", datetime.now(timezone.utc))
        self.assertEqual("CONFIRMACAO_VAZIA", contexto.exception.codigo)


if __name__ == "__main__":
    unittest.main()

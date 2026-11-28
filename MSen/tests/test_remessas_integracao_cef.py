from datetime import datetime, timezone
from decimal import Decimal
import unittest

from msen.api import criar_app
from msen.services.remessas_integracao_cef import (
    ErroRemessaIntegracaoCef,
    chave_fotografia_real,
    planejar_remessas_simuladas,
    proximo_estado_simulador,
    validar_origem_fotografia_real,
)


def remessa(estado="RASCUNHO"):
    agora = datetime(2026, 11, 25, 12, tzinfo=timezone.utc)
    return {
        "id_remessa": 1, "id_lote_jogos": 8, "numero_remessa": 1,
        "modo": "SIMULADOR", "estado": estado, "quantidade_combinacoes": 50,
        "custo_previsto": Decimal("300.00"), "criada_em": agora,
        "atualizada_em": agora,
    }


class PlanejamentoRemessasIntegracaoCefTest(unittest.TestCase):
    def test_divide_sem_perder_ou_repetir_combinacoes(self):
        planos = planejar_remessas_simuladas(8, 120, 50, Decimal("6.00"))
        self.assertEqual([50, 50, 20], [item.quantidade_combinacoes for item in planos])
        self.assertEqual([(1, 50), (51, 100), (101, 120)], [
            (item.ordem_inicial, item.ordem_final) for item in planos
        ])
        self.assertEqual(Decimal("720.00"), sum(
            (item.custo_previsto for item in planos), Decimal("0")
        ))
        self.assertEqual(3, len({item.chave_idempotencia for item in planos}))

    def test_transicoes_seguem_fluxo_do_simulador(self):
        estado = "RASCUNHO"
        for esperado in (
            "VALIDADA", "EM_PREENCHIMENTO",
            "PRONTA_PARA_CONFIRMACAO", "CONFIRMADA",
        ):
            estado = proximo_estado_simulador(estado)
            self.assertEqual(esperado, estado)
        with self.assertRaises(ErroRemessaIntegracaoCef):
            proximo_estado_simulador(estado)

    def test_fotografia_real_exige_simulacao_confirmada_e_chave_estavel(self):
        validar_origem_fotografia_real("SIMULADOR", "CONFIRMADA")
        self.assertEqual(chave_fotografia_real(8), chave_fotografia_real(8))
        self.assertNotEqual(chave_fotografia_real(8), chave_fotografia_real(9))
        with self.assertRaises(ErroRemessaIntegracaoCef):
            validar_origem_fotografia_real("SIMULADOR", "VALIDADA")
        with self.assertRaises(ErroRemessaIntegracaoCef):
            validar_origem_fotografia_real("REAL", "CONFIRMADA")


class ApiRemessasIntegracaoCefTest(unittest.TestCase):
    def setUp(self):
        self.app = criar_app({
            "TESTING": True,
            "LISTAR_LOTES_ELEGIVEIS_INTEGRACAO_CEF": lambda: ({
                "id_lote_jogos": 8, "numero_concurso_alvo": 3070,
                "quantidade_combinacoes": 50,
                "concluido_em": datetime(2026, 11, 25, 12, tzinfo=timezone.utc),
                "quantidade_remessas": 1,
            },),
            "LISTAR_REMESSAS_SIMULADAS_CEF": lambda _lote: (remessa(),),
            "PREPARAR_REMESSAS_SIMULADAS_CEF": lambda _lote: (remessa(),),
            "AVANCAR_REMESSA_SIMULADA_CEF": lambda _remessa: remessa("VALIDADA"),
            "EXECUTAR_PREENCHIMENTO_SIMULADO_CEF": (
                lambda _remessa: remessa("PRONTA_PARA_CONFIRMACAO")
            ),
            "CONFIRMAR_REMESSA_SIMULADA_CEF": lambda _remessa: remessa("CONFIRMADA"),
            "CRIAR_FOTOGRAFIA_REAL_CEF": lambda _remessa: {
                **remessa("VALIDADA"), "id_remessa": 2, "modo": "REAL",
                "id_remessa_origem": 1,
            },
        })
        self.cliente = self.app.test_client()

    def test_lista_e_prepara_remessas(self):
        lotes = self.cliente.get("/api/integracao-cef/lotes-elegiveis")
        lista = self.cliente.get("/api/integracao-cef/lotes/8/remessas")
        preparo = self.cliente.post("/api/integracao-cef/lotes/8/remessas/simulacao")
        self.assertEqual(200, lotes.status_code)
        self.assertEqual(3070, lotes.json["lotes"][0]["numero_concurso_alvo"])
        self.assertEqual(200, lista.status_code)
        self.assertEqual(201, preparo.status_code)
        self.assertEqual("300.00", preparo.json["remessas"][0]["custo_previsto"])

    def test_avanca_somente_por_comando_explicito(self):
        resposta = self.cliente.post("/api/integracao-cef/remessas/1/simulacao/avanco")
        self.assertEqual(200, resposta.status_code)
        self.assertEqual("VALIDADA", resposta.json["remessa"]["estado"])

    def test_executor_automatico_para_antes_da_confirmacao(self):
        resposta = self.cliente.post(
            "/api/integracao-cef/remessas/1/simulacao/execucao"
        )
        self.assertEqual(200, resposta.status_code)
        self.assertEqual(
            "PRONTA_PARA_CONFIRMACAO", resposta.json["remessa"]["estado"]
        )

    def test_confirmacao_permanece_uma_operacao_separada(self):
        resposta = self.cliente.post(
            "/api/integracao-cef/remessas/1/simulacao/confirmacao"
        )
        self.assertEqual(200, resposta.status_code)
        self.assertEqual("CONFIRMADA", resposta.json["remessa"]["estado"])

    def test_fotografia_real_nao_executa_portal(self):
        resposta = self.cliente.post(
            "/api/integracao-cef/remessas/1/real/fotografia"
        )
        self.assertEqual(201, resposta.status_code)
        self.assertEqual("REAL", resposta.json["remessa"]["modo"])
        self.assertEqual(1, resposta.json["remessa"]["id_remessa_origem"])
        self.assertIn("Nenhum acesso ao portal", resposta.json["mensagem"])


if __name__ == "__main__":
    unittest.main()

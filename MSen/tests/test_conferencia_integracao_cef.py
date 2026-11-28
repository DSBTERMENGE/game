from datetime import datetime, timezone
import unittest

from msen.api import criar_app
from msen.services.conferencia_integracao_cef import (
    ErroConferenciaIntegracaoCef,
    calcular_acertos,
)
from msen.services.relatorio_integracao_cef import gerar_pdf_conferencia


def conferencia():
    return {
        "id_conferencia": 4,
        "id_lote_jogos": 8,
        "numero_concurso": 3070,
        "resultado": (2, 11, 25, 36, 49, 53),
        "dezenas_selecionadas": (2, 8, 11, 25, 36, 49, 53),
        "acertos_selecao": 6,
        "conferida_em": datetime(2026, 11, 25, 12, tzinfo=timezone.utc),
        "totais_acertos": {str(n): (1 if n == 4 else 0) for n in range(7)},
        "filtro": "maior_3",
        "combinacoes": ({
            "id_remessa": 1,
            "ordem_remessa": 2,
            "dezenas": (2, 11, 25, 36, 50, 60),
            "acertos": 4,
            "identificacao_externa": "ABC-123",
        },),
    }


class CalculoConferenciaIntegracaoCefTest(unittest.TestCase):
    def test_calcula_intersecao_sem_depender_da_ordem(self):
        self.assertEqual(4, calcular_acertos((53, 2, 11, 60, 25, 1), (2, 11, 25, 36, 49, 53)))

    def test_recusa_resultado_sem_seis_dezenas_distintas(self):
        with self.assertRaises(ErroConferenciaIntegracaoCef):
            calcular_acertos((1, 2, 3, 4, 5, 6), (1, 1, 2, 3, 4, 5))


class ApiConferenciaIntegracaoCefTest(unittest.TestCase):
    def setUp(self):
        self.app = criar_app({
            "TESTING": True,
            "CONFERIR_LOTE_INTEGRACAO_CEF": lambda _id: conferencia(),
            "CONSULTAR_CONFERENCIA_INTEGRACAO_CEF": lambda _id: conferencia(),
            "GERAR_RELATORIO_INTEGRACAO_CEF": lambda _id, _filtro: conferencia(),
        })
        self.cliente = self.app.test_client()

    def test_executa_e_consulta_conferencia(self):
        executar = self.cliente.post("/api/integracao-cef/lotes/8/conferencia")
        consultar = self.cliente.get("/api/integracao-cef/lotes/8/conferencia")
        self.assertEqual(200, executar.status_code)
        self.assertEqual(200, consultar.status_code)
        self.assertEqual(6, executar.json["conferencia"]["acertos_selecao"])
        self.assertEqual(1, consultar.json["conferencia"]["totais_acertos"]["4"])

    def test_relatorio_filtrado_e_pdf(self):
        relatorio = self.cliente.get(
            "/api/integracao-cef/lotes/8/relatorio?filtro=maior_3"
        )
        pdf = self.cliente.get(
            "/api/integracao-cef/lotes/8/relatorio.pdf?filtro=maior_3"
        )
        self.assertEqual(200, relatorio.status_code)
        self.assertEqual(4, relatorio.json["relatorio"]["combinacoes"][0]["acertos"])
        self.assertEqual("application/pdf", pdf.mimetype)
        self.assertTrue(pdf.data.startswith(b"%PDF-1.4"))

    def test_gerador_pdf_produz_documento_fechado(self):
        pdf = gerar_pdf_conferencia(conferencia())
        self.assertTrue(pdf.startswith(b"%PDF-1.4"))
        self.assertTrue(pdf.rstrip().endswith(b"%%EOF"))

    def test_pdf_maior_que_tres_informa_quando_nao_ha_acerto(self):
        sem_acertos = conferencia()
        sem_acertos["combinacoes"] = ()
        self.app.config["GERAR_RELATORIO_INTEGRACAO_CEF"] = (
            lambda _id, _filtro: sem_acertos
        )
        resposta = self.cliente.get(
            "/api/integracao-cef/lotes/8/relatorio.pdf?filtro=maior_3"
        )
        self.assertEqual(409, resposta.status_code)
        self.assertEqual(
            "SEM_ACERTOS_MAIOR_QUE_TRES", resposta.json["erro"]["codigo"]
        )


if __name__ == "__main__":
    unittest.main()


import unittest

from msen.services.adaptador_playwright_cef import CargaRemessaPortalCef
from msen.services.comprovante_cef import extrair_texto_pdf, interpretar_comprovante_cef
from msen.services.relatorio_integracao_cef import gerar_pdf_conferencia
from msen.services.remessas_integracao_cef import ErroRemessaIntegracaoCef


def grupo():
    return {
        "ordens": (7, 8),
        "carga": CargaRemessaPortalCef(
            id_remessa=-1, modo="REAL", estado="VALIDADA",
            quantidade_combinacoes=2, custo_previsto=12,
            combinacoes=((2, 11, 25, 36, 49, 53), (3, 12, 26, 37, 50, 54)),
        ),
    }


class ComprovanteCefTest(unittest.TestCase):
    def test_leitor_extrai_texto_de_pdf_real(self):
        pdf = gerar_pdf_conferencia({
            "numero_concurso": 3070, "resultado": (1, 2, 3, 4, 5, 6),
            "dezenas_selecionadas": (1, 2, 3, 4, 5, 6), "acertos_selecao": 6,
            "totais_acertos": {}, "combinacoes": (),
        })
        texto = extrair_texto_pdf(pdf)
        self.assertIn("Relatorio de conferencia", texto)

    def test_extrai_operacao_data_e_associa_dezenas_as_ordens(self):
        texto = """Código da operação: 38491028471
Data e hora: 27/11/2026 14:35:20
Aposta 01: 02 11 25 36 49 53
Aposta 02: 03 12 26 37 50 54
"""
        item = interpretar_comprovante_cef(texto, grupo(), b"%PDF-fixture")
        self.assertEqual("38491028471", item.codigo_operacao)
        self.assertEqual([7, 8], [aposta["ordem_jogo"] for aposta in item.apostas])
        self.assertEqual("38491028471-01", item.apostas[0]["id_aposta_caixa"])
        self.assertEqual(64, len(item.hash_sha256))

    def test_recusa_comprovante_que_nao_contem_grupo_exato(self):
        texto = """Operação: ABCDE12345
Pagamento: 27/11/2026 14:35
Aposta 01: 02 11 25 36 49 53
Aposta 02: 04 13 27 38 51 55
"""
        with self.assertRaises(ErroRemessaIntegracaoCef) as contexto:
            interpretar_comprovante_cef(texto, grupo(), b"%PDF-fixture")
        self.assertEqual("COMPROVANTE_DIVERGENTE", contexto.exception.codigo)


if __name__ == "__main__":
    unittest.main()

from datetime import datetime, timezone
import unittest

from msen.api import criar_app
from msen.services.automacao_portal_cef import (
    DOMINIO_OFICIAL,
    ErroAutomacaoPortalCef,
    avaliar_prontidao_modo_real,
    impedir_execucao_real_nao_validada,
)


class Parametros:
    url_portal = "https://loteriasonline.caixa.gov.br/"
    conferida_em = datetime(2026, 11, 25, tzinfo=timezone.utc)
    modo_real_habilitado = True


class AutomacaoPortalCefTest(unittest.TestCase):
    def test_reconhece_dominio_e_adaptador_mas_mantem_execucao_bloqueada(self):
        prontidao = avaliar_prontidao_modo_real(Parametros())
        self.assertEqual("loteriasonline.caixa.gov.br", DOMINIO_OFICIAL)
        self.assertTrue(prontidao.url_oficial)
        self.assertTrue(prontidao.adaptador_validado)
        self.assertTrue(prontidao.pronto)
        self.assertEqual((), prontidao.impedimentos)

    def test_recusa_dominio_parecido_e_parametros_ausentes(self):
        class Falso(Parametros):
            url_portal = "https://loteriasonline.caixa.gov.br.exemplo.com/"

        self.assertFalse(avaliar_prontidao_modo_real(Falso()).url_oficial)
        self.assertIn(
            "PARAMETROS_NAO_CONFERIDOS",
            avaliar_prontidao_modo_real(None).impedimentos,
        )

    def test_execucao_real_ainda_nao_pode_ser_iniciada(self):
        with self.assertRaises(ErroAutomacaoPortalCef):
            impedir_execucao_real_nao_validada()

    def test_api_informa_bloqueio(self):
        app = criar_app({
            "TESTING": True,
            "CONSULTAR_PRONTIDAO_MODO_REAL_CEF": lambda: {
                "dominio_oficial": DOMINIO_OFICIAL,
                "url_oficial": True,
                "parametros_conferidos": True,
                "modo_real_solicitado": True,
                "adaptador_validado": False,
                "pronto": False,
                "impedimentos": ("ADAPTADOR_PORTAL_NAO_VALIDADO",),
            },
        })
        resposta = app.test_client().get("/api/integracao-cef/modo-real/prontidao")
        self.assertEqual(200, resposta.status_code)
        self.assertFalse(resposta.json["prontidao"]["pronto"])


if __name__ == "__main__":
    unittest.main()

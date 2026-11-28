import time
import unittest

from msen.api import criar_app
from msen.services.gerenciador_execucao_cef import GerenciadorExecucaoAssistidaCef


class GerenciadorExecucaoAssistidaCefTest(unittest.TestCase):
    def test_publica_etapas_sem_executar_confirmacao_final(self):
        gerenciador = GerenciadorExecucaoAssistidaCef()

        def executor(notificar):
            notificar("AGUARDANDO_VOLANTE_MEGA_SENA", None)
            notificar("PRONTA_PARA_SALVAR_CARRINHO", None)

        iniciada = gerenciador.iniciar(12, executor)
        for _ in range(100):
            atual = gerenciador.consultar(iniciada["id_execucao"])
            if atual["estado"] == "PRONTA_PARA_SALVAR_CARRINHO":
                break
            time.sleep(0.005)
        self.assertEqual("PRONTA_PARA_SALVAR_CARRINHO", atual["estado"])
        self.assertIsNone(atual["erro"])

    def test_api_exige_frase_de_confirmacao_exata(self):
        gerenciador = GerenciadorExecucaoAssistidaCef()
        app = criar_app({
            "TESTING": True,
            "GERENCIADOR_EXECUCAO_ASSISTIDA_CEF": gerenciador,
            "EXECUTAR_REMESSA_REAL_CEF": lambda _id, notificar: notificar(
                "PRONTA_PARA_SALVAR_CARRINHO", None
            ),
        })
        cliente = app.test_client()
        recusada = cliente.post("/api/integracao-cef/remessas/12/real/execucao", json={})
        aceita = cliente.post(
            "/api/integracao-cef/remessas/12/real/execucao",
            json={"confirmacao": "PREENCHER_ATE_ANTES_DE_SALVAR_CARRINHO"},
        )
        self.assertEqual(400, recusada.status_code)
        self.assertEqual(202, aceita.status_code)
        identificador = aceita.json["execucao"]["id_execucao"]
        consulta = cliente.get(f"/api/integracao-cef/execucoes-reais/{identificador}")
        self.assertEqual(200, consulta.status_code)


if __name__ == "__main__":
    unittest.main()

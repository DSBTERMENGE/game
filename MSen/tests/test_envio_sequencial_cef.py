import time
import unittest
from io import BytesIO

from msen.api import criar_app
from msen.services.gerenciador_envio_apostas_cef import GerenciadorEnvioApostasCef


def aguardar(gerenciador, identificador, estados):
    for _ in range(200):
        atual = gerenciador.consultar(identificador)
        if atual["estado"] in estados:
            return atual
        time.sleep(0.005)
    return atual


class GerenciadorEnvioApostasCefTest(unittest.TestCase):
    def test_processa_grupos_em_ordem_quando_confirmados(self):
        processados = []
        gerenciador = GerenciadorEnvioApostasCef()

        def executor(grupo, notificar):
            processados.append(grupo["numero"])
            notificar("PREENCHENDO_CARRINHO")
            return {"confirmado": True}

        inicio = gerenciador.iniciar(8, ({"numero": 1}, {"numero": 2}), executor)
        atual = aguardar(gerenciador, inicio["id_execucao"], {"CONCLUIDA", "FALHOU"})
        self.assertEqual("CONCLUIDA", atual["estado"])
        self.assertEqual([1, 2], processados)
        self.assertEqual(2, atual["grupos_concluidos"])

    def test_para_sem_marcar_grupo_quando_nao_ha_confirmacao_real(self):
        gerenciador = GerenciadorEnvioApostasCef()
        inicio = gerenciador.iniciar(
            8, ({"numero": 1}, {"numero": 2}),
            lambda _grupo, _notificar: {"confirmado": False},
        )
        atual = aguardar(
            gerenciador, inicio["id_execucao"], {"AGUARDANDO_CONFIRMACAO_CEF"}
        )
        self.assertEqual("AGUARDANDO_CONFIRMACAO_CEF", atual["estado"])
        self.assertEqual(0, atual["grupos_concluidos"])

    def test_falha_interrompe_antes_do_grupo_seguinte(self):
        gerenciador = GerenciadorEnvioApostasCef()
        processados = []

        def executor(grupo, _notificar):
            processados.append(grupo["numero"])
            raise RuntimeError("portal indisponível")

        inicio = gerenciador.iniciar(8, ({"numero": 1}, {"numero": 2}), executor)
        atual = aguardar(gerenciador, inicio["id_execucao"], {"FALHOU"})
        self.assertEqual([1], processados)
        self.assertEqual("Processamento interrompido com segurança", atual["etapa"])

    def test_api_inicia_e_publica_progresso(self):
        gerenciador = GerenciadorEnvioApostasCef()
        app = criar_app({
            "TESTING": True,
            "GERENCIADOR_ENVIO_APOSTAS_CEF": gerenciador,
            "PREPARAR_GRUPOS_ENVIO_CEF": lambda _id: ({"numero": 1},),
            "EXECUTAR_GRUPO_ENVIO_CEF": (
                lambda _grupo, notificar: (
                    notificar("PREENCHENDO_CARRINHO"), {"confirmado": False}
                )[1]
            ),
        })
        cliente = app.test_client()
        recusada = cliente.post(
            "/api/integracao-cef/lotes/8/envio/execucoes", json={}
        )
        iniciada = cliente.post(
            "/api/integracao-cef/lotes/8/envio/execucoes",
            json={"confirmacao": "CONFIRMAR_ENVIO_APOSTAS"},
        )
        self.assertEqual(400, recusada.status_code)
        self.assertEqual(202, iniciada.status_code)
        identificador = iniciada.json["execucao"]["id_execucao"]
        atual = aguardar(
            gerenciador, identificador, {"AGUARDANDO_CONFIRMACAO_CEF"}
        )
        consulta = cliente.get(
            f"/api/integracao-cef/envio/execucoes/{identificador}"
        )
        self.assertEqual("AGUARDANDO_CONFIRMACAO_CEF", atual["estado"])
        self.assertEqual(200, consulta.status_code)

    def test_confirmacao_gravada_retoma_no_grupo_seguinte(self):
        gerenciador = GerenciadorEnvioApostasCef()
        registrados = []
        inicio = gerenciador.iniciar(
            8,
            ({"numero": 1}, {"numero": 2}),
            lambda _grupo, _notificar: {"confirmado": False},
        )
        identificador = inicio["id_execucao"]
        aguardar(gerenciador, identificador, {"AGUARDANDO_CONFIRMACAO_CEF"})
        gerenciador.confirmar_grupo(
            identificador,
            {"codigo": "CEF-1"},
            lambda grupo, confirmacao: registrados.append((grupo["numero"], confirmacao)),
        )
        atual = aguardar(
            gerenciador, identificador, {"AGUARDANDO_CONFIRMACAO_CEF", "FALHOU"}
        )
        self.assertEqual([(1, {"codigo": "CEF-1"})], registrados)
        self.assertEqual(1, atual["grupos_concluidos"])
        self.assertEqual(2, atual["grupo_atual"])

    def test_api_recusa_confirmacao_sem_comprovante(self):
        gerenciador = GerenciadorEnvioApostasCef()
        gravadas = []
        app = criar_app({
            "TESTING": True,
            "GERENCIADOR_ENVIO_APOSTAS_CEF": gerenciador,
            "PREPARAR_GRUPOS_ENVIO_CEF": lambda _id: (
                {"numero": 1, "ordens": (1,)}, {"numero": 2, "ordens": (2,)}
            ),
            "EXECUTAR_GRUPO_ENVIO_CEF": (
                lambda _grupo, _notificar: {"confirmado": False}
            ),
            "REGISTRAR_CONFIRMACAO_GRUPO_CEF": (
                lambda id_lote, grupo, dados: gravadas.append(
                    (id_lote, grupo["numero"], dados["codigo_operacao"])
                )
            ),
        })
        cliente = app.test_client()
        inicio = cliente.post(
            "/api/integracao-cef/lotes/8/envio/execucoes",
            json={"confirmacao": "CONFIRMAR_ENVIO_APOSTAS"},
        ).json["execucao"]
        aguardar(gerenciador, inicio["id_execucao"], {"AGUARDANDO_CONFIRMACAO_CEF"})
        resposta = cliente.post(
            f"/api/integracao-cef/envio/execucoes/{inicio['id_execucao']}/confirmacao",
            json={"codigo_operacao": "OP-1"},
        )
        self.assertEqual(409, resposta.status_code)
        self.assertEqual("COMPROVANTE_OBRIGATORIO", resposta.json["erro"]["codigo"])

    def test_api_importa_comprovante_e_retoma_proximo_grupo(self):
        gerenciador = GerenciadorEnvioApostasCef()
        gravadas = []
        app = criar_app({
            "TESTING": True,
            "GERENCIADOR_ENVIO_APOSTAS_CEF": gerenciador,
            "PREPARAR_GRUPOS_ENVIO_CEF": lambda _id: (
                {"numero": 1, "ordens": (1,)}, {"numero": 2, "ordens": (2,)}
            ),
            "EXECUTAR_GRUPO_ENVIO_CEF": lambda _grupo, _notificar: {"confirmado": False},
            "PROCESSAR_COMPROVANTE_GRUPO_CEF": lambda _lote, _grupo, _arquivo, _pasta: {
                "codigo_operacao": "OP-CEF-1", "data_envio": "2026-11-27T15:00:00",
                "apostas": [{"ordem_jogo": 1}], "caminho_comprovante": "teste.pdf",
                "hash_comprovante": "a" * 64,
            },
            "REGISTRAR_CONFIRMACAO_GRUPO_CEF": lambda lote, grupo, dados: gravadas.append(
                (lote, grupo["numero"], dados["codigo_operacao"])
            ),
        })
        cliente = app.test_client()
        inicio = cliente.post(
            "/api/integracao-cef/lotes/8/envio/execucoes",
            json={"confirmacao": "CONFIRMAR_ENVIO_APOSTAS"},
        ).json["execucao"]
        aguardar(gerenciador, inicio["id_execucao"], {"AGUARDANDO_CONFIRMACAO_CEF"})
        resposta = cliente.post(
            f"/api/integracao-cef/envio/execucoes/{inicio['id_execucao']}/comprovante",
            data={"comprovante": (BytesIO(b"%PDF-teste"), "comprovante.pdf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(200, resposta.status_code)
        self.assertEqual([(8, 1, "OP-CEF-1")], gravadas)
        atual = aguardar(
            gerenciador, inicio["id_execucao"], {"AGUARDANDO_CONFIRMACAO_CEF", "FALHOU"}
        )
        self.assertEqual(1, atual["grupos_concluidos"])


if __name__ == "__main__":
    unittest.main()

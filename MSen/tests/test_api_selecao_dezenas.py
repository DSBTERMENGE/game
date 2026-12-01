"""Testes do contrato HTTP da Seleção de dezenas."""

from threading import Event
import time
import unittest

import psycopg
from io import BytesIO

from msen.api import criar_app
from msen.api.selecao_dezenas import GerenciadorBacktests
from msen.services import configuracao_selecao_inicial


def configuracao_json():
    configuracao = configuracao_selecao_inicial()
    return {
        "nome": configuracao.nome,
        "fator_k": str(configuracao.fator_k),
        "fator_j": str(configuracao.fator_j),
        "observacao": configuracao.observacao,
    }


def aguardar(gerenciador, identificador, estados, limite=1):
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        dados = gerenciador.obter(identificador)
        if dados["estado"] in estados:
            return dados
        time.sleep(0.005)
    raise AssertionError("A execução não atingiu o estado esperado.")


class ApiSelecaoDezenasTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.salvas = []
        self.alteradas = []
        self.excluidas = []
        self.previas = []
        self.previsoes = []
        self.persistencias = []
        self.disparos_screener = []
        self.disparos_estudo = []
        self.estudos_registrados = []
        self.resultados_estudo = []
        self.estudos_ativados = []
        self.selecoes_aprovadas = []
        self.previas_backtest = []
        self.gerenciador_backtest = GerenciadorBacktests(
            lambda solicitacao, progresso, cancelado: (
                progresso("Calculando relatório do Backtest", 3, 3) or {
                    "id_configuracao_selecao": solicitacao[
                        "id_configuracao_selecao"
                    ],
                    "pontos": [{
                        "concurso": solicitacao["concurso_inicial"],
                        "quantidade_dezenas": 12,
                        "quantidade_acertos": 3,
                    }],
                    "persistido": False,
                    "cancelado": cancelado(),
                }
            )
        )
        self.app = criar_app({
            "TESTING": True,
            "LISTAR_CONFIGURACOES_SELECAO": lambda: [{"id_configuracao_selecao": 1}],
            "SALVAR_CONFIGURACAO_SELECAO": lambda config: (
                self.salvas.append(config) or {"id_configuracao_selecao": 1}
            ),
            "ATUALIZAR_CONFIGURACAO_SELECAO": lambda identificador, config: (
                self.alteradas.append((identificador, config))
                or {"id_configuracao_selecao": identificador}
            ),
            "EXCLUIR_CONFIGURACAO_SELECAO": lambda identificador: (
                self.excluidas.append(identificador)
            ),
            "PREPARAR_PESQUISA_SELECAO": lambda config, inicio, final: (
                self.previas.append((config, inicio, final)) or {"quantidade_alvos": 10}
            ),
            "PREPARAR_BACKTEST_SELECAO": (
                lambda identificador, inicio, final: (
                    self.previas_backtest.append(
                        (identificador, inicio, final)
                    ) or {
                        "id_configuracao_selecao": identificador,
                        "periodo": {
                            "concurso_inicial": inicio,
                            "concurso_final": 3069 if final is None else final,
                            "quantidade_concursos": (
                                (3069 if final is None else final) - inicio + 1
                            ),
                        },
                        "persistira_resultados": False,
                    }
                )
            ),
            "GERENCIADOR_BACKTEST_SELECAO": (
                self.gerenciador_backtest
            ),
            "DETALHAR_PREVISAO_SELECAO": lambda identificador: [
                {"id": identificador, "concurso": 500}
            ],
            "LISTAR_PREVISOES_CONFIGURACAO": lambda identificador: [{
                "id_alvo_selecao": 2571,
                "numero_concurso_alvo": 3070,
                "numero_concurso_corte": 3069,
                "situacao": "PENDENTE",
                "dezenas_retornadas": [2, 11, 14, 15, 16, 18],
                "quantidade_retornada": 6,
            }] if identificador == 5 else [],
            "CONSULTAR_REGISTRO_ATIVO_ATUAL": lambda: {
                "numero_concurso_alvo": 3092,
                "id_configuracao_selecao": 5,
                "registro_ativo": {
                    "id_alvo_selecao": 2576,
                    "numero_concurso_alvo": 3092,
                },
            },
            "ATUALIZAR_PREVISOES_SELECAO": lambda identificador: (
                self.previsoes.append(identificador) or {"concurso_corte": 3069}
            ),
            "PREVIA_JOGOS_SELECAO": lambda alvo: {
                "id_alvo": alvo, "quantidade_combinacoes": 7
            },
            "PERSISTIR_JOGOS_SELECAO": lambda alvo, autorizar, confirmar: (
                self.persistencias.append((alvo, autorizar, confirmar))
                or {"id_lote_jogos": 4}
            ),
            "APLICAR_SCREENER_SELECAO": lambda solicitacao: (
                self.disparos_screener.append(solicitacao) or {
                    "total_recebido": 7, "total_aprovado": 2,
                    "total_excluido": 5, "combinacoes_aprovadas": [],
                    "exclusoes": [],
                }
            ),
            "APLICAR_SCREENER_ESTUDO": lambda dezenas, quantidade, valor: (
                self.disparos_estudo.append((dezenas, quantidade, valor)) or {
                    "total_recebido": 7, "total_aprovado": 2,
                    "total_excluido": 5, "combinacoes_aprovadas": [],
                    "exclusoes": [],
                }
            ),
            "REGISTRAR_ESTUDO_CONFIGURACAO": lambda config, alvo, corte, dezenas: (
                self.estudos_registrados.append((config, alvo, corte, dezenas))
                or {"id_estudo_configuracao": 31}
            ),
            "REGISTRAR_SCREENER_ESTUDO": lambda estudo, limite, aprovadas, examinadas, excluidas, interrompido: (
                self.resultados_estudo.append((estudo, limite, aprovadas, examinadas, excluidas, interrompido))
                or {"id_estudo_configuracao": estudo}
            ),
            "LISTAR_ESTUDOS_CONFIGURACAO": lambda concurso: [{
                "id_estudo_configuracao": 31,
                "numero_concurso_alvo": concurso,
                "quantidade_dezenas": 17,
                "quantidade_combinacoes_aprovadas": 100,
            }],
            "ATIVAR_ESTUDO_CONFIGURACAO": lambda estudo: (
                self.estudos_ativados.append(estudo) or {
                    "nova_previsao": {"id_execucao_selecao": 91},
                    "id_alvo_ativo": 51,
                    "id_alvo_substituido": None,
                }
            ),
            "REGISTRAR_SELECAO_APROVADA": lambda alvo, combinacoes: (
                self.selecoes_aprovadas.append((alvo, combinacoes))
                or {"id_lote_jogos": 8, "quantidade_combinacoes": len(combinacoes)}
            ),
            "GERAR_EXCEL_SELECAO_APROVADA": lambda alvo, combinacoes: (
                BytesIO(b"xlsx"), f"selecao_concurso_{alvo}.xlsx"
            ),
        })
        self.cliente = self.app.test_client()

    def test_lista_e_cria_configuracao(self) -> None:
        lista = self.cliente.get("/api/selecao-dezenas/configuracoes")
        criada = self.cliente.post("/api/selecao-dezenas/configuracoes", json={
            "configuracao": configuracao_json()
        })
        self.assertEqual(200, lista.status_code)
        self.assertEqual(1, lista.json["configuracoes"][0]["id_configuracao_selecao"])
        self.assertEqual(201, criada.status_code)
        self.assertEqual("", self.salvas[0].observacao)

    def test_altera_e_exclui_configuracao(self) -> None:
        alterada = self.cliente.put(
            "/api/selecao-dezenas/configuracoes/7",
            json={"configuracao": configuracao_json()},
        )
        excluida = self.cliente.delete(
            "/api/selecao-dezenas/configuracoes/7"
        )

        self.assertEqual(200, alterada.status_code)
        self.assertEqual(7, self.alteradas[0][0])
        self.assertEqual("Config: k=1,00; j=0,00", self.alteradas[0][1].nome)
        self.assertEqual(204, excluida.status_code)
        self.assertEqual([7], self.excluidas)

    def test_pagina_liga_botao_ao_endpoint_do_screener(self) -> None:
        pagina = self.cliente.get("/selecao-dezenas.html")
        javascript = self.cliente.get("/js/selecao-dezenas.js")
        self.assertEqual(200, pagina.status_code)
        self.assertEqual(200, javascript.status_code)
        self.assertIn("botao-iniciar-screener-jogos", pagina.get_data(as_text=True))
        self.assertIn("resultado-screener-jogos", pagina.get_data(as_text=True))
        self.assertIn("botao-expandir-previsoes", pagina.get_data(as_text=True))
        self.assertIn("botao-nova-configuracao", pagina.get_data(as_text=True))
        self.assertIn("botao-editar-configuracao", pagina.get_data(as_text=True))
        self.assertIn("botao-excluir-configuracao", pagina.get_data(as_text=True))
        self.assertIn("selecao-observacao", pagina.get_data(as_text=True))
        self.assertNotIn("selecao-modo-quantidade", pagina.get_data(as_text=True))
        self.assertNotIn("selecao-versao", pagina.get_data(as_text=True))
        codigo = javascript.get_data(as_text=True)
        self.assertIn("iniciarScreenerJogos", codigo)
        self.assertIn("renderizarResultadoScreener", codigo)
        self.assertIn("alternarTabelaPrevisoes", codigo)
        self.assertIn("confirmarDescarteConfiguracao", codigo)
        self.assertIn('addEventListener("beforeunload"', codigo)
        self.assertIn('addEventListener("dblclick"', codigo)
        self.assertIn("Nenhuma combinação foi aprovada", codigo)
        self.assertIn("/screener`", codigo)
        self.assertNotIn("limite_raridade", codigo)

    def test_registra_e_exporta_somente_combinacoes_aprovadas(self) -> None:
        jogos = [[1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 7]]
        registro = self.cliente.post(
            "/api/selecao-dezenas/alvos/19/selecao-aprovada",
            json={"combinacoes": jogos},
        )
        excel = self.cliente.post(
            "/api/selecao-dezenas/alvos/19/selecao-aprovada/excel",
            json={"combinacoes": jogos},
        )
        self.assertEqual(201, registro.status_code)
        self.assertEqual((19, jogos), self.selecoes_aprovadas[0])
        self.assertEqual(200, excel.status_code)
        self.assertIn("spreadsheetml", excel.content_type)

    def test_previa_normaliza_periodo_e_configuracao(self) -> None:
        resposta = self.cliente.post("/api/selecao-dezenas/previa", json={
            "configuracao": configuracao_json(),
            "concurso_inicial": 500, "concurso_final": 700,
        })
        self.assertEqual(200, resposta.status_code)
        self.assertEqual(10, resposta.json["quantidade_alvos"])
        self.assertEqual((500, 700), self.previas[0][1:])

    def test_previa_de_rascunho_nao_salva_configuracao(self) -> None:
        rascunho = configuracao_json() | {
            "fator_k": "0.234567",
            "observacao": "teste ainda não salvo",
        }

        resposta = self.cliente.post("/api/selecao-dezenas/previa", json={
            "configuracao": rascunho,
        })

        self.assertEqual(200, resposta.status_code)
        self.assertEqual([], self.salvas)
        self.assertEqual("Config: k=0,234567; j=0,00", self.previas[0][0].nome)

    def test_rejeita_configuracao_incompleta_e_campo_desconhecido(self) -> None:
        for corpo in (
            {"configuracao": {}},
            {"configuracao": configuracao_json(), "intruso": True},
            {"configuracao": configuracao_json(), "concurso_inicial": 499},
        ):
            with self.subTest(corpo=corpo):
                resposta = self.cliente.post("/api/selecao-dezenas/previa", json=corpo)
                self.assertEqual(400, resposta.status_code)

    def test_rejeita_campo_legado_de_horizonte(self) -> None:
        resposta = self.cliente.post("/api/selecao-dezenas/configuracoes", json={
            "configuracao": configuracao_json() | {"horizonte_concursos": 1},
        })

        self.assertEqual(400, resposta.status_code)

    def test_previa_inicia_e_consulta_backtest(self) -> None:
        corpo = {
            "id_configuracao_selecao": 7,
            "concurso_inicial": 500,
        }
        previa = self.cliente.post(
            "/api/selecao-dezenas/backtests/previa", json=corpo
        )
        inicio = self.cliente.post(
            "/api/selecao-dezenas/backtests", json=corpo
        )

        self.assertEqual(200, previa.status_code)
        self.assertFalse(previa.json["persistira_resultados"])
        self.assertEqual((7, 500, None), self.previas_backtest[0])
        self.assertEqual(202, inicio.status_code)
        final = aguardar(
            self.gerenciador_backtest, inicio.json["id"], {"CONCLUIDA"}
        )
        consulta = self.cliente.get(
            f"/api/selecao-dezenas/backtests/{inicio.json['id']}"
        )
        self.assertEqual(100, final["percentual"])
        self.assertFalse(consulta.json["resultado"]["persistido"])
        self.assertEqual(500, consulta.json["resultado"]["pontos"][0]["concurso"])

    def test_previa_backtest_adota_ultimo_concurso(self) -> None:
        previa = self.cliente.post(
            "/api/selecao-dezenas/backtests/previa",
            json={
                "id_configuracao_selecao": 7,
                "concurso_inicial": 500,
            },
        )

        self.assertEqual(200, previa.status_code)
        self.assertEqual((7, 500, None), self.previas_backtest[0])
        self.assertEqual(3069, previa.json["periodo"]["concurso_final"])
        self.assertEqual(2570, previa.json["periodo"]["quantidade_concursos"])

    def test_backtest_exige_id_salvo_e_periodo_valido(self) -> None:
        for corpo in (
            {
                "configuracao": configuracao_json(),
                "concurso_inicial": 500,
            },
            {
                "id_configuracao_selecao": 0,
                "concurso_inicial": 500,
            },
            {
                "id_configuracao_selecao": 1,
                "concurso_inicial": 499,
            },
            {
                "id_configuracao_selecao": 1,
                "concurso_inicial": 500,
                "concurso_final": 500,
            },
        ):
            with self.subTest(corpo=corpo):
                resposta = self.cliente.post(
                    "/api/selecao-dezenas/backtests/previa",
                    json=corpo,
                )
                self.assertEqual(400, resposta.status_code)

    def test_nova_execucao_temporaria_descarta_relatorio_anterior(self) -> None:
        corpo = {
            "id_configuracao_selecao": 1,
            "concurso_inicial": 500,
        }
        primeira = self.cliente.post(
            "/api/selecao-dezenas/backtests", json=corpo
        )
        aguardar(self.gerenciador_backtest, primeira.json["id"], {"CONCLUIDA"})
        segunda = self.cliente.post(
            "/api/selecao-dezenas/backtests", json=corpo
        )
        aguardar(self.gerenciador_backtest, segunda.json["id"], {"CONCLUIDA"})

        antiga = self.cliente.get(
            f"/api/selecao-dezenas/backtests/{primeira.json['id']}"
        )
        self.assertEqual(404, antiga.status_code)
        self.assertEqual(
            "BACKTEST_NAO_ENCONTRADO", antiga.json["erro"]["codigo"]
        )

    def test_descarta_relatorio_backtest_concluido(self) -> None:
        corpo = {
            "id_configuracao_selecao": 1,
            "concurso_inicial": 500,
        }
        inicio = self.cliente.post(
            "/api/selecao-dezenas/backtests", json=corpo
        )
        aguardar(self.gerenciador_backtest, inicio.json["id"], {"CONCLUIDA"})

        descarte = self.cliente.delete(
            f"/api/selecao-dezenas/backtests/{inicio.json['id']}"
        )
        consulta = self.cliente.get(
            f"/api/selecao-dezenas/backtests/{inicio.json['id']}"
        )
        self.assertEqual(204, descarte.status_code)
        self.assertEqual(404, consulta.status_code)

    def test_atualiza_e_consulta_previsao_futura(self) -> None:
        atualizada = self.cliente.post("/api/selecao-dezenas/previsoes", json={
            "id_configuracao_selecao": 7
        })
        detalhes = self.cliente.get(
            "/api/selecao-dezenas/previsoes/8/detalhes"
        )
        self.assertEqual(3069, atualizada.json["concurso_corte"])
        self.assertEqual([7], self.previsoes)
        self.assertEqual(8, detalhes.json["detalhes"][0]["id"])

    def test_previsao_exige_identificador_de_configuracao_salva(self) -> None:
        for corpo in (
            {"configuracao": configuracao_json()},
            {"id_configuracao_selecao": 0},
            {"id_configuracao_selecao": "1"},
        ):
            with self.subTest(corpo=corpo):
                resposta = self.cliente.post(
                    "/api/selecao-dezenas/previsoes", json=corpo
                )
                self.assertEqual(400, resposta.status_code)

    def test_lista_previsoes_ja_registradas_da_configuracao(self) -> None:
        resposta = self.cliente.get(
            "/api/selecao-dezenas/configuracoes/5/previsoes"
        )
        self.assertEqual(200, resposta.status_code)
        self.assertEqual(2571, resposta.json["detalhes"][0]["id_alvo_selecao"])

    def test_consulta_registro_ativo_do_alvo_local_atual(self) -> None:
        resposta = self.cliente.get(
            "/api/selecao-dezenas/registro-ativo-atual"
        )
        self.assertEqual(200, resposta.status_code)
        self.assertEqual(3092, resposta.json["numero_concurso_alvo"])
        self.assertEqual(2576, resposta.json["registro_ativo"]["id_alvo_selecao"])

    def test_previa_e_persistencia_de_jogos(self) -> None:
        previa = self.cliente.get(
            "/api/selecao-dezenas/alvos/9/jogos/previa"
        )
        gravacao = self.cliente.post(
            "/api/selecao-dezenas/alvos/9/jogos",
            json={
                "autorizar_persistencia": True,
                "confirmar_volume_elevado": False,
            },
        )
        self.assertEqual(7, previa.json["quantidade_combinacoes"])
        self.assertEqual(201, gravacao.status_code)
        self.assertEqual((9, True, False), self.persistencias[0])

    def test_rejeita_flags_de_persistencia_invalidas(self) -> None:
        resposta = self.cliente.post(
            "/api/selecao-dezenas/alvos/9/jogos",
            json={"autorizar_persistencia": "sim"},
        )
        self.assertEqual(400, resposta.status_code)

    def test_dispara_screener_com_contrato_validado(self) -> None:
        resposta = self.cliente.post(
            "/api/selecao-dezenas/alvos/9/screener",
            json={
                "quantidade_maxima_jogos": 120,
                "valor_unitario_centavos": 500,
            },
        )
        self.assertEqual(200, resposta.status_code)
        self.assertEqual(2, resposta.json["total_aprovado"])
        solicitacao = self.disparos_screener[0]
        self.assertEqual(9, solicitacao.id_alvo)
        self.assertEqual(120, solicitacao.quantidade_maxima_jogos)
        self.assertEqual(500, solicitacao.valor_unitario_centavos)

    def test_rejeita_disparo_screener_invalido_sem_chamar_servico(self) -> None:
        resposta = self.cliente.post(
            "/api/selecao-dezenas/alvos/9/screener",
            json={"quantidade_maxima_jogos": 0, "valor_unitario_centavos": 500},
        )
        self.assertEqual(400, resposta.status_code)
        self.assertEqual([], self.disparos_screener)

    def test_dispara_screener_para_estudo_sem_registrar_previsao(self) -> None:
        resposta = self.cliente.post(
            "/api/selecao-dezenas/estudos/screener",
            json={
                "dezenas": [1, 2, 3, 4, 5, 6, 7],
                "quantidade_maxima_jogos": 120,
                "valor_unitario_centavos": 500,
            },
        )
        self.assertEqual(200, resposta.status_code)
        self.assertEqual(2, resposta.json["total_aprovado"])
        self.assertEqual(((1, 2, 3, 4, 5, 6, 7), 120, 500), self.disparos_estudo[0])

    def test_rejeita_estudo_sem_seis_dezenas(self) -> None:
        resposta = self.cliente.post(
            "/api/selecao-dezenas/estudos/screener",
            json={
                "dezenas": [1, 2, 3, 4, 5],
                "quantidade_maxima_jogos": 10,
                "valor_unitario_centavos": 500,
            },
        )
        self.assertEqual(400, resposta.status_code)
        self.assertEqual([], self.disparos_estudo)

    def test_registra_estudo_e_seu_resultado_do_screener(self) -> None:
        estudo = self.cliente.post(
            "/api/selecao-dezenas/estudos",
            json={
                "id_configuracao_selecao": 7,
                "numero_concurso_alvo": 3092,
                "numero_concurso_corte": 3091,
                "dezenas": [3, 5, 7, 9, 12, 16],
            },
        )
        resultado = self.cliente.patch(
            "/api/selecao-dezenas/estudos/31/screener",
            json={
                "quantidade_maxima_jogos": 120,
                "quantidade_combinacoes_aprovadas": 100,
                "quantidade_combinacoes_examinadas": 500,
                "quantidade_combinacoes_excluidas": 400,
                "screener_interrompido_limite": True,
            },
        )
        comparativo = self.cliente.get(
            "/api/selecao-dezenas/estudos/concurso/3092"
        )
        ativacao = self.cliente.post(
            "/api/selecao-dezenas/estudos/31/ativacao"
        )
        self.assertEqual(201, estudo.status_code)
        self.assertEqual(200, resultado.status_code)
        self.assertEqual(200, comparativo.status_code)
        self.assertEqual(200, ativacao.status_code)
        self.assertEqual([31], self.estudos_ativados)
        self.assertEqual(100, comparativo.json["estudos"][0]["quantidade_combinacoes_aprovadas"])
        self.assertEqual((7, 3092, 3091, [3, 5, 7, 9, 12, 16]), self.estudos_registrados[0])
        self.assertEqual((31, 120, 100, 500, 400, True), self.resultados_estudo[0])

    def test_rejeita_limite_de_raridade_obsoleto(self) -> None:
        resposta = self.cliente.post(
            "/api/selecao-dezenas/alvos/9/screener",
            json={
                "quantidade_maxima_jogos": 120,
                "valor_unitario_centavos": 500,
                "limite_raridade": 10,
            },
        )
        self.assertEqual(400, resposta.status_code)
        self.assertEqual([], self.disparos_screener)

    def test_indisponibilidade_do_banco_nao_expoe_detalhes(self) -> None:
        def indisponivel(*_args):
            raise psycopg.OperationalError("senha secreta e host interno")
        app = criar_app({
            "TESTING": True,
            "LISTAR_CONFIGURACOES_SELECAO": indisponivel,
        })
        resposta = app.test_client().get("/api/selecao-dezenas/configuracoes")
        self.assertEqual(503, resposta.status_code)
        self.assertEqual("BANCO_INDISPONIVEL", resposta.json["erro"]["codigo"])
        self.assertNotIn("senha", resposta.get_data(as_text=True))


class GerenciadorBacktestsTestCase(unittest.TestCase):
    def test_cancelamento_e_bloqueio_de_execucao_dupla(self) -> None:
        iniciou = Event()
        def operacao(_solicitacao, progresso, cancelado):
            progresso("Executando", 1, 2)
            iniciou.set()
            while not cancelado():
                time.sleep(0.001)
            return {"estado": "CANCELADA"}
        gerenciador = GerenciadorBacktests(operacao)
        primeira = gerenciador.iniciar({})
        self.assertTrue(iniciou.wait(1))
        with self.assertRaises(Exception):
            gerenciador.iniciar({})
        gerenciador.cancelar(primeira["id"])
        final = aguardar(gerenciador, primeira["id"], {"CANCELADA"})
        self.assertEqual("CANCELADA", final["estado"])


if __name__ == "__main__":
    unittest.main()

import unittest
from types import SimpleNamespace

from msen.services.aplicacao_screener_selecao import aplicar_screener_selecao
from msen.services.solicitacao_screener_selecao import SolicitacaoScreenerSelecao


class AplicacaoScreenerSelecaoTestCase(unittest.TestCase):
    def test_entrega_contrato_e_plano_ao_motor_comum(self):
        recebidos = {}
        solicitacao = SolicitacaoScreenerSelecao.criar(
            id_alvo=9, quantidade_maxima_jogos=10,
            valor_unitario_centavos=500,
        )

        familias = (object(),)

        def executar(combinacoes, plano_recebido, *, limite_aprovadas):
            recebidos.update(
                combinacoes=combinacoes, familias=plano_recebido,
                limite_aprovadas=limite_aprovadas,
            )
            return SimpleNamespace(
                total_inicial=7,
                total_aprovado=2,
                total_excluido=5,
                familias=(
                    SimpleNamespace(codigo_familia="ESTATISTICA", nome_familia="Estatísticos", entrada=7, exclusoes=2, saldo=5, filtros=(SimpleNamespace(nome_filtro="Soma", avaliacoes=7, exclusoes=2, saldo=5),)),
                    SimpleNamespace(codigo_familia="GEOMETRIA", nome_familia="Geométricos", entrada=5, exclusoes=2, saldo=3, filtros=()),
                    SimpleNamespace(codigo_familia="PADROES", nome_familia="Padrões", entrada=3, exclusoes=1, saldo=2, filtros=()),
                ),
                combinacoes_aprovadas=((1, 2, 3, 4, 5, 6), (1, 2, 3, 4, 5, 7)),
            )

        resultado = aplicar_screener_selecao(
            solicitacao,
            verificar_referencias=lambda: {
                "atualizado": True, "quantidade_resultados": 3069,
            },
            carregar_dezenas=lambda id_alvo: (1, 2, 3, 4, 5, 6, 7),
            montar_plano=lambda: SimpleNamespace(familias=familias),
            executar=executar,
        )
        self.assertEqual(7, resultado["total_recebido"])
        self.assertEqual(2, resultado["total_aprovado"])
        self.assertEqual(2, resultado["excluidos_estatisticos"])
        self.assertEqual(2, resultado["excluidos_geometricos"])
        self.assertEqual(1, resultado["excluidos_padroes"])
        self.assertEqual("Soma", resultado["detalhamento"][0]["filtros"][0]["filtro"])
        self.assertEqual(7, recebidos["combinacoes"].total_combinacoes)
        self.assertIs(familias, recebidos["familias"])
        self.assertEqual(10, recebidos["limite_aprovadas"])

    def test_verifica_referencias_antes_de_buscar_dezenas(self):
        chamadas = []

        def falhar():
            chamadas.append("referencias")
            raise RuntimeError("desatualizadas")

        solicitacao = SolicitacaoScreenerSelecao.criar(
            id_alvo=9, quantidade_maxima_jogos=10,
            valor_unitario_centavos=500,
        )
        with self.assertRaises(RuntimeError):
            aplicar_screener_selecao(
                solicitacao, verificar_referencias=falhar,
                carregar_dezenas=lambda _id: chamadas.append("dezenas") or (),
            )
        self.assertEqual(["referencias"], chamadas)

    def test_volume_superior_a_dez_mil_e_processado_por_iterador(self):
        chamadas = []
        solicitacao = SolicitacaoScreenerSelecao.criar(
            id_alvo=9, quantidade_maxima_jogos=10,
            valor_unitario_centavos=500,
        )
        def executar(combinacoes, _familias, *, limite_aprovadas):
            chamadas.append((combinacoes.total_combinacoes, limite_aprovadas))
            return SimpleNamespace(
                total_inicial=1, total_aprovado=1, total_excluido=0,
                familias=(), combinacoes_aprovadas=((1, 2, 3, 4, 5, 6),),
            )

        resultado = aplicar_screener_selecao(
            solicitacao,
            verificar_referencias=lambda: {
                "atualizado": True, "quantidade_resultados": 3069,
            },
            carregar_dezenas=lambda _id: tuple(range(1, 20)),
            montar_plano=lambda: SimpleNamespace(familias=(object(),)),
            executar=executar,
        )
        self.assertEqual([(27_132, 10)], chamadas)
        self.assertEqual(27_132, resultado["total_universo"])


if __name__ == "__main__":
    unittest.main()

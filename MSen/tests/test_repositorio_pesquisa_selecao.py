from decimal import Decimal
from inspect import getsource
import unittest

from msen.database.pesquisa_selecao_repository import (
    AvaliacaoDezenaPesquisaEntrada,
    ErroRepositorioPesquisaSelecao,
    RepositorioPesquisaSelecao,
    _quantidade_combinacoes,
    _validar_avaliacoes,
)
from msen.services import ConfiguracaoSelecaoDezenas


class _CursorUsoFinal:
    def __init__(self, possui_saida, atual=None):
        self.possui_saida = possui_saida
        self.atual = atual
        self.consulta = ""

    def execute(self, consulta, _parametros): self.consulta = consulta
    def fetchall(self): return ()
    def fetchone(self):
        if "SELECT EXISTS" in self.consulta:
            return (self.possui_saida,)
        return self.atual


def avaliacao_sem_base(dezena: int) -> AvaliacaoDezenaPesquisaEntrada:
    return AvaliacaoDezenaPesquisaEntrada(
        dezena=dezena,
        estado_avaliacao="SEM_BASE",
        ultima_ocorrencia=None,
        quantidade_intervalos=0,
        media_intervalos=None,
        desvio_padrao=None,
        centro_original=None,
        centro_ajustado=None,
        limite_inferior_exato=None,
        limite_superior_exato=None,
        limite_inferior=None,
        limite_superior=None,
        distancia_normalizada=None,
        distancia_absoluta=None,
        posicao_ranking=None,
        aprovada=False,
        retornada=False,
    )


class RepositorioPesquisaSelecaoTest(unittest.TestCase):
    def test_estudo_nao_bloqueia_e_saida_final_protege_fatores(self) -> None:
        original = ConfiguracaoSelecaoDezenas(
            nome="ignorado", fator_k=Decimal("0.4"), fator_j=Decimal("0")
        )
        RepositorioPesquisaSelecao._impedir_alteracao_configuracao_finalizada(
            _CursorUsoFinal(False), 3, original
        )
        cursor = _CursorUsoFinal(
            True, (original.fator_k, original.fator_j, original.assinatura_sha256)
        )
        RepositorioPesquisaSelecao._impedir_alteracao_configuracao_finalizada(
            cursor, 3, ConfiguracaoSelecaoDezenas(
                nome="ignorado", fator_k=Decimal("0.4"), fator_j=Decimal("0"),
                observacao="Observação ainda editável",
            )
        )
        with self.assertRaises(ErroRepositorioPesquisaSelecao) as contexto:
            RepositorioPesquisaSelecao._impedir_alteracao_configuracao_finalizada(
                _CursorUsoFinal(
                    True,
                    (original.fator_k, original.fator_j, original.assinatura_sha256),
                ),
                3,
                ConfiguracaoSelecaoDezenas(
                    nome="ignorado", fator_k=Decimal("0.5"), fator_j=Decimal("0")
                ),
            )
        self.assertEqual("CONFIGURACAO_EM_USO", contexto.exception.codigo)

    def test_exclusao_remove_estudos_antes_da_configuracao(self) -> None:
        fonte = getsource(RepositorioPesquisaSelecao.excluir_configuracao)
        self.assertLess(
            fonte.index("DELETE FROM execucoes_pesquisa_selecao"),
            fonte.index("DELETE FROM configuracoes_pesquisa_selecao"),
        )

    def test_exige_exatamente_uma_avaliacao_para_cada_dezena(self) -> None:
        avaliacoes = tuple(avaliacao_sem_base(dezena) for dezena in range(1, 61))
        self.assertEqual(_validar_avaliacoes(avaliacoes), avaliacoes)

        with self.assertRaisesRegex(ValueError, "exatamente"):
            _validar_avaliacoes(avaliacoes[:-1])
        with self.assertRaisesRegex(ValueError, "exatamente"):
            _validar_avaliacoes(avaliacoes[:-1] + (avaliacao_sem_base(59),))

    def test_rejeita_dezena_retornada_sem_aprovacao(self) -> None:
        avaliacoes = [avaliacao_sem_base(dezena) for dezena in range(1, 61)]
        original = avaliacoes[9]
        avaliacoes[9] = AvaliacaoDezenaPesquisaEntrada(
            **{
                campo: getattr(original, campo)
                for campo in original.__dataclass_fields__
            } | {"retornada": True}
        )
        with self.assertRaisesRegex(ValueError, "retornada"):
            _validar_avaliacoes(avaliacoes)

    def test_calcula_quantidade_bruta_de_combinacoes(self) -> None:
        esperados = {5: 0, 6: 1, 7: 7, 8: 28, 15: 5005}
        for quantidade, esperado in esperados.items():
            with self.subTest(quantidade=quantidade):
                self.assertEqual(_quantidade_combinacoes(quantidade), esperado)


if __name__ == "__main__":
    unittest.main()

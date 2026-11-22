"""Testes da resolução direta de padrão durante a sincronização."""

import unittest

from msen.padroes import detectar_duas_dezenas_sequenciais
from msen.services.sincronizacao_validacao import _resolver_vinculo
from msen.validacao import DefinicaoCriterio
from msen.validacao import criar_definicao_criterio_diagonal


def definicao_padrao():
    return DefinicaoCriterio(
        "PAD_TESTE", "Teste", "PADRAO",
        detectar_duas_dezenas_sequenciais, "PADRAO", "Regra de teste.",
    )


class SincronizacaoVinculoPadraoTest(unittest.TestCase):
    def setUp(self):
        self.definicao = definicao_padrao()
        self.funcao = self.definicao.funcao_python

    def test_preserva_id_direto_quando_grupo_e_funcao_coincidem(self):
        self.assertEqual(
            (1, 10),
            _resolver_vinculo(self.definicao, 1, 10, {10: (1, self.funcao)}, {}),
        )

    def test_encontra_vinculo_unico_para_cadastro_inicial(self):
        self.assertEqual(
            (1, 10),
            _resolver_vinculo(self.definicao, None, None, {10: (1, self.funcao)}, {}),
        )

    def test_rejeita_vinculo_direto_divergente(self):
        with self.assertRaisesRegex(ValueError, "grupo direto"):
            _resolver_vinculo(self.definicao, 1, 10, {10: (2, self.funcao)}, {})

    def test_rejeita_funcao_ambigua_no_mesmo_grupo(self):
        with self.assertRaisesRegex(ValueError, "padrão inequívoco"):
            _resolver_vinculo(
                self.definicao, 1, None,
                {10: (1, self.funcao), 11: (1, self.funcao)},
                {},
            )

    def test_criterio_numerico_nao_recebe_id_padrao(self):
        numerico = DefinicaoCriterio(
            "EST_TESTE", "Teste", "ESTATISTICA", sum, "INTEIRO", "Regra."
        )
        self.assertEqual((None, None), _resolver_vinculo(numerico, None, None, {}, {}))

    def test_criterio_categorico_pertence_ao_grupo_sem_id_padrao(self):
        categorico = criar_definicao_criterio_diagonal()

        grupos = {4: categorico.funcao_vinculo_python}
        self.assertEqual((4, None), _resolver_vinculo(categorico, 4, None, {}, grupos))
        with self.assertRaisesRegex(ValueError, "não pode possuir padrão individual"):
            _resolver_vinculo(
                categorico, 4, 13,
                {13: (4, categorico.funcao_python)}, grupos,
            )


if __name__ == "__main__":
    unittest.main()

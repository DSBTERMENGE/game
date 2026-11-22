from dataclasses import FrozenInstanceError
import unittest

from msen.services import (
    ContagemClassificacao,
    RelatorioRecalculoClassificacao,
    recalcular_classificacoes_grupo_sequenciais,
)


class RelatorioRecalculoClassificacaoTestCase(unittest.TestCase):
    def test_relatorio_e_contagens_sao_imutaveis(self):
        contagem = ContagemClassificacao(11, "Duas sequenciais", 2)
        relatorio = RelatorioRecalculoClassificacao(
            3, "Sequenciais", 1, 2, (contagem,)
        )
        with self.assertRaises(FrozenInstanceError):
            contagem.quantidade = 3  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            relatorio.resultados_analisados = 3  # type: ignore[misc]

    def test_recalculo_exige_conexao_psycopg(self):
        with self.assertRaises(TypeError):
            recalcular_classificacoes_grupo_sequenciais(object())  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()

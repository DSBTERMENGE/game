"""Testes unitários do contrato do repositório de grupos de padrões."""

import unittest

from msen.database import (
    ErroRepositorioGrupoPadrao,
    GrupoPadraoPersistido,
    RepositorioGruposPadroes,
)
from msen.database.grupos_padroes_repository import (
    _linha_para_grupo,
    _validar_id_grupo,
    _validar_texto_grupo,
)


class RepositorioGruposPadroesTestCase(unittest.TestCase):
    """Confere mapeamento e validações que não precisam de PostgreSQL."""

    def test_mapeia_as_quatro_colunas(self):
        grupo = _linha_para_grupo((1, "PG_001", "Sequenciais", "Descrição"))
        self.assertEqual(
            GrupoPadraoPersistido(1, "Sequenciais", "Descrição"),
            grupo,
        )

    def test_rejeita_quantidade_incorreta_de_colunas(self):
        with self.assertRaises(ValueError):
            _linha_para_grupo((1, 2, 3))

    def test_valida_id_e_textos_antes_do_sql(self):
        self.assertEqual(1, _validar_id_grupo(1))
        self.assertEqual("Nome", _validar_texto_grupo("grupo_nome", " Nome "))
        for identificador in (True, 0, -1, "1"):
            with self.subTest(identificador=identificador), self.assertRaises((TypeError, ValueError)):
                _validar_id_grupo(identificador)
        for texto in ("", "   ", None):
            with self.subTest(texto=texto), self.assertRaises(ValueError):
                _validar_texto_grupo("grupo_nome", texto)  # type: ignore[arg-type]

    def test_repositorio_exige_conexao_psycopg(self):
        with self.assertRaises(TypeError):
            RepositorioGruposPadroes(object())  # type: ignore[arg-type]

    def test_erro_preserva_codigo_funcional(self):
        erro = ErroRepositorioGrupoPadrao(
            "TESTE", "Mensagem segura.", id_grupo=1
        )
        self.assertEqual("TESTE", erro.codigo)
        self.assertEqual(1, erro.id_grupo)
        self.assertEqual("Mensagem segura.", str(erro))


if __name__ == "__main__":
    unittest.main()

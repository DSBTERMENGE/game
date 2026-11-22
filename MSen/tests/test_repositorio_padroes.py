from decimal import Decimal
import unittest

from msen.database import ErroRepositorioPadrao, PadraoPersistido, RepositorioPadroes
from msen.database.padroes_repository import (
    _linha_para_padrao,
    _validar_funcao_detectora,
    _validar_id,
    _validar_texto,
)


class MapeamentoRepositorioPadroesTestCase(unittest.TestCase):
    def test_mapeia_as_treze_colunas_sem_converter_decimais_para_float(self):
        padrao = _linha_para_padrao(
            (
                1,
                "PD_001",
                "Duas",
                "Descrição",
                2,
                Decimal("15.000000"),
                Decimal("0.000000"),
                10,
                "PG_001",
                "Sequenciais",
                3069,
                Decimal("0.065168"),
                "msen.padroes.sequenciais.detectar_duas_dezenas_sequenciais",
            )
        )

        self.assertEqual(
            PadraoPersistido(
                1,
                "Duas",
                "Descrição",
                2,
                Decimal("15.000000"),
                Decimal("0.000000"),
                10,
                "Sequenciais",
                3069,
                Decimal("0.065168"),
                "msen.padroes.sequenciais.detectar_duas_dezenas_sequenciais",
            ),
            padrao,
        )
        self.assertIsInstance(padrao.intervalo_medio, Decimal)
        self.assertIsInstance(padrao.desv_padrao, Decimal)
        self.assertEqual(3069, padrao.total_sorteios)
        self.assertEqual(Decimal("0.065168"), padrao.percentual_ocorrencia)
        self.assertEqual(10, padrao.id_grupo)
        self.assertEqual(
            "msen.padroes.sequenciais.detectar_duas_dezenas_sequenciais",
            padrao.funcao_detectora,
        )

    def test_rejeita_quantidade_incorreta_de_colunas(self):
        with self.assertRaises(ValueError):
            _linha_para_padrao((1, 2, 3))

    def test_valida_textos_antes_do_sql(self):
        self.assertEqual("Nome", _validar_texto("padrao_nome", "  Nome  "))
        for texto in ("", "   ", None):
            with self.subTest(texto=texto):
                with self.assertRaises(ValueError):
                    _validar_texto("padrao_nome", texto)  # type: ignore[arg-type]

    def test_repositorio_exige_conexao_psycopg(self):
        with self.assertRaises(TypeError):
            RepositorioPadroes(object())  # type: ignore[arg-type]

    def test_valida_id_e_funcao_detectora_antes_do_sql(self):
        funcao = "msen.padroes.sequenciais.detectar_duas_dezenas_sequenciais"
        self.assertEqual(7, _validar_id("id_padrao", 7))
        self.assertEqual(funcao, _validar_funcao_detectora(f"  {funcao}  "))
        self.assertIsNone(_validar_funcao_detectora(None))
        for identificador in (True, 0, -1, "1"):
            with self.subTest(identificador=identificador):
                with self.assertRaises((TypeError, ValueError)):
                    _validar_id("id_padrao", identificador)  # type: ignore[arg-type]

    def test_erro_preserva_codigo_funcional_sem_dados_de_conexao(self):
        erro = ErroRepositorioPadrao(
            "TESTE", "Mensagem segura.", id_padrao=1
        )
        self.assertEqual("TESTE", erro.codigo)
        self.assertEqual(1, erro.id_padrao)
        self.assertEqual("Mensagem segura.", str(erro))


if __name__ == "__main__":
    unittest.main()

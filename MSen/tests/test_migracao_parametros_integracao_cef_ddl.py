from pathlib import Path
import unittest


RAIZ = Path(__file__).resolve().parents[2]
MIGRACAO = RAIZ / "database/migrations/044_simplificar_parametros_integracao_cef.sql"
ESQUEMA = RAIZ / "database/schema_postgresql.sql"


class MigracaoParametrosIntegracaoCefDdlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sql = MIGRACAO.read_text(encoding="utf-8")
        cls.esquema = ESQUEMA.read_text(encoding="utf-8")

    def test_cria_registro_unico_e_precos_atuais(self) -> None:
        self.assertIn("CREATE TABLE parametros_integracao_cef", self.sql)
        self.assertIn("CREATE TABLE precos_apostas_integracao_cef_atuais", self.sql)
        self.assertIn("CREATE TABLE parametros_integracao_cef", self.esquema)
        self.assertIn("CREATE TABLE precos_apostas_integracao_cef", self.esquema)

    def test_modo_real_exige_conferencia(self) -> None:
        self.assertIn("CHECK (id_parametros = 1)", self.sql)
        self.assertIn("NOT modo_real_habilitado OR conferida_em IS NOT NULL", self.sql)

    def test_parametros_financeiros_nao_sao_fixados_no_codigo(self) -> None:
        self.assertIn("valor_minimo_compra NUMERIC(12,2)", self.sql)
        self.assertIn("limite_valor_operacao NUMERIC(12,2)", self.sql)
        self.assertIn("limite_valor_diario NUMERIC(12,2)", self.sql)
        self.assertIn("modo_real_habilitado BOOLEAN", self.sql)

    def test_preco_pertence_ao_registro_unico(self) -> None:
        self.assertIn("quantidade_dezenas BETWEEN 6 AND 20", self.sql)
        self.assertIn("valor_aposta > 0", self.sql)
        self.assertIn("ON UPDATE RESTRICT ON DELETE CASCADE", self.sql)

    def test_sequencia_chega_a_migracao_045(self) -> None:
        versoes = sorted(
            int(arquivo.name.split("_", 1)[0])
            for arquivo in MIGRACAO.parent.glob("[0-9][0-9][0-9]_*.sql")
        )
        self.assertEqual(versoes[-1], 52)
        self.assertEqual(len(versoes), len(set(versoes)))


if __name__ == "__main__":
    unittest.main()

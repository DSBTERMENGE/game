from pathlib import Path
import unittest


RAIZ = Path(__file__).resolve().parents[2]
MIGRACAO = RAIZ / "database/migrations/046_conferencia_integracao_cef.sql"
ESQUEMA = RAIZ / "database/schema_postgresql.sql"


class MigracaoConferenciaIntegracaoCefDdlTest(unittest.TestCase):
    def test_cria_fotografia_e_acertos_por_combinacao(self):
        sql = MIGRACAO.read_text(encoding="utf-8")
        esquema = ESQUEMA.read_text(encoding="utf-8")
        for trecho in (
            "CREATE TABLE conferencias_integracao_cef",
            "ADD COLUMN acertos SMALLINT",
            "id_resultado BIGINT NOT NULL",
            "dezenas_selecionadas SMALLINT[]",
        ):
            self.assertIn(trecho, sql)
            self.assertIn(trecho, esquema)


if __name__ == "__main__":
    unittest.main()

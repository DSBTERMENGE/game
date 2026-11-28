from pathlib import Path
import unittest


RAIZ = Path(__file__).resolve().parents[2]
MIGRACAO = RAIZ / "database/migrations/047_fotografia_remessa_real.sql"
ESQUEMA = RAIZ / "database/schema_postgresql.sql"


class MigracaoFotografiaRemessaRealDdlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = MIGRACAO.read_text(encoding="utf-8")
        cls.esquema = ESQUEMA.read_text(encoding="utf-8")

    def test_vincula_fotografia_a_origem_sem_duplicacao(self):
        for trecho in (
            "id_remessa_origem BIGINT",
            "REFERENCES remessas_integracao_cef",
            "uk_remessa_real_origem",
            "UNIQUE (id_lote_jogos, numero_remessa, modo)",
        ):
            self.assertIn(trecho, self.sql)
            self.assertIn(trecho, self.esquema)

    def test_real_exige_origem_e_simulador_nao_aceita_origem(self):
        self.assertIn("modo = 'SIMULADOR' AND id_remessa_origem IS NULL", self.sql)
        self.assertIn("modo = 'REAL' AND id_remessa_origem IS NOT NULL", self.sql)


if __name__ == "__main__":
    unittest.main()

from pathlib import Path
import unittest


RAIZ = Path(__file__).resolve().parents[2]
MIGRACAO = RAIZ / "database/migrations/045_remessas_integracao_cef.sql"
ESQUEMA = RAIZ / "database/schema_postgresql.sql"


class MigracaoRemessasIntegracaoCefDdlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = MIGRACAO.read_text(encoding="utf-8")
        cls.esquema = ESQUEMA.read_text(encoding="utf-8")

    def test_cria_remessas_itens_e_eventos(self):
        for tabela in (
            "remessas_integracao_cef", "itens_remessa_integracao_cef",
            "eventos_remessa_integracao_cef",
        ):
            self.assertIn(f"CREATE TABLE {tabela}", self.sql)
            self.assertIn(f"CREATE TABLE {tabela}", self.esquema)

    def test_vincula_itens_aos_jogos_registrados(self):
        self.assertIn("REFERENCES lotes_jogos_selecao", self.sql)
        self.assertIn("REFERENCES jogos_selecao_dezenas", self.sql)
        self.assertIn("chave_idempotencia", self.sql)
        self.assertIn("parametros_utilizados JSONB", self.sql)

    def test_estados_do_contrato_estao_representados(self):
        for estado in (
            "RASCUNHO", "VALIDADA", "EM_PREENCHIMENTO",
            "PRONTA_PARA_CONFIRMACAO", "CONFIRMADA", "FALHOU", "CANCELADA",
        ):
            self.assertIn(estado, self.sql)


if __name__ == "__main__":
    unittest.main()

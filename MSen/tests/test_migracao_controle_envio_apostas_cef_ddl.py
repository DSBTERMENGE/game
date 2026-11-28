from pathlib import Path
import unittest


RAIZ = Path(__file__).resolve().parents[2]
MIGRACAO = RAIZ / "database/migrations/048_controle_envio_apostas_cef.sql"
ESQUEMA = RAIZ / "database/schema_postgresql.sql"


class MigracaoControleEnvioApostasCefDdlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = MIGRACAO.read_text(encoding="utf-8")
        cls.esquema = ESQUEMA.read_text(encoding="utf-8")

    def test_combinacao_recebe_identificacao_e_data_do_envio(self):
        for trecho in (
            "id_aposta_caixa VARCHAR(160)",
            "data_envio TIMESTAMPTZ",
            "codigo_operacao_caixa VARCHAR(160)",
            "indice_aposta_caixa VARCHAR(40)",
            "uk_jogo_id_aposta_caixa",
            "ix_jogo_pendente_envio_caixa",
        ):
            self.assertIn(trecho, self.sql)
            self.assertIn(trecho, self.esquema)

    def test_identificacao_e_data_definem_confirmacao_sem_flag_redundante(self):
        self.assertIn("id_aposta_caixa IS NULL AND data_envio IS NULL", self.sql)
        self.assertIn("id_aposta_caixa IS NOT NULL", self.sql)
        self.assertIn("data_envio IS NOT NULL", self.sql)
        self.assertNotIn("enviada_cef", self.sql)

    def test_grupo_preserva_operacao_tentativas_erro_e_comprovante(self):
        for trecho in (
            "codigo_operacao_caixa VARCHAR(160)",
            "confirmada_em TIMESTAMPTZ",
            "caminho_comprovante VARCHAR(1000)",
            "hash_comprovante CHAR(64)",
            "quantidade_tentativas INTEGER",
            "ultimo_erro VARCHAR(1000)",
        ):
            self.assertIn(trecho, self.sql)
            self.assertIn(trecho, self.esquema)


if __name__ == "__main__":
    unittest.main()

import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[2]


class MigracaoComprovantesCefDdlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = (RAIZ / "database/migrations/049_comprovantes_apostas_cef.sql").read_text(
            encoding="utf-8"
        )

    def test_vincula_caminho_e_hash_diretamente_as_apostas(self):
        self.assertIn("caminho_comprovante_cef VARCHAR(1000)", self.sql)
        self.assertIn("hash_comprovante_cef CHAR(64)", self.sql)
        self.assertIn("data_envio IS NOT NULL", self.sql)


if __name__ == "__main__":
    unittest.main()

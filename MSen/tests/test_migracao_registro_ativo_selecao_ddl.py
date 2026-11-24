from pathlib import Path
import unittest


class MigracaoRegistroAtivoSelecaoDdlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        caminho = (
            Path(__file__).resolve().parents[2]
            / "database" / "migrations"
            / "041_registro_ativo_selecao_dezenas.sql"
        )
        cls.sql = caminho.read_text(encoding="utf-8")

    def test_garante_um_registro_ativo_por_concurso(self) -> None:
        self.assertIn("ADD COLUMN registro_ativo BOOLEAN", self.sql)
        self.assertIn("PARTITION BY a.numero_concurso_alvo", self.sql)
        self.assertIn("WHERE registro_ativo", self.sql)

    def test_registra_exportacoes_com_vinculo_ao_alvo(self) -> None:
        self.assertIn("CREATE TABLE exportacoes_selecao_combinacoes", self.sql)
        self.assertIn("REFERENCES alvos_pesquisa_selecao", self.sql)
        self.assertIn("assinatura_combinacoes CHAR(64)", self.sql)

    def test_protecao_considera_apenas_uso_final(self) -> None:
        self.assertIn("JOIN lotes_jogos_selecao", self.sql)
        self.assertIn("l.estado = 'CONCLUIDO'", self.sql)
        self.assertIn("JOIN exportacoes_selecao_combinacoes", self.sql)


if __name__ == "__main__":
    unittest.main()

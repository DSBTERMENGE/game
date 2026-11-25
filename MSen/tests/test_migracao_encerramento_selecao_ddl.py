from pathlib import Path
import unittest


class MigracaoEncerramentoSelecaoDdlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        caminho = (
            Path(__file__).resolve().parents[2]
            / "database" / "migrations"
            / "042_encerrar_selecao_com_combinacoes.sql"
        )
        cls.sql = caminho.read_text(encoding="utf-8")

    def test_adiciona_estado_e_data_de_encerramento(self) -> None:
        self.assertIn("ADD COLUMN encerrado BOOLEAN", self.sql)
        self.assertIn("ADD COLUMN encerrado_em TIMESTAMPTZ", self.sql)
        self.assertIn("ck_alvo_encerramento", self.sql)

    def test_encerra_registros_ativos_que_ja_possuem_lote(self) -> None:
        self.assertIn("UPDATE alvos_pesquisa_selecao AS alvo", self.sql)
        self.assertIn("lote.estado = 'CONCLUIDO'", self.sql)

    def test_impede_reabertura_substituicao_e_exclusao(self) -> None:
        self.assertIn("proteger_alvo_selecao_encerrado", self.sql)
        self.assertIn("BEFORE UPDATE OR DELETE", self.sql)
        self.assertIn("NOT NEW.registro_ativo", self.sql)


if __name__ == "__main__":
    unittest.main()

from pathlib import Path


SQL = (
    Path(__file__).resolve().parents[2]
    / "database"
    / "migrations"
    / "050_corrigir_protecao_alvo_selecao_encerrado.sql"
).read_text(encoding="utf-8")


def test_recria_funcao_sem_colunas_removidas() -> None:
    assert "CREATE OR REPLACE FUNCTION proteger_alvo_selecao_encerrado" in SQL
    assert "quantidade_configurada" not in SQL
    assert "limite_nao_atingido" not in SQL


def test_preserva_bloqueio_de_registro_encerrado() -> None:
    assert "OLD.encerrado" in SQL
    assert "NOT NEW.encerrado" in SQL
    assert "NOT NEW.registro_ativo" in SQL
    assert "TG_OP = 'DELETE'" in SQL

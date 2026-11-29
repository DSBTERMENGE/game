from pathlib import Path


SQL = (
    Path(__file__).resolve().parents[2]
    / "database"
    / "migrations"
    / "051_estudos_configuracao_selecao.sql"
).read_text(encoding="utf-8")


def test_cria_historico_unico_por_configuracao_e_concurso() -> None:
    assert "CREATE TABLE estudos_configuracao_selecao" in SQL
    assert "id_configuracao_selecao, numero_concurso_alvo" in SQL
    assert "REFERENCES configuracoes_pesquisa_selecao" in SQL


def test_guarda_resultado_da_selecao_e_do_screener() -> None:
    for campo in (
        "dezenas_selecionadas SMALLINT[]",
        "quantidade_dezenas SMALLINT",
        "quantidade_combinacoes_brutas BIGINT",
        "quantidade_maxima_jogos BIGINT",
        "quantidade_combinacoes_aprovadas BIGINT",
        "screener_executado_em TIMESTAMPTZ",
    ):
        assert campo in SQL


def test_resultado_do_screener_e_opcional_mas_coerente() -> None:
    assert "quantidade_combinacoes_aprovadas IS NULL" in SQL
    assert "screener_executado_em IS NULL" in SQL
    assert "quantidade_combinacoes_aprovadas IS NOT NULL" in SQL
    assert "screener_executado_em IS NOT NULL" in SQL

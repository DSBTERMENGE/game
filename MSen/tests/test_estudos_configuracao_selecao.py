from contextlib import nullcontext
from datetime import datetime, timezone

import pytest

from msen.services.estudos_configuracao_selecao import (
    ErroEstudoConfiguracao,
    listar_estudos_concurso,
    registrar_estudo,
    registrar_resultado_screener,
    validar_estudo_para_ativacao,
)


class Cursor:
    def __init__(self, linha):
        self.linha = linha
        self.consulta = ""
        self.parametros = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, consulta, parametros):
        self.consulta = consulta
        self.parametros = parametros

    def fetchone(self):
        return self.linha

    def fetchall(self):
        return self.linha


class Conexao:
    def __init__(self, linha):
        self.cursor_atual = Cursor(linha)

    def transaction(self):
        return nullcontext()

    def cursor(self):
        return self.cursor_atual


def linha_estudo(aprovadas=None):
    return (
        1, 7, 3092, 3091, [3, 5, 7, 9, 12, 16], 6, 1,
        120 if aprovadas is not None else None, aprovadas,
        120 if aprovadas is not None else None,
        120 - aprovadas if aprovadas is not None else None,
        False if aprovadas is not None else None, None,
    )


def test_registra_estudo_e_reinicia_resultado_anterior() -> None:
    conexao = Conexao(linha_estudo())
    estudo = registrar_estudo(conexao, 7, 3092, 3091, [16, 12, 9, 7, 5, 3])
    assert estudo.dezenas_selecionadas == (3, 5, 7, 9, 12, 16)
    assert "ON CONFLICT" in conexao.cursor_atual.consulta
    assert "quantidade_combinacoes_aprovadas=NULL" in conexao.cursor_atual.consulta
    assert conexao.cursor_atual.parametros[-1] == 1


def test_rejeita_dezenas_repetidas() -> None:
    with pytest.raises(ErroEstudoConfiguracao, match="distintas"):
        registrar_estudo(Conexao(None), 7, 3092, 3091, [3, 3, 7, 9, 12, 16])


def test_registra_resultado_do_screener() -> None:
    conexao = Conexao(linha_estudo(100))
    estudo = registrar_resultado_screener(conexao, 1, 120, 100, 120, 20, False)
    assert estudo.quantidade_combinacoes_aprovadas == 100
    assert estudo.quantidade_combinacoes_excluidas == 20
    assert conexao.cursor_atual.parametros == (120, 100, 120, 20, False, 1)


def test_rejeita_aprovadas_acima_do_limite() -> None:
    with pytest.raises(ErroEstudoConfiguracao, match="Screener"):
        registrar_resultado_screener(Conexao(None), 1, 120, 121, 130, 9, False)


def test_lista_estudos_ordenados_com_indicacao_do_registro_ativo() -> None:
    linhas = [
        (1, 7, "Config: k=0,40; j=0,00", 0.4, 0, 3092, 3091,
         [3, 5, 6, 7, 9, 12], 22, 74613, 120, 100, 500, 400, True, True),
        (2, 8, "Config: k=0,30; j=0,00", 0.3, 0, 3092, 3091,
         [7, 9, 12, 13, 16, 29], 17, 12376, None, None, None, None, None, False),
    ]
    conexao = Conexao(linhas)
    estudos = listar_estudos_concurso(conexao, 3092)
    assert estudos[0].quantidade_combinacoes_aprovadas == 100
    assert estudos[0].registro_ativo is True
    assert "ORDER BY estudo.quantidade_dezenas DESC" in conexao.cursor_atual.consulta


def test_valida_estudo_atual_para_ativacao() -> None:
    conexao = Conexao((7, 3092, 3091))
    assert validar_estudo_para_ativacao(conexao, 31) == 7


def test_permite_ativar_estudo_sem_screener() -> None:
    assert validar_estudo_para_ativacao(Conexao((7, 3092, 3091)), 31) == 7


def test_impede_ativar_estudo_de_concurso_antigo() -> None:
    with pytest.raises(ErroEstudoConfiguracao, match="concurso antigo"):
        validar_estudo_para_ativacao(
            Conexao((7, 3091, 3091)), 31
        )

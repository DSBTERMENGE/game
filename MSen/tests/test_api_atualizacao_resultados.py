from datetime import date

from msen.api import criar_app
from msen.modelos import ResultadoEntrada
from msen.services.diagnostico_resultados_caixa import (
    CAIXA_INDISPONIVEL,
    DESATUALIZADO,
    DIVERGENTE,
    DiagnosticoAtualizacaoResultados,
)
from msen.services.sincronizacao_resultados_caixa import (
    ErroSincronizacaoResultados,
    RelatorioSincronizacaoResultados,
)


def _resultado(numero, dia, dezenas=(1, 2, 3, 4, 5, 6)):
    return ResultadoEntrada.criar(
        data_resultado=date(2026, 1, dia),
        numero_ap=numero,
        resultados=dezenas,
    )


def _diagnostico(estado=DESATUALIZADO):
    return DiagnosticoAtualizacaoResultados(
        estado=estado,
        ultimo_local=_resultado(10, 1),
        ultimo_caixa=None if estado == CAIXA_INDISPONIVEL else _resultado(12, 3),
        proximo_concurso_caixa=13 if estado != CAIXA_INDISPONIVEL else None,
        data_proximo_concurso_caixa=date(2026, 1, 6),
        primeiro_concurso_pendente=11 if estado == DESATUALIZADO else None,
        ultimo_concurso_pendente=12 if estado == DESATUALIZADO else None,
        quantidade_pendente=2 if estado == DESATUALIZADO else 0,
        mensagem="diagnóstico de teste",
    )


def _cliente(**configuracao):
    return criar_app({"TESTING": True, **configuracao}).test_client()


def test_diagnostico_serializa_comparacao_e_intervalo():
    resposta = _cliente(
        DIAGNOSTICAR_ATUALIZACAO_RESULTADOS=lambda: _diagnostico()
    ).get("/api/resultados/atualizacao")
    assert resposta.status_code == 200
    dados = resposta.get_json()["diagnostico"]
    assert dados["estado"] == DESATUALIZADO
    assert dados["ultimo_local"]["numero"] == 10
    assert dados["ultimo_caixa"]["numero"] == 12
    assert dados["quantidade_pendente"] == 2
    assert dados["data_proximo_concurso_caixa"] == "2026-01-06"


def test_diagnostico_divergente_e_exibido_sem_gravar():
    resposta = _cliente(
        DIAGNOSTICAR_ATUALIZACAO_RESULTADOS=lambda: _diagnostico(DIVERGENTE)
    ).get("/api/resultados/atualizacao")
    assert resposta.status_code == 200
    assert resposta.get_json()["diagnostico"]["estado"] == DIVERGENTE


def test_indisponibilidade_da_caixa_retorna_503_com_diagnostico():
    resposta = _cliente(
        DIAGNOSTICAR_ATUALIZACAO_RESULTADOS=lambda: _diagnostico(
            CAIXA_INDISPONIVEL
        )
    ).get("/api/resultados/atualizacao")
    assert resposta.status_code == 503
    assert resposta.get_json()["diagnostico"]["estado"] == CAIXA_INDISPONIVEL


def test_sincronizacao_retorna_relatorio():
    relatorio = RelatorioSincronizacaoResultados(11, 12, 2, (11, 12), False)
    resposta = _cliente(SINCRONIZAR_RESULTADOS_CAIXA=lambda: relatorio).post(
        "/api/resultados/atualizacao"
    )
    assert resposta.status_code == 200
    dados = resposta.get_json()
    assert dados["relatorio"]["quantidade_inserida"] == 2
    assert dados["relatorio"]["concursos_inseridos"] == [11, 12]


def test_sincronizacao_ja_atualizada_e_idempotente():
    relatorio = RelatorioSincronizacaoResultados(None, None, 0, (), True)
    resposta = _cliente(SINCRONIZAR_RESULTADOS_CAIXA=lambda: relatorio).post(
        "/api/resultados/atualizacao"
    )
    assert resposta.status_code == 200
    assert "já estavam atualizados" in resposta.get_json()["mensagem"]


def test_sincronizacao_bloqueada_retorna_conflito():
    def falhar():
        raise ErroSincronizacaoResultados("Os históricos são divergentes.")

    resposta = _cliente(SINCRONIZAR_RESULTADOS_CAIXA=falhar).post(
        "/api/resultados/atualizacao"
    )
    assert resposta.status_code == 409
    assert resposta.get_json()["erro"]["codigo"] == "SINCRONIZACAO_NAO_PERMITIDA"

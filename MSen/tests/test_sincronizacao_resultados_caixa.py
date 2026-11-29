from contextlib import contextmanager
from datetime import date

import pytest

from msen.modelos import ResultadoEntrada
from msen.services.cliente_resultados_caixa import (
    ConcursoCaixa,
    ErroConsultaResultadosCaixa,
)
from msen.services.diagnostico_resultados_caixa import (
    ATUALIZADO,
    DESATUALIZADO,
    DIVERGENTE,
    DiagnosticoAtualizacaoResultados,
)
from msen.services.sincronizacao_resultados_caixa import (
    ErroSincronizacaoResultados,
    baixar_concursos_pendentes,
    sincronizar_resultados_caixa,
)


def _resultado(numero, dia, dezenas=(1, 2, 3, 4, 5, 6)):
    return ResultadoEntrada.criar(
        data_resultado=date(2026, 1, dia),
        numero_ap=numero,
        resultados=dezenas,
    )


def _concurso(numero, dia, dezenas=(1, 2, 3, 4, 5, 6)):
    return ConcursoCaixa(
        resultado=_resultado(numero, dia, dezenas),
        ultimo_concurso=False,
        numero_concurso_anterior=numero - 1,
        numero_proximo_concurso=numero + 1,
        data_proximo_concurso=None,
        indicador_concurso_especial=None,
    )


def _diagnostico(estado=DESATUALIZADO, primeiro=11, ultimo=13):
    local = _resultado(10, 1)
    return DiagnosticoAtualizacaoResultados(
        estado=estado,
        ultimo_local=local,
        ultimo_caixa=_resultado(ultimo, 4),
        proximo_concurso_caixa=ultimo + 1,
        data_proximo_concurso_caixa=None,
        primeiro_concurso_pendente=primeiro if estado == DESATUALIZADO else None,
        ultimo_concurso_pendente=ultimo if estado == DESATUALIZADO else None,
        quantidade_pendente=(ultimo - primeiro + 1) if estado == DESATUALIZADO else 0,
        mensagem="teste",
    )


class FonteFalsa:
    def __init__(self, concursos):
        self.concursos = concursos
        self.solicitados = []

    def obter_concurso(self, numero):
        self.solicitados.append(numero)
        valor = self.concursos[numero]
        if isinstance(valor, Exception):
            raise valor
        return valor


class ConexaoFalsa:
    def __init__(self):
        self.transacoes = 0
        self.confirmadas = 0
        self.revertidas = 0

    @contextmanager
    def transaction(self):
        self.transacoes += 1
        try:
            yield
        except Exception:
            self.revertidas += 1
            raise
        else:
            self.confirmadas += 1


def test_baixa_intervalo_completo_em_ordem():
    fonte = FonteFalsa({11: _concurso(11, 2), 12: _concurso(12, 3), 13: _concurso(13, 4)})
    esperas = []
    baixados = baixar_concursos_pendentes(
        _diagnostico(), fonte, aguardar=esperas.append
    )
    assert fonte.solicitados == [11, 12, 13]
    assert [item.resultado.numero_ap for item in baixados] == [11, 12, 13]
    assert esperas == [0.35, 0.35]


def test_falha_da_caixa_informa_concurso_sem_gravacao_parcial():
    fonte = FonteFalsa({
        11: _concurso(11, 2),
        12: ErroConsultaResultadosCaixa("CAIXA_INDISPONIVEL", "indisponível"),
    })
    with pytest.raises(ErroSincronizacaoResultados, match="concurso 12"):
        baixar_concursos_pendentes(
            _diagnostico(primeiro=11, ultimo=12),
            fonte,
            intervalo_entre_consultas=0,
        )


def test_falha_de_download_ocorre_antes_de_abrir_transacao():
    fonte = FonteFalsa({11: _concurso(11, 2), 12: RuntimeError("rede")})
    conexao = ConexaoFalsa()
    with pytest.raises(RuntimeError, match="rede"):
        sincronizar_resultados_caixa(
            conexao, fonte, diagnostico=_diagnostico(), persistir=lambda *_: None
        )
    assert conexao.transacoes == 0


def test_rejeita_numero_diferente_do_solicitado():
    fonte = FonteFalsa({11: _concurso(12, 2)})
    with pytest.raises(ErroSincronizacaoResultados, match="solicitado o concurso 11"):
        baixar_concursos_pendentes(_diagnostico(primeiro=11, ultimo=11), fonte)


def test_rejeita_data_que_regride():
    fonte = FonteFalsa({11: _concurso(11, 2), 12: _concurso(12, 1)})
    with pytest.raises(ErroSincronizacaoResultados, match="anterior"):
        baixar_concursos_pendentes(_diagnostico(primeiro=11, ultimo=12), fonte)


def test_erro_de_gravacao_reverte_transacao_inteira():
    fonte = FonteFalsa({11: _concurso(11, 2)})
    conexao = ConexaoFalsa()

    def falhar(*_):
        raise RuntimeError("banco")

    with pytest.raises(ErroSincronizacaoResultados, match="nenhum concurso"):
        sincronizar_resultados_caixa(
            conexao,
            fonte,
            diagnostico=_diagnostico(primeiro=11, ultimo=11),
            persistir=falhar,
        )
    assert conexao.revertidas == 1
    assert conexao.confirmadas == 0


def test_sucesso_confirma_uma_unica_transacao_e_relatorio():
    fonte = FonteFalsa({11: _concurso(11, 2), 12: _concurso(12, 3)})
    conexao = ConexaoFalsa()
    recebidos = []

    def gravar(_, concursos):
        recebidos.extend(item.resultado.numero_ap for item in concursos)

    relatorio = sincronizar_resultados_caixa(
        conexao,
        fonte,
        diagnostico=_diagnostico(primeiro=11, ultimo=12),
        persistir=gravar,
    )
    assert recebidos == [11, 12]
    assert conexao.confirmadas == 1
    assert relatorio.quantidade_inserida == 2
    assert relatorio.concursos_inseridos == (11, 12)
    assert not relatorio.ja_estava_atualizado


def test_diagnostico_atualizado_nao_abre_transacao():
    fonte = FonteFalsa({})
    conexao = ConexaoFalsa()
    relatorio = sincronizar_resultados_caixa(
        conexao, fonte, diagnostico=_diagnostico(ATUALIZADO), persistir=lambda *_: None
    )
    assert relatorio.ja_estava_atualizado
    assert conexao.transacoes == 0


def test_diagnostico_divergente_impede_sincronizacao():
    with pytest.raises(ErroSincronizacaoResultados, match="sem divergências"):
        baixar_concursos_pendentes(_diagnostico(DIVERGENTE), FonteFalsa({}))

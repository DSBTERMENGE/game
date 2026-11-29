"""Diagnóstico somente leitura entre o histórico local e a fonte oficial."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol

import psycopg

from msen.modelos import ResultadoEntrada

from .cliente_resultados_caixa import (
    ClienteResultadosCaixa,
    ConcursoCaixa,
    ErroConsultaResultadosCaixa,
)


ATUALIZADO = "ATUALIZADO"
DESATUALIZADO = "DESATUALIZADO"
DIVERGENTE = "DIVERGENTE"
CAIXA_INDISPONIVEL = "CAIXA_INDISPONIVEL"


class FonteUltimoConcursoCaixa(Protocol):
    def obter_ultimo_concurso(self) -> ConcursoCaixa: ...


@dataclass(frozen=True, slots=True)
class DiagnosticoAtualizacaoResultados:
    estado: str
    ultimo_local: ResultadoEntrada | None
    ultimo_caixa: ResultadoEntrada | None
    proximo_concurso_caixa: int | None
    data_proximo_concurso_caixa: date | None
    primeiro_concurso_pendente: int | None
    ultimo_concurso_pendente: int | None
    quantidade_pendente: int
    mensagem: str

    @property
    def atualizado(self) -> bool:
        return self.estado == ATUALIZADO


def _diagnostico(
    estado: str,
    local: ResultadoEntrada | None,
    oficial: ConcursoCaixa | None,
    *,
    primeiro_pendente: int | None = None,
    ultimo_pendente: int | None = None,
    quantidade_pendente: int = 0,
    mensagem: str,
) -> DiagnosticoAtualizacaoResultados:
    return DiagnosticoAtualizacaoResultados(
        estado=estado,
        ultimo_local=local,
        ultimo_caixa=None if oficial is None else oficial.resultado,
        proximo_concurso_caixa=(
            None if oficial is None else oficial.numero_proximo_concurso
        ),
        data_proximo_concurso_caixa=(
            None if oficial is None else oficial.data_proximo_concurso
        ),
        primeiro_concurso_pendente=primeiro_pendente,
        ultimo_concurso_pendente=ultimo_pendente,
        quantidade_pendente=quantidade_pendente,
        mensagem=mensagem,
    )


def comparar_ultimo_resultado(
    ultimo_local: ResultadoEntrada | None,
    ultimo_oficial: ConcursoCaixa,
) -> DiagnosticoAtualizacaoResultados:
    """Compara os dois históricos sem consultar rede ou banco."""
    oficial = ultimo_oficial.resultado
    if ultimo_local is None:
        return _diagnostico(
            DESATUALIZADO,
            None,
            ultimo_oficial,
            primeiro_pendente=1,
            ultimo_pendente=oficial.numero_ap,
            quantidade_pendente=oficial.numero_ap,
            mensagem=(
                "O banco local não possui resultados e precisa ser sincronizado "
                f"até o concurso {oficial.numero_ap}."
            ),
        )

    numero_local = ultimo_local.numero_ap
    numero_oficial = oficial.numero_ap
    if numero_local < numero_oficial:
        primeiro = numero_local + 1
        quantidade = numero_oficial - numero_local
        return _diagnostico(
            DESATUALIZADO,
            ultimo_local,
            ultimo_oficial,
            primeiro_pendente=primeiro,
            ultimo_pendente=numero_oficial,
            quantidade_pendente=quantidade,
            mensagem=(
                f"O banco local está no concurso {numero_local} e a Caixa está no "
                f"concurso {numero_oficial}. Há {quantidade} concurso(s) pendente(s)."
            ),
        )

    if numero_local > numero_oficial:
        return _diagnostico(
            DIVERGENTE,
            ultimo_local,
            ultimo_oficial,
            mensagem=(
                f"O banco local está no concurso {numero_local}, posterior ao último "
                f"concurso {numero_oficial} informado pela Caixa."
            ),
        )

    if (
        ultimo_local.data_resultado != oficial.data_resultado
        or ultimo_local.resultados != oficial.resultados
    ):
        return _diagnostico(
            DIVERGENTE,
            ultimo_local,
            ultimo_oficial,
            mensagem=(
                f"O concurso {numero_local} possui data ou dezenas diferentes entre "
                "o banco local e a Caixa."
            ),
        )

    return _diagnostico(
        ATUALIZADO,
        ultimo_local,
        ultimo_oficial,
        mensagem=(
            f"Os resultados estão atualizados até o concurso {numero_local}, "
            f"de {ultimo_local.data_resultado.strftime('%d/%m/%Y')}."
        ),
    )


def consultar_ultimo_resultado_local(
    conexao: psycopg.Connection,
) -> ResultadoEntrada | None:
    """Obtém somente os campos originais do último concurso local."""
    with conexao.transaction():
        with conexao.cursor() as cursor:
            cursor.execute(
                "SELECT data_resultado,numero_ap,res_01,res_02,res_03,res_04,res_05,res_06 "
                "FROM resultados ORDER BY numero_ap DESC LIMIT 1"
            )
            linha = cursor.fetchone()
    if linha is None:
        return None
    return ResultadoEntrada.criar(
        data_resultado=linha[0], numero_ap=linha[1], resultados=linha[2:8]
    )


def diagnosticar_atualizacao_resultados(
    conexao: psycopg.Connection,
    cliente: FonteUltimoConcursoCaixa | None = None,
) -> DiagnosticoAtualizacaoResultados:
    """Consulta banco e Caixa sem realizar qualquer gravação."""
    local = consultar_ultimo_resultado_local(conexao)
    fonte = cliente or ClienteResultadosCaixa()
    try:
        oficial = fonte.obter_ultimo_concurso()
    except ErroConsultaResultadosCaixa:
        return _diagnostico(
            CAIXA_INDISPONIVEL,
            local,
            None,
            mensagem="Não foi possível consultar os resultados oficiais da Caixa.",
        )
    return comparar_ultimo_resultado(local, oficial)

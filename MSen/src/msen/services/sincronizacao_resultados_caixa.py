"""Sincronização atômica dos resultados oficiais pendentes da Caixa."""

from __future__ import annotations

from dataclasses import dataclass
import logging
import time
from typing import Callable, Protocol, Sequence

import psycopg

from msen.calculos import calcular_frequencias, calcular_resultado
from msen.database import RepositorioFrequencias, RepositorioResultados
from msen.modelos import ResultadoEntrada

from .cliente_resultados_caixa import (
    ClienteResultadosCaixa,
    ConcursoCaixa,
    ErroConsultaResultadosCaixa,
)
from .diagnostico_resultados_caixa import (
    ATUALIZADO,
    DESATUALIZADO,
    DiagnosticoAtualizacaoResultados,
    diagnosticar_atualizacao_resultados,
)
from .perfis_operacionais import atualizar_perfis_operacionais_atuais


LOGGER = logging.getLogger(__name__)


class FonteConcursosCaixa(Protocol):
    def obter_ultimo_concurso(self) -> ConcursoCaixa: ...

    def obter_concurso(self, numero: int) -> ConcursoCaixa: ...


class ErroSincronizacaoResultados(RuntimeError):
    """Impede uma atualização incompleta ou baseada em dados inconsistentes."""


@dataclass(frozen=True, slots=True)
class RelatorioSincronizacaoResultados:
    primeiro_concurso: int | None
    ultimo_concurso: int | None
    quantidade_inserida: int
    concursos_inseridos: tuple[int, ...]
    ja_estava_atualizado: bool


def baixar_concursos_pendentes(
    diagnostico: DiagnosticoAtualizacaoResultados,
    fonte: FonteConcursosCaixa,
    *,
    intervalo_entre_consultas: float = 0.35,
    aguardar: Callable[[float], None] = time.sleep,
) -> tuple[ConcursoCaixa, ...]:
    """Baixa e valida todo o intervalo antes de permitir qualquer escrita."""
    if diagnostico.estado == ATUALIZADO:
        return ()
    if diagnostico.estado != DESATUALIZADO:
        raise ErroSincronizacaoResultados(
            "A sincronização exige um diagnóstico desatualizado sem divergências."
        )

    primeiro = diagnostico.primeiro_concurso_pendente
    ultimo = diagnostico.ultimo_concurso_pendente
    if primeiro is None or ultimo is None or primeiro > ultimo:
        raise ErroSincronizacaoResultados("O intervalo pendente é inválido.")

    baixados: list[ConcursoCaixa] = []
    data_anterior = (
        None if diagnostico.ultimo_local is None else diagnostico.ultimo_local.data_resultado
    )
    for numero in range(primeiro, ultimo + 1):
        try:
            concurso = fonte.obter_concurso(numero)
        except ErroConsultaResultadosCaixa as erro:
            raise ErroSincronizacaoResultados(
                f"A consulta do concurso {numero} falhou. Nenhum concurso foi gravado. "
                "A Caixa pode estar temporariamente indisponível; tente novamente."
            ) from erro
        if concurso.resultado.numero_ap != numero:
            raise ErroSincronizacaoResultados(
                f"A Caixa retornou o concurso {concurso.resultado.numero_ap} "
                f"quando foi solicitado o concurso {numero}."
            )
        if data_anterior is not None and concurso.resultado.data_resultado < data_anterior:
            raise ErroSincronizacaoResultados(
                f"A data do concurso {numero} é anterior à do concurso precedente."
            )
        baixados.append(concurso)
        data_anterior = concurso.resultado.data_resultado
        if numero < ultimo and intervalo_entre_consultas > 0:
            aguardar(intervalo_entre_consultas)
    return tuple(baixados)


def _como_entrada_persistida(item) -> ResultadoEntrada:
    resultado = item.resultado
    return ResultadoEntrada(
        data_resultado=resultado.data_resultado,
        numero_ap=resultado.numero_ap,
        res_01=resultado.res_01,
        res_02=resultado.res_02,
        res_03=resultado.res_03,
        res_04=resultado.res_04,
        res_05=resultado.res_05,
        res_06=resultado.res_06,
    )


def _persistir_e_recalcular(
    conexao: psycopg.Connection,
    concursos: Sequence[ConcursoCaixa],
) -> None:
    with conexao.cursor() as cursor:
        cursor.execute(
            "SELECT atualizado FROM estado_algoritmo_selecao WHERE id_estado = 1"
        )
        linha_estado = cursor.fetchone()
    screener_liberado_antes = bool(linha_estado and linha_estado[0])

    repositorio = RepositorioResultados(conexao)
    for concurso in concursos:
        repositorio.inserir(calcular_resultado(concurso.resultado))

    historico = repositorio.listar(limite=10_000)
    frequencias = calcular_frequencias(
        _como_entrada_persistida(item) for item in historico
    )
    RepositorioFrequencias(conexao).atualizar_todas(frequencias)
    atualizar_perfis_operacionais_atuais(conexao)
    if screener_liberado_antes:
        # A sincronização altera o conjunto histórico e seus perfis, mas não o
        # catálogo, as funções homologadas nem a cobertura do plano já validado.
        with conexao.cursor() as cursor:
            cursor.execute(
                "UPDATE estado_algoritmo_selecao SET atualizado = TRUE, "
                "motivo = 'TODAS_AS_CONDICOES_CONFIRMADAS', "
                "alterado_em = CURRENT_TIMESTAMP WHERE id_estado = 1"
            )


def sincronizar_resultados_caixa(
    conexao: psycopg.Connection,
    cliente: FonteConcursosCaixa | None = None,
    *,
    diagnostico: DiagnosticoAtualizacaoResultados | None = None,
    persistir: Callable[[psycopg.Connection, Sequence[ConcursoCaixa]], None]
    | None = None,
) -> RelatorioSincronizacaoResultados:
    """Baixa tudo primeiro e grava o conjunto inteiro em uma única transação."""
    fonte = cliente or ClienteResultadosCaixa()
    situacao = diagnostico or diagnosticar_atualizacao_resultados(conexao, fonte)
    concursos = baixar_concursos_pendentes(situacao, fonte)
    if not concursos:
        return RelatorioSincronizacaoResultados(None, None, 0, (), True)

    gravar = persistir or _persistir_e_recalcular
    try:
        with conexao.transaction():
            gravar(conexao, concursos)
    except ErroSincronizacaoResultados:
        raise
    except Exception as erro:
        LOGGER.exception("Falha interna ao persistir resultados sincronizados da Caixa")
        raise ErroSincronizacaoResultados(
            "A sincronização falhou e nenhum concurso foi gravado."
        ) from erro

    numeros = tuple(item.resultado.numero_ap for item in concursos)
    return RelatorioSincronizacaoResultados(
        primeiro_concurso=numeros[0],
        ultimo_concurso=numeros[-1],
        quantidade_inserida=len(numeros),
        concursos_inseridos=numeros,
        ja_estava_atualizado=False,
    )

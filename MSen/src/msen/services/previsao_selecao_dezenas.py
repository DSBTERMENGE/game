"""Emissão imutável e conferência posterior das previsões de dezenas."""

from __future__ import annotations

from dataclasses import dataclass

import psycopg

from msen.database.fonte_selecao_dezenas_repository import RepositorioFonteSelecaoDezenas
from msen.database.pesquisa_selecao_repository import (
    AlvoPesquisaEntrada,
    AvaliacaoDezenaPesquisaEntrada,
    ConfiguracaoSelecaoPersistida,
    ErroRepositorioPesquisaSelecao,
    RepositorioPesquisaSelecao,
)
from msen.modelos import ResultadoEntrada

from .carga_historico_frequencia import assinatura_resultados
from .configuracao_selecao_dezenas import ConfiguracaoSelecaoDezenas
from .selecao_dezenas import AvaliacaoSelecaoDezena, selecionar_dezenas_para_alvo


def _converter_avaliacao(
    item: AvaliacaoSelecaoDezena,
) -> AvaliacaoDezenaPesquisaEntrada:
    return AvaliacaoDezenaPesquisaEntrada(
        dezena=item.dezena, estado_avaliacao=item.estado_avaliacao,
        ultima_ocorrencia=item.ultima_ocorrencia,
        quantidade_intervalos=item.quantidade_intervalos,
        media_intervalos=item.media_intervalos,
        desvio_padrao=item.desvio_padrao,
        centro_original=item.centro_original,
        centro_ajustado=item.centro_ajustado,
        limite_inferior_exato=item.limite_inferior_exato,
        limite_superior_exato=item.limite_superior_exato,
        limite_inferior=item.limite_inferior,
        limite_superior=item.limite_superior,
        distancia_normalizada=item.distancia_normalizada,
        distancia_absoluta=item.distancia_absoluta,
        posicao_ranking=item.posicao_ranking,
        aprovada=item.aprovada, retornada=item.retornada,
    )


def _listar_resultados_ate(
    conexao: psycopg.Connection, concurso_final: int
) -> tuple[ResultadoEntrada, ...]:
    with conexao.transaction():
        with conexao.cursor() as cursor:
            cursor.execute(
                "SELECT data_resultado,numero_ap,res_01,res_02,res_03,res_04,res_05,res_06 "
                "FROM resultados WHERE numero_ap<=%s ORDER BY numero_ap",
                (concurso_final,),
            )
            itens = tuple(ResultadoEntrada.criar(
                data_resultado=linha[0], numero_ap=linha[1], resultados=linha[2:8]
            ) for linha in cursor.fetchall())
    if len(itens) != concurso_final or any(
        item.numero_ap != indice for indice, item in enumerate(itens, start=1)
    ):
        raise ValueError("Os resultados históricos não formam uma sequência completa.")
    return itens


@dataclass(frozen=True, slots=True)
class RelatorioPrevisaoFutura:
    id_execucao_selecao: int
    concurso_corte: int
    concurso_alvo_inicial: int
    concurso_alvo_final: int
    alvos_criados_agora: int
    alvos_ja_existentes: int
    estado: str


@dataclass(frozen=True, slots=True)
class RelatorioConferenciaPrevisoes:
    previsoes_conferidas: int
    execucoes_afetadas: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class RelatorioAtualizacaoPrevisoes:
    conferencia: RelatorioConferenciaPrevisoes
    nova_previsao: RelatorioPrevisaoFutura
    id_alvo_ativo: int
    id_alvo_substituido: int | None


def ativar_previsao_futura(
    conexao: psycopg.Connection, id_execucao_selecao: int
) -> tuple[int, int | None]:
    """Torna a previsão o único registro ativo de seu concurso-alvo."""
    with conexao.transaction():
        with conexao.cursor() as cursor:
            cursor.execute(
                "SELECT id_alvo_selecao,numero_concurso_alvo "
                "FROM alvos_pesquisa_selecao WHERE id_execucao_selecao=%s "
                "ORDER BY numero_concurso_alvo DESC LIMIT 1 FOR UPDATE",
                (id_execucao_selecao,),
            )
            alvo = cursor.fetchone()
            if alvo is None:
                raise ValueError("A previsão não possui um concurso-alvo para ativar.")
            id_alvo, concurso = alvo
            cursor.execute(
                "SELECT id_alvo_selecao,encerrado FROM alvos_pesquisa_selecao "
                "WHERE numero_concurso_alvo=%s AND registro_ativo "
                "AND id_alvo_selecao<>%s FOR UPDATE",
                (concurso, id_alvo),
            )
            anterior = cursor.fetchone()
            if anterior and anterior[1]:
                raise ErroRepositorioPesquisaSelecao(
                    "SELECAO_ENCERRADA",
                    "A seleção ativa deste concurso foi encerrada com combinações registradas e não pode ser substituída.",
                )
            cursor.execute(
                "UPDATE alvos_pesquisa_selecao SET registro_ativo=FALSE,"
                "substituido_em=CURRENT_TIMESTAMP "
                "WHERE numero_concurso_alvo=%s AND registro_ativo "
                "AND id_alvo_selecao<>%s",
                (concurso, id_alvo),
            )
            cursor.execute(
                "UPDATE alvos_pesquisa_selecao SET registro_ativo=TRUE,"
                "substituido_em=NULL WHERE id_alvo_selecao=%s",
                (id_alvo,),
            )
            return id_alvo, anterior[0] if anterior else None


@dataclass(frozen=True, slots=True)
class DetalhePrevisao:
    id_alvo_selecao: int
    numero_concurso_alvo: int
    numero_concurso_corte: int
    situacao: str
    dezenas_retornadas: tuple[int, ...]
    quantidade_aprovada: int
    quantidade_retornada: int
    quantidade_acertos: int | None
    classe_acerto: int | None
    quantidade_combinacoes_brutas: int
    motivo: str | None
    encerrado: bool


def detalhar_previsao(
    conexao: psycopg.Connection, id_execucao_selecao: int
) -> tuple[DetalhePrevisao, ...]:
    with conexao.transaction():
        with conexao.cursor() as cursor:
            cursor.execute(
                "SELECT a.id_alvo_selecao,a.numero_concurso_alvo,"
                "a.numero_concurso_corte,a.situacao,"
                "COALESCE(ARRAY_AGG(d.dezena ORDER BY d.dezena) "
                "FILTER (WHERE d.retornada),ARRAY[]::SMALLINT[]),"
                "a.quantidade_aprovada,a.quantidade_retornada,a.quantidade_acertos,"
                "a.classe_acerto,a.quantidade_combinacoes_brutas,"
                "a.motivo,a.encerrado "
                "FROM alvos_pesquisa_selecao a "
                "JOIN execucoes_pesquisa_selecao e "
                "ON e.id_execucao_selecao=a.id_execucao_selecao "
                "LEFT JOIN avaliacoes_dezenas_pesquisa d "
                "ON d.id_alvo_selecao=a.id_alvo_selecao "
                "WHERE a.id_execucao_selecao=%s "
                "AND e.tipo_execucao='PREVISAO_FUTURA' "
                "GROUP BY a.id_alvo_selecao ORDER BY a.numero_concurso_alvo",
                (id_execucao_selecao,),
            )
            return tuple(DetalhePrevisao(
                id_alvo_selecao=linha[0], numero_concurso_alvo=linha[1],
                numero_concurso_corte=linha[2], situacao=linha[3],
                dezenas_retornadas=tuple(linha[4]), quantidade_aprovada=linha[5],
                quantidade_retornada=linha[6], quantidade_acertos=linha[7],
                classe_acerto=linha[8], quantidade_combinacoes_brutas=linha[9],
                motivo=linha[10], encerrado=linha[11],
            ) for linha in cursor.fetchall())


def emitir_previsao_futura(
    conexao: psycopg.Connection,
    configuracao: ConfiguracaoSelecaoDezenas,
    configuracao_persistida: ConfiguracaoSelecaoPersistida | None = None,
) -> RelatorioPrevisaoFutura:
    """Congela o horizonte posterior ao último resultado conhecido."""
    if not isinstance(conexao, psycopg.Connection):
        raise TypeError("conexao deve ser Psycopg Connection.")
    with conexao.transaction():
        with conexao.cursor() as cursor:
            cursor.execute("SELECT MAX(numero_ap) FROM resultados")
            corte = cursor.fetchone()[0]
    if corte is None:
        raise ValueError("Não existem resultados para originar uma previsão.")

    origem = _listar_resultados_ate(conexao, corte)
    assinatura = assinatura_resultados(origem)
    inicio = corte + 1
    final = inicio
    repositorio = RepositorioPesquisaSelecao(conexao)
    fonte = RepositorioFonteSelecaoDezenas(conexao)
    config_persistida = configuracao_persistida or repositorio.criar_ou_buscar_configuracao(configuracao)
    execucao = repositorio.criar_ou_buscar_execucao(
        config_persistida,
        tipo_execucao="PREVISAO_FUTURA",
        assinatura_resultados=assinatura,
        concurso_corte_origem=corte,
        concurso_alvo_inicial=inicio,
        concurso_alvo_final=final,
    )
    existentes = repositorio.alvos_ja_persistidos(execucao.id_execucao_selecao)
    estado = repositorio.iniciar_ou_retomar_execucao(execucao.id_execucao_selecao)
    if estado == "CONCLUIDA":
        return RelatorioPrevisaoFutura(
            execucao.id_execucao_selecao, corte, inicio, final, 0, len(existentes), estado
        )

    estatisticas = fonte.carregar_estatisticas_corte(corte)
    criados = 0
    try:
        alvo = inicio
        if alvo not in existentes:
            selecao = selecionar_dezenas_para_alvo(
                estatisticas,
                configuracao,
                numero_concurso_alvo=alvo,
                numero_concurso_corte=corte,
            )
            repositorio.salvar_alvo(
                execucao.id_execucao_selecao,
                AlvoPesquisaEntrada(
                    numero_concurso_alvo=alvo,
                    numero_concurso_corte=corte,
                    id_resultado=None,
                    situacao="PENDENTE" if selecao.avaliavel else "NAO_AVALIAVEL",
                    quantidade_acertos=None,
                    motivo=selecao.motivo,
                ),
                tuple(_converter_avaliacao(item) for item in selecao.avaliacoes),
            )
            criados = 1
        repositorio.concluir_execucao(execucao.id_execucao_selecao)
    except Exception as erro:
        repositorio.registrar_falha(
            execucao.id_execucao_selecao,
            getattr(erro, "codigo", "FALHA_PREVISAO"),
            str(erro),
        )
        raise
    return RelatorioPrevisaoFutura(
        execucao.id_execucao_selecao,
        corte,
        inicio,
        final,
        criados,
        len(existentes),
        repositorio.estado_execucao(execucao.id_execucao_selecao),
    )


def conferir_previsoes_pendentes(
    conexao: psycopg.Connection,
) -> RelatorioConferenciaPrevisoes:
    """Confere previsões congeladas; não recalcula suas dezenas ou faixas."""
    afetadas: set[int] = set()
    conferidas = 0
    while True:
        with conexao.transaction():
            with conexao.cursor() as cursor:
                cursor.execute(
                    "WITH candidato AS ("
                    "SELECT a.id_alvo_selecao FROM alvos_pesquisa_selecao a "
                    "JOIN execucoes_pesquisa_selecao e "
                    "ON e.id_execucao_selecao=a.id_execucao_selecao "
                    "JOIN resultados r ON r.numero_ap=a.numero_concurso_alvo "
                    "WHERE e.tipo_execucao='PREVISAO_FUTURA' "
                    "AND a.situacao='PENDENTE' "
                    "ORDER BY a.numero_concurso_alvo LIMIT 1 "
                    "FOR UPDATE OF a SKIP LOCKED) "
                    "SELECT a.id_alvo_selecao,a.id_execucao_selecao,r.id_resultado,"
                    "ARRAY[r.res_01,r.res_02,r.res_03,r.res_04,r.res_05,r.res_06],"
                    "COALESCE(ARRAY_AGG(d.dezena ORDER BY d.dezena) "
                    "FILTER (WHERE d.retornada),ARRAY[]::SMALLINT[]) "
                    "FROM alvos_pesquisa_selecao a "
                    "JOIN candidato c ON c.id_alvo_selecao=a.id_alvo_selecao "
                    "JOIN execucoes_pesquisa_selecao e "
                    "ON e.id_execucao_selecao=a.id_execucao_selecao "
                    "JOIN resultados r ON r.numero_ap=a.numero_concurso_alvo "
                    "LEFT JOIN avaliacoes_dezenas_pesquisa d "
                    "ON d.id_alvo_selecao=a.id_alvo_selecao "
                    "WHERE e.tipo_execucao='PREVISAO_FUTURA' "
                    "AND a.situacao='PENDENTE' "
                    "GROUP BY a.id_alvo_selecao,e.id_execucao_selecao,r.id_resultado"
                )
                linha = cursor.fetchone()
                if linha is None:
                    break
                acertos = len(set(linha[3]) & set(linha[4]))
                cursor.execute(
                    "UPDATE alvos_pesquisa_selecao SET situacao='AVALIADO',"
                    "id_resultado=%s,quantidade_acertos=%s,classe_acerto=%s,"
                    "conferido_em=CURRENT_TIMESTAMP "
                    "WHERE id_alvo_selecao=%s AND situacao='PENDENTE'",
                    (linha[2], acertos, acertos, linha[0]),
                )
                if cursor.rowcount == 1:
                    conferidas += 1
                    afetadas.add(linha[1])
    return RelatorioConferenciaPrevisoes(conferidas, tuple(sorted(afetadas)))


def atualizar_previsoes_futuras(
    conexao: psycopg.Connection,
    configuracao: ConfiguracaoSelecaoDezenas,
    configuracao_persistida: ConfiguracaoSelecaoPersistida | None = None,
) -> RelatorioAtualizacaoPrevisoes:
    conferencia = conferir_previsoes_pendentes(conexao)
    nova = emitir_previsao_futura(conexao, configuracao, configuracao_persistida)
    ativo, substituido = ativar_previsao_futura(conexao, nova.id_execucao_selecao)
    return RelatorioAtualizacaoPrevisoes(conferencia, nova, ativo, substituido)


def listar_previsoes_configuracao(
    conexao: psycopg.Connection, id_configuracao_selecao: int
) -> tuple[DetalhePrevisao, ...]:
    """Lista previsões já registradas para preencher a tabela da página."""
    if type(id_configuracao_selecao) is not int or id_configuracao_selecao <= 0:
        raise ValueError("id_configuracao_selecao deve ser inteiro positivo.")
    with conexao.transaction():
        with conexao.cursor() as cursor:
            cursor.execute(
                "SELECT id_execucao_selecao FROM execucoes_pesquisa_selecao "
                "WHERE id_configuracao_selecao=%s AND tipo_execucao='PREVISAO_FUTURA' "
                "AND estado='CONCLUIDA' AND EXISTS ("
                "SELECT 1 FROM alvos_pesquisa_selecao a "
                "WHERE a.id_execucao_selecao=execucoes_pesquisa_selecao.id_execucao_selecao "
                "AND a.registro_ativo) ORDER BY concurso_alvo_inicial DESC",
                (id_configuracao_selecao,),
            )
            execucoes = tuple(linha[0] for linha in cursor.fetchall())
    return tuple(
        detalhe
        for id_execucao in execucoes
        for detalhe in detalhar_previsao(conexao, id_execucao)
    )

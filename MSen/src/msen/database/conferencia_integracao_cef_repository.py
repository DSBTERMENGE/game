"""Persistência da conferência pós-resultado da Integração CEF."""

import psycopg

from msen.services.conferencia_integracao_cef import (
    ErroConferenciaIntegracaoCef,
    calcular_acertos,
)


class RepositorioConferenciaIntegracaoCef:
    def __init__(self, conexao: psycopg.Connection) -> None:
        self._conexao = conexao

    @staticmethod
    def _resumo(linha):
        return {
            "id_conferencia": linha[0],
            "id_lote_jogos": linha[1],
            "numero_concurso": linha[2],
            "resultado": tuple(linha[3]),
            "dezenas_selecionadas": tuple(linha[4]),
            "acertos_selecao": linha[5],
            "conferida_em": linha[6],
            "totais_acertos": {str(numero): 0 for numero in range(7)},
        }

    def conferir(self, id_lote_jogos: int):
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    existente = self._consultar(cursor, id_lote_jogos)
                    if existente is not None:
                        return existente
                    cursor.execute(
                        "SELECT l.id_lote_jogos,a.numero_concurso_alvo,r.id_resultado,"
                        "ARRAY[r.res_01,r.res_02,r.res_03,r.res_04,r.res_05,r.res_06]::SMALLINT[],"
                        "ARRAY_AGG(d.dezena ORDER BY d.dezena) FILTER (WHERE d.retornada) "
                        "FROM lotes_jogos_selecao l "
                        "JOIN alvos_pesquisa_selecao a ON a.id_alvo_selecao=l.id_alvo_selecao "
                        "JOIN resultados r ON r.numero_ap=a.numero_concurso_alvo "
                        "LEFT JOIN avaliacoes_dezenas_pesquisa d ON d.id_alvo_selecao=a.id_alvo_selecao "
                        "WHERE l.id_lote_jogos=%s AND l.estado='CONCLUIDO' "
                        "GROUP BY l.id_lote_jogos,a.numero_concurso_alvo,r.id_resultado,"
                        "r.res_01,r.res_02,r.res_03,r.res_04,r.res_05,r.res_06",
                        (id_lote_jogos,),
                    )
                    origem = cursor.fetchone()
                    if origem is None:
                        raise ErroConferenciaIntegracaoCef(
                            "RESULTADO_PENDENTE",
                            "O lote não existe, não está encerrado ou ainda não possui resultado oficial.",
                        )
                    selecionadas = tuple(origem[4] or ())
                    if len(selecionadas) < 6:
                        raise ErroConferenciaIntegracaoCef(
                            "SELECAO_INCOMPLETA", "As dezenas selecionadas não puderam ser recuperadas."
                        )
                    cursor.execute(
                        "SELECT i.id_remessa,i.ordem_remessa,j.dezena_1,j.dezena_2,j.dezena_3,"
                        "j.dezena_4,j.dezena_5,j.dezena_6 "
                        "FROM itens_remessa_integracao_cef i "
                        "JOIN remessas_integracao_cef m ON m.id_remessa=i.id_remessa "
                        "JOIN jogos_selecao_dezenas j ON j.id_lote_jogos=i.id_lote_jogos "
                        "AND j.ordem=i.ordem_jogo "
                        "WHERE i.id_lote_jogos=%s AND m.estado='CONFIRMADA' "
                        "ORDER BY i.id_remessa,i.ordem_remessa",
                        (id_lote_jogos,),
                    )
                    itens = cursor.fetchall()
                    if not itens:
                        raise ErroConferenciaIntegracaoCef(
                            "REMESSAS_NAO_CONFIRMADAS",
                            "Não existem combinações confirmadas para conferir.",
                        )
                    acertos_selecao = calcular_acertos(selecionadas, origem[3])
                    cursor.execute(
                        "INSERT INTO conferencias_integracao_cef "
                        "(id_lote_jogos,id_resultado,numero_concurso,resultado,dezenas_selecionadas,acertos_selecao) "
                        "VALUES (%s,%s,%s,%s,%s,%s) RETURNING id_conferencia",
                        (origem[0], origem[2], origem[1], list(origem[3]), list(selecionadas), acertos_selecao),
                    )
                    id_conferencia = cursor.fetchone()[0]
                    for item in itens:
                        acertos = calcular_acertos(item[2:], origem[3])
                        cursor.execute(
                            "UPDATE itens_remessa_integracao_cef SET id_conferencia=%s,acertos=%s,"
                            "conferido_em=CURRENT_TIMESTAMP WHERE id_remessa=%s AND ordem_remessa=%s",
                            (id_conferencia, acertos, item[0], item[1]),
                        )
                    return self._consultar(cursor, id_lote_jogos)
        except psycopg.Error:
            raise ErroConferenciaIntegracaoCef(
                "FALHA_CONFERENCIA", "Não foi possível registrar a conferência."
            ) from None

    def consultar(self, id_lote_jogos: int):
        with self._conexao.cursor() as cursor:
            return self._consultar(cursor, id_lote_jogos)

    def relatorio(self, id_lote_jogos: int, somente_maior_que_tres: bool = False):
        with self._conexao.cursor() as cursor:
            resumo = self._consultar(cursor, id_lote_jogos)
            if resumo is None:
                return None
            cursor.execute(
                "SELECT i.id_remessa,i.ordem_remessa,j.dezena_1,j.dezena_2,j.dezena_3,"
                "j.dezena_4,j.dezena_5,j.dezena_6,i.acertos,i.identificacao_externa "
                "FROM itens_remessa_integracao_cef i "
                "JOIN jogos_selecao_dezenas j ON j.id_lote_jogos=i.id_lote_jogos "
                "AND j.ordem=i.ordem_jogo "
                "WHERE i.id_conferencia=%s AND (%s=FALSE OR i.acertos>3) "
                "ORDER BY i.acertos DESC,i.id_remessa,i.ordem_remessa",
                (resumo["id_conferencia"], somente_maior_que_tres),
            )
            resumo["combinacoes"] = tuple({
                "id_remessa": linha[0],
                "ordem_remessa": linha[1],
                "dezenas": tuple(linha[2:8]),
                "acertos": linha[8],
                "identificacao_externa": linha[9],
            } for linha in cursor.fetchall())
            resumo["filtro"] = "maior_3" if somente_maior_que_tres else "todos"
            return resumo

    def _consultar(self, cursor, id_lote_jogos: int):
        cursor.execute(
            "SELECT id_conferencia,id_lote_jogos,numero_concurso,resultado,"
            "dezenas_selecionadas,acertos_selecao,conferida_em "
            "FROM conferencias_integracao_cef WHERE id_lote_jogos=%s",
            (id_lote_jogos,),
        )
        linha = cursor.fetchone()
        if linha is None:
            return None
        resumo = self._resumo(linha)
        cursor.execute(
            "SELECT acertos,COUNT(*) FROM itens_remessa_integracao_cef "
            "WHERE id_conferencia=%s GROUP BY acertos ORDER BY acertos",
            (resumo["id_conferencia"],),
        )
        for acertos, quantidade in cursor.fetchall():
            resumo["totais_acertos"][str(acertos)] = quantidade
        return resumo


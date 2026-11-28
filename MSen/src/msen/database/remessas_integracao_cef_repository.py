"""Persistência de remessas da Integração CEF em modo simulador."""

import json

import psycopg

from msen.services.remessas_integracao_cef import (
    ErroRemessaIntegracaoCef,
    chave_fotografia_real,
    planejar_remessas_simuladas,
    proximo_estado_simulador,
    validar_confirmacoes_apostas_caixa,
    validar_origem_fotografia_real,
)
from msen.services.adaptador_playwright_cef import CargaRemessaPortalCef


class RepositorioRemessasIntegracaoCef:
    def __init__(self, conexao: psycopg.Connection) -> None:
        self._conexao = conexao

    @staticmethod
    def _serializar(linha):
        return {
            "id_remessa": linha[0], "id_lote_jogos": linha[1],
            "numero_remessa": linha[2], "modo": linha[3], "estado": linha[4],
            "quantidade_combinacoes": linha[5], "custo_previsto": linha[6],
            "criada_em": linha[7], "atualizada_em": linha[8],
            "id_remessa_origem": linha[9] if len(linha) > 9 else None,
        }

    def listar(self, id_lote_jogos: int):
        with self._conexao.cursor() as cursor:
            cursor.execute(
                "SELECT id_remessa,id_lote_jogos,numero_remessa,modo,estado,"
                "quantidade_combinacoes,custo_previsto,criada_em,atualizada_em,id_remessa_origem "
                "FROM remessas_integracao_cef WHERE id_lote_jogos=%s "
                "ORDER BY numero_remessa,modo DESC",
                (id_lote_jogos,),
            )
            return tuple(self._serializar(linha) for linha in cursor.fetchall())

    def listar_lotes_elegiveis(self):
        with self._conexao.cursor() as cursor:
            cursor.execute(
                "SELECT l.id_lote_jogos,a.numero_concurso_alvo,l.quantidade_combinacoes,"
                "l.concluido_em,COUNT(r.id_remessa) "
                "FROM lotes_jogos_selecao l JOIN alvos_pesquisa_selecao a "
                "ON a.id_alvo_selecao=l.id_alvo_selecao "
                "LEFT JOIN remessas_integracao_cef r ON r.id_lote_jogos=l.id_lote_jogos "
                "WHERE l.estado='CONCLUIDO' AND a.registro_ativo AND a.encerrado "
                "GROUP BY l.id_lote_jogos,a.numero_concurso_alvo,l.quantidade_combinacoes,l.concluido_em "
                "ORDER BY a.numero_concurso_alvo DESC,l.id_lote_jogos DESC"
            )
            return tuple({
                "id_lote_jogos": linha[0], "numero_concurso_alvo": linha[1],
                "quantidade_combinacoes": linha[2], "concluido_em": linha[3],
                "quantidade_remessas": linha[4],
            } for linha in cursor.fetchall())

    def consultar_lote_elegivel(self, id_lote_jogos: int):
        with self._conexao.cursor() as cursor:
            cursor.execute(
                "SELECT l.id_lote_jogos,a.numero_concurso_alvo,l.quantidade_combinacoes,"
                "l.concluido_em FROM lotes_jogos_selecao l "
                "JOIN alvos_pesquisa_selecao a ON a.id_alvo_selecao=l.id_alvo_selecao "
                "WHERE l.id_lote_jogos=%s AND l.estado='CONCLUIDO' "
                "AND a.registro_ativo AND a.encerrado",
                (id_lote_jogos,),
            )
            linha = cursor.fetchone()
            if linha is None:
                raise ErroRemessaIntegracaoCef(
                    "LOTE_NAO_ELEGIVEL",
                    "O lote informado não está encerrado e disponível para integração.",
                )
            return {
                "id_lote_jogos": linha[0],
                "numero_concurso_alvo": linha[1],
                "quantidade_combinacoes": linha[2],
                "concluido_em": linha[3],
            }

    def listar_combinacoes_pendentes(self, id_lote_jogos: int):
        with self._conexao.cursor() as cursor:
            cursor.execute(
                "SELECT ordem,dezena_1,dezena_2,dezena_3,dezena_4,dezena_5,dezena_6 "
                "FROM jogos_selecao_dezenas WHERE id_lote_jogos=%s AND data_envio IS NULL "
                "ORDER BY ordem",
                (id_lote_jogos,),
            )
            return tuple({
                "ordem_jogo": linha[0], "dezenas": tuple(linha[1:7]),
            } for linha in cursor.fetchall())

    def consultar_resumo_pre_envio(self, id_lote_jogos: int):
        with self._conexao.cursor() as cursor:
            cursor.execute(
                "SELECT a.numero_concurso_alvo,COUNT(j.ordem),"
                "COUNT(j.ordem) FILTER (WHERE j.data_envio IS NULL),"
                "COUNT(j.ordem) FILTER (WHERE j.data_envio IS NOT NULL) "
                "FROM lotes_jogos_selecao l "
                "JOIN alvos_pesquisa_selecao a ON a.id_alvo_selecao=l.id_alvo_selecao "
                "LEFT JOIN jogos_selecao_dezenas j ON j.id_lote_jogos=l.id_lote_jogos "
                "WHERE l.id_lote_jogos=%s AND l.estado='CONCLUIDO' "
                "AND a.registro_ativo AND a.encerrado GROUP BY a.numero_concurso_alvo",
                (id_lote_jogos,),
            )
            linha = cursor.fetchone()
            if linha is None:
                raise ErroRemessaIntegracaoCef(
                    "LOTE_NAO_ELEGIVEL", "As combinações não estão registradas e encerradas para envio."
                )
            return {
                "numero_concurso_alvo": linha[0],
                "quantidade_total": linha[1],
                "quantidade_pendente": linha[2],
                "quantidade_enviada": linha[3],
            }

    def registrar_confirmacao_apostas(
        self, id_lote_jogos: int, confirmacoes, codigo_operacao: str, data_envio,
        caminho_comprovante=None, hash_comprovante=None,
    ):
        codigo, instante, itens = validar_confirmacoes_apostas_caixa(
            confirmacoes, codigo_operacao, data_envio
        )
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    for item in itens:
                        cursor.execute(
                            "UPDATE jogos_selecao_dezenas SET id_aposta_caixa=%s,data_envio=%s,"
                            "codigo_operacao_caixa=%s,indice_aposta_caixa=%s,"
                            "caminho_comprovante_cef=%s,hash_comprovante_cef=%s "
                            "WHERE id_lote_jogos=%s AND ordem=%s AND data_envio IS NULL",
                            (
                                item.id_aposta_caixa, instante, codigo,
                                item.indice_aposta_caixa, caminho_comprovante,
                                hash_comprovante, id_lote_jogos, item.ordem_jogo,
                            ),
                        )
                        if cursor.rowcount != 1:
                            raise ErroRemessaIntegracaoCef(
                                "APOSTA_JA_ENVIADA",
                                "Uma das combinações já foi enviada ou não pertence ao lote.",
                            )
            return len(itens)
        except psycopg.Error:
            raise ErroRemessaIntegracaoCef(
                "FALHA_CONFIRMACAO_ENVIO", "Não foi possível registrar a confirmação das apostas."
            ) from None

    def consultar_relatorio_envios(self, id_lote_jogos: int):
        with self._conexao.cursor() as cursor:
            cursor.execute(
                "SELECT a.numero_concurso_alvo,COUNT(j.ordem),"
                "COUNT(j.ordem) FILTER (WHERE j.data_envio IS NOT NULL) "
                "FROM lotes_jogos_selecao l "
                "JOIN alvos_pesquisa_selecao a ON a.id_alvo_selecao=l.id_alvo_selecao "
                "JOIN jogos_selecao_dezenas j ON j.id_lote_jogos=l.id_lote_jogos "
                "WHERE l.id_lote_jogos=%s GROUP BY a.numero_concurso_alvo",
                (id_lote_jogos,),
            )
            resumo = cursor.fetchone()
            if resumo is None:
                raise ErroRemessaIntegracaoCef(
                    "LOTE_NAO_ENCONTRADO", "O lote de combinações não foi encontrado."
                )
            cursor.execute(
                "SELECT codigo_operacao_caixa,MIN(data_envio),COUNT(*),"
                "MIN(caminho_comprovante_cef),MIN(hash_comprovante_cef) "
                "FROM jogos_selecao_dezenas WHERE id_lote_jogos=%s "
                "AND data_envio IS NOT NULL GROUP BY codigo_operacao_caixa "
                "ORDER BY MIN(data_envio),codigo_operacao_caixa",
                (id_lote_jogos,),
            )
            operacoes = tuple({
                "codigo_operacao": linha[0], "data_envio": linha[1],
                "quantidade_apostas": linha[2], "caminho_comprovante": linha[3],
                "hash_comprovante": linha[4],
            } for linha in cursor.fetchall())
        return {
            "id_lote_jogos": id_lote_jogos, "numero_concurso_alvo": resumo[0],
            "quantidade_total": resumo[1], "quantidade_enviada": resumo[2],
            "quantidade_pendente": resumo[1] - resumo[2], "operacoes": operacoes,
        }

    def carregar_para_adaptador(self, id_remessa: int):
        """Fotografia somente de leitura para o adaptador assistido."""
        with self._conexao.cursor() as cursor:
            cursor.execute(
                "SELECT id_remessa,modo,estado,quantidade_combinacoes,custo_previsto "
                "FROM remessas_integracao_cef WHERE id_remessa=%s",
                (id_remessa,),
            )
            remessa = cursor.fetchone()
            if remessa is None:
                raise ErroRemessaIntegracaoCef(
                    "REMESSA_NAO_ENCONTRADA", "A remessa não existe."
                )
            cursor.execute(
                "SELECT j.dezena_1,j.dezena_2,j.dezena_3,j.dezena_4,j.dezena_5,j.dezena_6 "
                "FROM itens_remessa_integracao_cef i "
                "JOIN jogos_selecao_dezenas j ON j.id_lote_jogos=i.id_lote_jogos "
                "AND j.ordem=i.ordem_jogo WHERE i.id_remessa=%s "
                "ORDER BY i.ordem_remessa",
                (id_remessa,),
            )
            combinacoes = tuple(tuple(linha) for linha in cursor.fetchall())
        return CargaRemessaPortalCef(
            id_remessa=remessa[0], modo=remessa[1], estado=remessa[2],
            quantidade_combinacoes=remessa[3], custo_previsto=remessa[4],
            combinacoes=combinacoes,
        )

    def criar_fotografia_real(self, id_remessa_origem: int, parametros):
        """Copia uma simulação confirmada sem iniciar navegador ou preenchimento."""
        if not parametros.modo_real_habilitado or parametros.conferida_em is None:
            raise ErroRemessaIntegracaoCef(
                "MODO_REAL_NAO_HABILITADO",
                "Confira os parâmetros e habilite explicitamente o modo real.",
            )
        preco_seis = next(
            (item.valor_aposta for item in parametros.precos if item.quantidade_dezenas == 6),
            None,
        )
        if preco_seis is None:
            raise ErroRemessaIntegracaoCef(
                "PRECO_SEIS_AUSENTE", "Informe o preço atual do jogo de seis dezenas."
            )
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "SELECT id_remessa,id_lote_jogos,numero_remessa,modo,estado,"
                        "quantidade_combinacoes,custo_previsto FROM remessas_integracao_cef "
                        "WHERE id_remessa=%s FOR UPDATE",
                        (id_remessa_origem,),
                    )
                    origem = cursor.fetchone()
                    if origem is None:
                        raise ErroRemessaIntegracaoCef(
                            "REMESSA_NAO_ENCONTRADA", "A remessa de origem não existe."
                        )
                    validar_origem_fotografia_real(origem[3], origem[4])
                    cursor.execute(
                        "SELECT id_remessa,id_lote_jogos,numero_remessa,modo,estado,"
                        "quantidade_combinacoes,custo_previsto,criada_em,atualizada_em,"
                        "id_remessa_origem FROM remessas_integracao_cef "
                        "WHERE id_remessa_origem=%s",
                        (id_remessa_origem,),
                    )
                    existente = cursor.fetchone()
                    if existente is not None:
                        return self._serializar(existente)
                    quantidade = origem[5]
                    custo = preco_seis * quantidade
                    if quantidade > parametros.maximo_jogos_remessa:
                        raise ErroRemessaIntegracaoCef(
                            "LIMITE_REMESSA_EXCEDIDO",
                            "A remessa ultrapassa o limite atual de jogos.",
                        )
                    if custo != origem[6]:
                        raise ErroRemessaIntegracaoCef(
                            "CUSTO_DIVERGENTE",
                            "O custo simulado diverge dos parâmetros atuais.",
                        )
                    if parametros.limite_valor_operacao is not None and custo > parametros.limite_valor_operacao:
                        raise ErroRemessaIntegracaoCef(
                            "LIMITE_OPERACAO_EXCEDIDO", "O custo supera o limite por operação."
                        )
                    if parametros.limite_valor_diario is not None and custo > parametros.limite_valor_diario:
                        raise ErroRemessaIntegracaoCef(
                            "LIMITE_DIARIO_EXCEDIDO", "O custo supera o limite diário configurado."
                        )
                    fotografia = json.dumps({
                        "preco_jogo_seis": str(preco_seis),
                        "maximo_jogos_remessa": parametros.maximo_jogos_remessa,
                        "fonte": parametros.fonte,
                        "conferida_em": parametros.conferida_em.isoformat(),
                        "id_remessa_origem": id_remessa_origem,
                    })
                    cursor.execute(
                        "INSERT INTO remessas_integracao_cef "
                        "(id_lote_jogos,numero_remessa,chave_idempotencia,modo,estado,"
                        "quantidade_combinacoes,custo_previsto,parametros_utilizados,"
                        "id_remessa_origem) VALUES (%s,%s,%s,'REAL','VALIDADA',%s,%s,%s::jsonb,%s) "
                        "RETURNING id_remessa",
                        (origem[1], origem[2], chave_fotografia_real(id_remessa_origem),
                         quantidade, custo, fotografia, id_remessa_origem),
                    )
                    id_real = cursor.fetchone()[0]
                    cursor.execute(
                        "INSERT INTO itens_remessa_integracao_cef "
                        "(id_remessa,ordem_remessa,id_lote_jogos,ordem_jogo) "
                        "SELECT %s,ordem_remessa,id_lote_jogos,ordem_jogo "
                        "FROM itens_remessa_integracao_cef WHERE id_remessa=%s "
                        "ORDER BY ordem_remessa",
                        (id_real, id_remessa_origem),
                    )
                    cursor.execute(
                        "INSERT INTO eventos_remessa_integracao_cef (id_remessa,estado,mensagem) "
                        "VALUES (%s,'VALIDADA','Fotografia real criada de simulação confirmada; portal não iniciado.')",
                        (id_real,),
                    )
                    return self._consultar_remessa(cursor, id_real)
        except psycopg.Error:
            raise ErroRemessaIntegracaoCef(
                "FALHA_FOTOGRAFIA_REAL", "Não foi possível criar a fotografia real."
            ) from None

    def iniciar_preenchimento_real(self, id_remessa: int):
        return self._alterar_estado_real(
            id_remessa, "VALIDADA", "EM_PREENCHIMENTO",
            "Execução assistida iniciada; confirmação final permanece humana.",
        )

    def concluir_preenchimento_real(self, id_remessa: int):
        resultado = self._alterar_estado_real(
            id_remessa, "EM_PREENCHIMENTO", "PRONTA_PARA_CONFIRMACAO",
            "Carrinho preenchido e conferido; Salvar carrinho não foi acionado.",
        )
        with self._conexao.transaction():
            with self._conexao.cursor() as cursor:
                cursor.execute(
                    "UPDATE itens_remessa_integracao_cef SET estado='PREENCHIDO' "
                    "WHERE id_remessa=%s AND estado='PENDENTE'", (id_remessa,)
                )
        return resultado

    def falhar_preenchimento_real(self, id_remessa: int, mensagem: str):
        texto = (mensagem or "Falha na execução assistida.")[:450]
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "UPDATE remessas_integracao_cef SET estado='FALHOU',"
                        "atualizada_em=CURRENT_TIMESTAMP WHERE id_remessa=%s "
                        "AND modo='REAL' AND estado='EM_PREENCHIMENTO' RETURNING id_remessa",
                        (id_remessa,),
                    )
                    if cursor.fetchone() is not None:
                        cursor.execute(
                            "INSERT INTO eventos_remessa_integracao_cef "
                            "(id_remessa,estado,mensagem) VALUES (%s,'FALHOU',%s)",
                            (id_remessa, texto),
                        )
        except psycopg.Error:
            return None
        return None

    def _alterar_estado_real(self, id_remessa, estado_atual, novo_estado, mensagem):
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "UPDATE remessas_integracao_cef SET estado=%s,"
                        "atualizada_em=CURRENT_TIMESTAMP WHERE id_remessa=%s "
                        "AND modo='REAL' AND estado=%s RETURNING id_remessa",
                        (novo_estado, id_remessa, estado_atual),
                    )
                    if cursor.fetchone() is None:
                        raise ErroRemessaIntegracaoCef(
                            "REMESSA_REAL_NAO_ELEGIVEL",
                            f"A remessa real deve estar em {estado_atual}.",
                        )
                    cursor.execute(
                        "INSERT INTO eventos_remessa_integracao_cef "
                        "(id_remessa,estado,mensagem) VALUES (%s,%s,%s)",
                        (id_remessa, novo_estado, mensagem),
                    )
                    return self._consultar_remessa(cursor, id_remessa)
        except psycopg.Error:
            raise ErroRemessaIntegracaoCef(
                "FALHA_ESTADO_REAL", "Não foi possível atualizar a remessa real."
            ) from None

    def preparar_simulacao(self, id_lote_jogos: int, parametros):
        preco_seis = next(
            (item.valor_aposta for item in parametros.precos if item.quantidade_dezenas == 6), None
        )
        if preco_seis is None:
            raise ErroRemessaIntegracaoCef(
                "PRECO_SEIS_AUSENTE", "Informe o preço atual do jogo de seis dezenas."
            )
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "SELECT l.quantidade_combinacoes,l.estado,a.registro_ativo,a.encerrado,"
                        "(SELECT COUNT(*) FROM jogos_selecao_dezenas j "
                        " WHERE j.id_lote_jogos=l.id_lote_jogos) "
                        "FROM lotes_jogos_selecao l JOIN alvos_pesquisa_selecao a "
                        "ON a.id_alvo_selecao=l.id_alvo_selecao "
                        "WHERE l.id_lote_jogos=%s FOR UPDATE OF l",
                        (id_lote_jogos,),
                    )
                    lote = cursor.fetchone()
                    if lote is None:
                        raise ErroRemessaIntegracaoCef("LOTE_NAO_ENCONTRADO", "O lote não existe.")
                    if lote[1] != "CONCLUIDO" or not lote[2] or not lote[3]:
                        raise ErroRemessaIntegracaoCef(
                            "LOTE_NAO_ELEGIVEL", "Somente uma seleção ativa e encerrada pode gerar remessas."
                        )
                    if lote[0] != lote[4]:
                        raise ErroRemessaIntegracaoCef(
                            "LOTE_INCONSISTENTE", "A quantidade registrada diverge dos jogos armazenados."
                        )
                    existentes = self.listar(id_lote_jogos)
                    if existentes:
                        return existentes
                    planos = planejar_remessas_simuladas(
                        id_lote_jogos, lote[0], parametros.maximo_jogos_remessa, preco_seis
                    )
                    fotografia = json.dumps({
                        "preco_jogo_seis": str(preco_seis),
                        "maximo_jogos_remessa": parametros.maximo_jogos_remessa,
                        "fonte": parametros.fonte,
                        "conferida_em": None if parametros.conferida_em is None else parametros.conferida_em.isoformat(),
                    })
                    for plano in planos:
                        cursor.execute(
                            "INSERT INTO remessas_integracao_cef "
                            "(id_lote_jogos,numero_remessa,chave_idempotencia,quantidade_combinacoes,"
                            "custo_previsto,parametros_utilizados) VALUES (%s,%s,%s,%s,%s,%s::jsonb) "
                            "RETURNING id_remessa",
                            (id_lote_jogos, plano.numero_remessa, plano.chave_idempotencia,
                             plano.quantidade_combinacoes, plano.custo_previsto, fotografia),
                        )
                        id_remessa = cursor.fetchone()[0]
                        cursor.execute(
                            "INSERT INTO itens_remessa_integracao_cef "
                            "(id_remessa,ordem_remessa,id_lote_jogos,ordem_jogo) "
                            "SELECT %s,ROW_NUMBER() OVER (ORDER BY ordem),id_lote_jogos,ordem "
                            "FROM jogos_selecao_dezenas WHERE id_lote_jogos=%s "
                            "AND ordem BETWEEN %s AND %s ORDER BY ordem",
                            (id_remessa, id_lote_jogos, plano.ordem_inicial, plano.ordem_final),
                        )
                        cursor.execute(
                            "INSERT INTO eventos_remessa_integracao_cef (id_remessa,estado,mensagem) "
                            "VALUES (%s,'RASCUNHO','Remessa preparada no simulador.')",
                            (id_remessa,),
                        )
            return self.listar(id_lote_jogos)
        except psycopg.Error:
            raise ErroRemessaIntegracaoCef(
                "FALHA_PREPARACAO", "Não foi possível preparar as remessas simuladas."
            ) from None

    def avancar_simulacao(self, id_remessa: int):
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "SELECT estado,modo FROM remessas_integracao_cef "
                        "WHERE id_remessa=%s FOR UPDATE", (id_remessa,),
                    )
                    linha = cursor.fetchone()
                    if linha is None:
                        raise ErroRemessaIntegracaoCef("REMESSA_NAO_ENCONTRADA", "A remessa não existe.")
                    if linha[1] != "SIMULADOR":
                        raise ErroRemessaIntegracaoCef("MODO_INVALIDO", "A operação aceita apenas o simulador.")
                    novo = proximo_estado_simulador(linha[0])
                    cursor.execute(
                        "UPDATE remessas_integracao_cef SET estado=%s,atualizada_em=CURRENT_TIMESTAMP "
                        "WHERE id_remessa=%s", (novo, id_remessa),
                    )
                    if novo == "PRONTA_PARA_CONFIRMACAO":
                        cursor.execute(
                            "UPDATE itens_remessa_integracao_cef SET estado='PREENCHIDO' "
                            "WHERE id_remessa=%s", (id_remessa,),
                        )
                    cursor.execute(
                        "INSERT INTO eventos_remessa_integracao_cef (id_remessa,estado,mensagem) "
                        "VALUES (%s,%s,%s)",
                        (id_remessa, novo, f"Simulação avançou para {novo}."),
                    )
                    cursor.execute(
                        "SELECT id_remessa,id_lote_jogos,numero_remessa,modo,estado,"
                        "quantidade_combinacoes,custo_previsto,criada_em,atualizada_em,id_remessa_origem "
                        "FROM remessas_integracao_cef WHERE id_remessa=%s", (id_remessa,),
                    )
                    return self._serializar(cursor.fetchone())
        except psycopg.Error:
            raise ErroRemessaIntegracaoCef(
                "FALHA_SIMULACAO", "Não foi possível avançar a simulação."
            ) from None

    def executar_preenchimento_simulado(self, id_remessa: int):
        """Executa o fluxo automático somente até aguardar confirmação humana."""
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "SELECT estado,modo FROM remessas_integracao_cef "
                        "WHERE id_remessa=%s FOR UPDATE", (id_remessa,),
                    )
                    linha = cursor.fetchone()
                    if linha is None:
                        raise ErroRemessaIntegracaoCef("REMESSA_NAO_ENCONTRADA", "A remessa não existe.")
                    if linha[1] != "SIMULADOR":
                        raise ErroRemessaIntegracaoCef("MODO_INVALIDO", "A operação aceita apenas o simulador.")
                    if linha[0] == "PRONTA_PARA_CONFIRMACAO":
                        return self._consultar_remessa(cursor, id_remessa)
                    if linha[0] not in {"RASCUNHO", "VALIDADA", "EM_PREENCHIMENTO"}:
                        raise ErroRemessaIntegracaoCef(
                            "TRANSICAO_INVALIDA", "A remessa não pode ser preenchida neste estado."
                        )
                    estados = ("VALIDADA", "EM_PREENCHIMENTO", "PRONTA_PARA_CONFIRMACAO")
                    inicio = estados.index(linha[0]) + 1 if linha[0] in estados else 0
                    for estado in estados[inicio:]:
                        cursor.execute(
                            "UPDATE remessas_integracao_cef SET estado=%s,"
                            "atualizada_em=CURRENT_TIMESTAMP WHERE id_remessa=%s",
                            (estado, id_remessa),
                        )
                        cursor.execute(
                            "INSERT INTO eventos_remessa_integracao_cef (id_remessa,estado,mensagem) "
                            "VALUES (%s,%s,%s)",
                            (id_remessa, estado, f"Executor local avançou para {estado}."),
                        )
                    cursor.execute(
                        "UPDATE itens_remessa_integracao_cef SET estado='PREENCHIDO' "
                        "WHERE id_remessa=%s AND estado='PENDENTE'", (id_remessa,),
                    )
                    return self._consultar_remessa(cursor, id_remessa)
        except psycopg.Error:
            raise ErroRemessaIntegracaoCef(
                "FALHA_SIMULACAO", "Não foi possível executar o preenchimento simulado."
            ) from None

    def confirmar_simulacao(self, id_remessa: int):
        """Confirma explicitamente uma remessa já preenchida no simulador."""
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "SELECT estado,modo FROM remessas_integracao_cef "
                        "WHERE id_remessa=%s FOR UPDATE", (id_remessa,),
                    )
                    linha = cursor.fetchone()
                    if linha is None:
                        raise ErroRemessaIntegracaoCef("REMESSA_NAO_ENCONTRADA", "A remessa não existe.")
                    if linha != ("PRONTA_PARA_CONFIRMACAO", "SIMULADOR"):
                        raise ErroRemessaIntegracaoCef(
                            "CONFIRMACAO_INVALIDA",
                            "Somente uma remessa simulada pronta pode ser confirmada.",
                        )
                    cursor.execute(
                        "UPDATE remessas_integracao_cef SET estado='CONFIRMADA',"
                        "atualizada_em=CURRENT_TIMESTAMP WHERE id_remessa=%s", (id_remessa,),
                    )
                    cursor.execute(
                        "INSERT INTO eventos_remessa_integracao_cef (id_remessa,estado,mensagem) "
                        "VALUES (%s,'CONFIRMADA','Confirmação explícita realizada no simulador.')",
                        (id_remessa,),
                    )
                    return self._consultar_remessa(cursor, id_remessa)
        except psycopg.Error:
            raise ErroRemessaIntegracaoCef(
                "FALHA_CONFIRMACAO", "Não foi possível confirmar a remessa simulada."
            ) from None

    def _consultar_remessa(self, cursor, id_remessa: int):
        cursor.execute(
            "SELECT id_remessa,id_lote_jogos,numero_remessa,modo,estado,"
            "quantidade_combinacoes,custo_previsto,criada_em,atualizada_em,id_remessa_origem "
            "FROM remessas_integracao_cef WHERE id_remessa=%s", (id_remessa,),
        )
        return self._serializar(cursor.fetchone())

"""Persistência dos estudos usados para comparar configurações de dezenas."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import comb


class ErroEstudoConfiguracao(ValueError):
    def __init__(self, codigo: str, mensagem: str) -> None:
        super().__init__(mensagem)
        self.codigo = codigo


@dataclass(frozen=True)
class EstudoConfiguracao:
    id_estudo_configuracao: int
    id_configuracao_selecao: int
    numero_concurso_alvo: int
    numero_concurso_corte: int
    dezenas_selecionadas: tuple[int, ...]
    quantidade_dezenas: int
    quantidade_combinacoes_brutas: int
    quantidade_maxima_jogos: int | None
    quantidade_combinacoes_aprovadas: int | None
    quantidade_combinacoes_examinadas: int | None
    quantidade_combinacoes_excluidas: int | None
    screener_interrompido_limite: bool | None
    screener_executado_em: datetime | None


@dataclass(frozen=True)
class ResumoEstudoConfiguracao:
    id_estudo_configuracao: int
    id_configuracao_selecao: int
    nome_configuracao: str
    fator_k: float
    fator_j: float
    numero_concurso_alvo: int
    numero_concurso_corte: int
    dezenas_selecionadas: tuple[int, ...]
    quantidade_dezenas: int
    quantidade_combinacoes_brutas: int
    quantidade_maxima_jogos: int | None
    quantidade_combinacoes_aprovadas: int | None
    quantidade_combinacoes_examinadas: int | None
    quantidade_combinacoes_excluidas: int | None
    screener_interrompido_limite: bool | None
    registro_ativo: bool


def _dezenas_validas(dezenas) -> tuple[int, ...]:
    try:
        normalizadas = tuple(sorted(int(item) for item in dezenas))
    except (TypeError, ValueError) as erro:
        raise ErroEstudoConfiguracao(
            "DEZENAS_INVALIDAS", "As dezenas do estudo são inválidas."
        ) from erro
    if not 6 <= len(normalizadas) <= 60:
        raise ErroEstudoConfiguracao(
            "DEZENAS_INVALIDAS", "O estudo deve possuir entre 6 e 60 dezenas."
        )
    if len(set(normalizadas)) != len(normalizadas) or any(
        item < 1 or item > 60 for item in normalizadas
    ):
        raise ErroEstudoConfiguracao(
            "DEZENAS_INVALIDAS", "As dezenas devem ser distintas e ficar entre 1 e 60."
        )
    return normalizadas


def _converter(linha) -> EstudoConfiguracao:
    return EstudoConfiguracao(
        id_estudo_configuracao=linha[0],
        id_configuracao_selecao=linha[1],
        numero_concurso_alvo=linha[2],
        numero_concurso_corte=linha[3],
        dezenas_selecionadas=tuple(linha[4]),
        quantidade_dezenas=linha[5],
        quantidade_combinacoes_brutas=linha[6],
        quantidade_maxima_jogos=linha[7],
        quantidade_combinacoes_aprovadas=linha[8],
        quantidade_combinacoes_examinadas=linha[9],
        quantidade_combinacoes_excluidas=linha[10],
        screener_interrompido_limite=linha[11],
        screener_executado_em=linha[12],
    )


_CAMPOS = (
    "id_estudo_configuracao,id_configuracao_selecao,numero_concurso_alvo,"
    "numero_concurso_corte,dezenas_selecionadas,quantidade_dezenas,"
    "quantidade_combinacoes_brutas,quantidade_maxima_jogos,"
    "quantidade_combinacoes_aprovadas,quantidade_combinacoes_examinadas,"
    "quantidade_combinacoes_excluidas,screener_interrompido_limite,"
    "screener_executado_em"
)


def registrar_estudo(
    conexao,
    id_configuracao_selecao: int,
    numero_concurso_alvo: int,
    numero_concurso_corte: int,
    dezenas,
) -> EstudoConfiguracao:
    if not isinstance(id_configuracao_selecao, int) or id_configuracao_selecao < 1:
        raise ErroEstudoConfiguracao("CONFIGURACAO_INVALIDA", "Configuração inválida.")
    if (
        not isinstance(numero_concurso_alvo, int)
        or not isinstance(numero_concurso_corte, int)
        or numero_concurso_corte < 1
        or numero_concurso_alvo != numero_concurso_corte + 1
    ):
        raise ErroEstudoConfiguracao(
            "CONCURSO_INVALIDO", "O concurso-alvo do estudo é inválido."
        )
    dezenas_validas = _dezenas_validas(dezenas)
    quantidade_bruta = comb(len(dezenas_validas), 6)
    with conexao.transaction():
        with conexao.cursor() as cursor:
            cursor.execute(
                "INSERT INTO estudos_configuracao_selecao ("
                "id_configuracao_selecao,numero_concurso_alvo,numero_concurso_corte,"
                "dezenas_selecionadas,quantidade_dezenas,quantidade_combinacoes_brutas) "
                "VALUES (%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT (id_configuracao_selecao,numero_concurso_alvo) DO UPDATE SET "
                "numero_concurso_corte=EXCLUDED.numero_concurso_corte,"
                "dezenas_selecionadas=EXCLUDED.dezenas_selecionadas,"
                "quantidade_dezenas=EXCLUDED.quantidade_dezenas,"
                "quantidade_combinacoes_brutas=EXCLUDED.quantidade_combinacoes_brutas,"
                "quantidade_maxima_jogos=NULL,quantidade_combinacoes_aprovadas=NULL,"
                "quantidade_combinacoes_examinadas=NULL,"
                "quantidade_combinacoes_excluidas=NULL,"
                "screener_interrompido_limite=NULL,"
                "screener_executado_em=NULL,atualizado_em=CURRENT_TIMESTAMP "
                f"RETURNING {_CAMPOS}",
                (
                    id_configuracao_selecao,
                    numero_concurso_alvo,
                    numero_concurso_corte,
                    list(dezenas_validas),
                    len(dezenas_validas),
                    quantidade_bruta,
                ),
            )
            return _converter(cursor.fetchone())


def registrar_resultado_screener(
    conexao,
    id_estudo_configuracao: int,
    quantidade_maxima_jogos: int,
    quantidade_combinacoes_aprovadas: int,
    quantidade_combinacoes_examinadas: int,
    quantidade_combinacoes_excluidas: int,
    screener_interrompido_limite: bool,
) -> EstudoConfiguracao:
    if not isinstance(id_estudo_configuracao, int) or id_estudo_configuracao < 1:
        raise ErroEstudoConfiguracao("ESTUDO_INVALIDO", "Estudo inválido.")
    if not isinstance(quantidade_maxima_jogos, int) or quantidade_maxima_jogos < 1:
        raise ErroEstudoConfiguracao("LIMITE_INVALIDO", "Limite de jogos inválido.")
    if (
        not isinstance(quantidade_combinacoes_aprovadas, int)
        or quantidade_combinacoes_aprovadas < 0
        or quantidade_combinacoes_aprovadas > quantidade_maxima_jogos
    ):
        raise ErroEstudoConfiguracao(
            "RESULTADO_INVALIDO", "Quantidade aprovada pelo Screener é inválida."
        )
    if (
        not isinstance(quantidade_combinacoes_examinadas, int)
        or not isinstance(quantidade_combinacoes_excluidas, int)
        or quantidade_combinacoes_examinadas < 0
        or quantidade_combinacoes_excluidas < 0
        or quantidade_combinacoes_examinadas
        != quantidade_combinacoes_excluidas + quantidade_combinacoes_aprovadas
        or type(screener_interrompido_limite) is not bool
    ):
        raise ErroEstudoConfiguracao(
            "RESULTADO_INVALIDO", "Métricas do Screener são inválidas."
        )
    with conexao.transaction():
        with conexao.cursor() as cursor:
            cursor.execute(
                "UPDATE estudos_configuracao_selecao SET quantidade_maxima_jogos=%s,"
                "quantidade_combinacoes_aprovadas=%s,"
                "quantidade_combinacoes_examinadas=%s,"
                "quantidade_combinacoes_excluidas=%s,"
                "screener_interrompido_limite=%s,"
                "screener_executado_em=CURRENT_TIMESTAMP,"
                "atualizado_em=CURRENT_TIMESTAMP WHERE id_estudo_configuracao=%s "
                f"RETURNING {_CAMPOS}",
                (
                    quantidade_maxima_jogos,
                    quantidade_combinacoes_aprovadas,
                    quantidade_combinacoes_examinadas,
                    quantidade_combinacoes_excluidas,
                    screener_interrompido_limite,
                    id_estudo_configuracao,
                ),
            )
            linha = cursor.fetchone()
            if linha is None:
                raise ErroEstudoConfiguracao(
                    "ESTUDO_NAO_ENCONTRADO", "O estudo não foi encontrado."
                )
            return _converter(linha)


def listar_estudos_concurso(
    conexao, numero_concurso_alvo: int
) -> tuple[ResumoEstudoConfiguracao, ...]:
    if not isinstance(numero_concurso_alvo, int) or numero_concurso_alvo < 1:
        raise ErroEstudoConfiguracao("CONCURSO_INVALIDO", "Concurso-alvo inválido.")
    with conexao.transaction():
        with conexao.cursor() as cursor:
            cursor.execute(
                "SELECT estudo.id_estudo_configuracao,estudo.id_configuracao_selecao,"
                "config.nome,config.fator_k,config.fator_j,estudo.numero_concurso_alvo,"
                "estudo.numero_concurso_corte,estudo.dezenas_selecionadas,"
                "estudo.quantidade_dezenas,estudo.quantidade_combinacoes_brutas,"
                "estudo.quantidade_maxima_jogos,estudo.quantidade_combinacoes_aprovadas,"
                "estudo.quantidade_combinacoes_examinadas,"
                "estudo.quantidade_combinacoes_excluidas,"
                "estudo.screener_interrompido_limite,"
                "EXISTS (SELECT 1 FROM execucoes_pesquisa_selecao execucao "
                "JOIN alvos_pesquisa_selecao alvo "
                "ON alvo.id_execucao_selecao=execucao.id_execucao_selecao "
                "WHERE execucao.id_configuracao_selecao=estudo.id_configuracao_selecao "
                "AND alvo.numero_concurso_alvo=estudo.numero_concurso_alvo "
                "AND alvo.registro_ativo) "
                "FROM estudos_configuracao_selecao estudo "
                "JOIN configuracoes_pesquisa_selecao config "
                "ON config.id_configuracao_selecao=estudo.id_configuracao_selecao "
                "WHERE estudo.numero_concurso_alvo=%s "
                "ORDER BY estudo.quantidade_dezenas DESC,"
                "CASE WHEN estudo.quantidade_combinacoes_examinadas > 0 "
                "THEN estudo.quantidade_combinacoes_excluidas::numeric "
                "/ estudo.quantidade_combinacoes_examinadas END DESC NULLS LAST,config.nome",
                (numero_concurso_alvo,),
            )
            return tuple(
                ResumoEstudoConfiguracao(
                    id_estudo_configuracao=linha[0], id_configuracao_selecao=linha[1],
                    nome_configuracao=linha[2], fator_k=float(linha[3]),
                    fator_j=float(linha[4]), numero_concurso_alvo=linha[5],
                    numero_concurso_corte=linha[6], dezenas_selecionadas=tuple(linha[7]),
                    quantidade_dezenas=linha[8], quantidade_combinacoes_brutas=linha[9],
                    quantidade_maxima_jogos=linha[10],
                    quantidade_combinacoes_aprovadas=linha[11],
                    quantidade_combinacoes_examinadas=linha[12],
                    quantidade_combinacoes_excluidas=linha[13],
                    screener_interrompido_limite=linha[14], registro_ativo=linha[15],
                )
                for linha in cursor.fetchall()
            )


def validar_estudo_para_ativacao(conexao, id_estudo_configuracao: int) -> int:
    """Valida no servidor a origem e devolve a configuração a ser ativada."""
    if not isinstance(id_estudo_configuracao, int) or id_estudo_configuracao < 1:
        raise ErroEstudoConfiguracao("ESTUDO_INVALIDO", "Estudo inválido.")
    with conexao.transaction():
        with conexao.cursor() as cursor:
            cursor.execute(
                "SELECT estudo.id_configuracao_selecao,estudo.numero_concurso_alvo,"
                "(SELECT MAX(numero_ap) FROM resultados) "
                "FROM estudos_configuracao_selecao estudo "
                "WHERE estudo.id_estudo_configuracao=%s FOR UPDATE",
                (id_estudo_configuracao,),
            )
            linha = cursor.fetchone()
            if linha is None:
                raise ErroEstudoConfiguracao(
                    "ESTUDO_NAO_ENCONTRADO", "O estudo selecionado não foi encontrado."
                )
            id_configuracao, concurso_alvo, ultimo_concurso = linha
            if ultimo_concurso is None or concurso_alvo != ultimo_concurso + 1:
                raise ErroEstudoConfiguracao(
                    "ESTUDO_DESATUALIZADO",
                    "O estudo pertence a um concurso antigo. Atualize os resultados e gere um novo estudo.",
                )
            return id_configuracao

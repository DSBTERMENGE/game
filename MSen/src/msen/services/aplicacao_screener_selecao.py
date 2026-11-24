"""Aplica o motor comum às dezenas registradas para um concurso-alvo."""

from collections.abc import Callable

from msen.config import carregar_configuracao_banco
from msen.database import abrir_conexao
from msen.screener import executar_funil_extensivel

from .referencias_screener_selecao import verificar_referencias_atualizadas
from .solicitacao_screener_selecao import SolicitacaoScreenerSelecao
from .entradas_motor_screener import adaptar_selecao_dezenas


def carregar_dezenas_alvo_no_banco(id_alvo: int) -> tuple[int, ...]:
    """Lê somente as dezenas marcadas como retornadas para o alvo."""
    with abrir_conexao(carregar_configuracao_banco()) as conexao:
        with conexao.cursor() as cursor:
            cursor.execute(
                "SELECT dezena FROM avaliacoes_dezenas_pesquisa "
                "WHERE id_alvo_selecao=%s AND retornada ORDER BY posicao_ranking",
                (id_alvo,),
            )
            return tuple(linha[0] for linha in cursor.fetchall())

def aplicar_screener_selecao(
    solicitacao: SolicitacaoScreenerSelecao,
    *,
    verificar_referencias: Callable[[], dict[str, object]] = verificar_referencias_atualizadas,
    carregar_dezenas: Callable[[int], tuple[int, ...]] = carregar_dezenas_alvo_no_banco,
    montar_plano: Callable[[], object] | None = None,
    executar: Callable[..., object] = executar_funil_extensivel,
    adaptar_combinacoes: Callable[..., object] = adaptar_selecao_dezenas,
) -> dict[str, object]:
    """Aplica à seleção o mesmo plano usado pelo Teste e pela Aplicação."""
    if not isinstance(solicitacao, SolicitacaoScreenerSelecao):
        raise TypeError("A aplicação exige SolicitacaoScreenerSelecao.")
    verificar_referencias()
    dezenas = carregar_dezenas(solicitacao.id_alvo)
    return aplicar_screener_estudo(
        dezenas,
        solicitacao.quantidade_maxima_jogos,
        verificar_referencias=lambda: {},
        montar_plano=montar_plano,
        executar=executar,
        adaptar_combinacoes=adaptar_combinacoes,
    )


def aplicar_screener_estudo(
    dezenas: tuple[int, ...],
    quantidade_maxima_jogos: int,
    *,
    verificar_referencias: Callable[[], dict[str, object]] = verificar_referencias_atualizadas,
    montar_plano: Callable[[], object] | None = None,
    executar: Callable[..., object] = executar_funil_extensivel,
    adaptar_combinacoes: Callable[..., object] = adaptar_selecao_dezenas,
) -> dict[str, object]:
    """Executa o Screener sobre um estudo ainda não registrado."""
    if type(quantidade_maxima_jogos) is not int or not 1 <= quantidade_maxima_jogos <= 50_063_860:
        raise ValueError("quantidade_maxima_jogos deve ficar entre 1 e 50.063.860.")
    if not isinstance(dezenas, tuple):
        dezenas = tuple(dezenas)
    verificar_referencias()
    combinacoes = adaptar_combinacoes(dezenas)
    if montar_plano is None:
        # Importação tardia evita ciclo durante a criação da aplicação Flask.
        from msen.api.screener_extensivel_service import montar_plano_filtros_screener
        montar_plano = montar_plano_filtros_screener
    plano = montar_plano()
    relatorio = executar(
        combinacoes,
        plano.familias,
        limite_aprovadas=quantidade_maxima_jogos,
    )
    interrompido = (
        relatorio.total_inicial < combinacoes.total_combinacoes
        and relatorio.total_aprovado >= quantidade_maxima_jogos
    )
    exclusoes_por_familia = {
        familia.codigo_familia: familia.exclusoes
        for familia in getattr(relatorio, "familias", ())
    }
    detalhamento = tuple({
        "grupo": familia.nome_familia,
        "entrada": familia.entrada,
        "exclusoes": familia.exclusoes,
        "saldo": familia.saldo,
        "filtros": tuple({
            "filtro": filtro.nome_filtro,
            "entrada": filtro.avaliacoes,
            "exclusoes": filtro.exclusoes,
            "saldo": filtro.saldo,
        } for filtro in familia.filtros),
    } for familia in getattr(relatorio, "familias", ()))
    return {
        "total_recebido": relatorio.total_inicial,
        "total_aprovado": relatorio.total_aprovado,
        "total_excluido": relatorio.total_excluido,
        "excluidos_estatisticos": exclusoes_por_familia.get("ESTATISTICA", 0),
        "excluidos_geometricos": exclusoes_por_familia.get("GEOMETRIA", 0),
        "excluidos_padroes": exclusoes_por_familia.get("PADROES", 0),
        "detalhamento": detalhamento,
        "total_universo": combinacoes.total_combinacoes,
        "interrompido_por_limite": interrompido,
        "combinacoes_aprovadas": relatorio.combinacoes_aprovadas,
        "exclusoes": (),
    }

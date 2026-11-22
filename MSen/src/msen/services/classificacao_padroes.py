"""Recálculo transacional das classificações históricas por grupo."""

from dataclasses import dataclass

import psycopg

from msen.database import (
    RepositorioClassificacoesPadrao,
    RepositorioPadroes,
    RepositorioResultados,
)
from msen.padroes import (
    CHAVE_DUAS_SEQUENCIAIS,
    CHAVE_MAIS_DE_TRES_SEQUENCIAIS,
    CHAVE_TRES_SEQUENCIAIS,
    classificar_grupo_dezenas_sequenciais,
)


CHAVES_SEQUENCIAIS = (
    CHAVE_DUAS_SEQUENCIAIS,
    CHAVE_TRES_SEQUENCIAIS,
    CHAVE_MAIS_DE_TRES_SEQUENCIAIS,
)
FUNCOES_POR_CHAVE = {
    CHAVE_DUAS_SEQUENCIAIS: "msen.padroes.sequenciais.detectar_duas_dezenas_sequenciais",
    CHAVE_TRES_SEQUENCIAIS: "msen.padroes.sequenciais.detectar_tres_dezenas_sequenciais",
    CHAVE_MAIS_DE_TRES_SEQUENCIAIS: "msen.padroes.sequenciais.detectar_mais_de_tres_dezenas_sequenciais",
}


class ErroRecalculoClassificacao(RuntimeError):
    """Informa falha funcional segura antes de persistir classificações."""

    def __init__(self, codigo: str, mensagem: str) -> None:
        super().__init__(mensagem)
        self.codigo = codigo


@dataclass(frozen=True, slots=True)
class ContagemClassificacao:
    """Quantidade calculada para um padrão estudado."""

    id_padrao: int
    padrao_nome: str
    quantidade: int


@dataclass(frozen=True, slots=True)
class RelatorioRecalculoClassificacao:
    """Resumo imutável de uma execução completa do classificador piloto."""

    id_grupo: int
    grupo_nome: str
    versao_calculo: int
    resultados_analisados: int
    contagens: tuple[ContagemClassificacao, ...]


def _listar_todos_resultados(
    repositorio: RepositorioResultados,
) -> tuple:
    """Lê todo o histórico em páginas, preservando a ordem de concurso."""

    pagina = 10_000
    deslocamento = 0
    acumulados = []
    while True:
        lote = repositorio.listar(limite=pagina, deslocamento=deslocamento)
        acumulados.extend(lote)
        if len(lote) < pagina:
            return tuple(acumulados)
        deslocamento += pagina


def recalcular_classificacoes_grupo_sequenciais(
    conexao: psycopg.Connection,
    *,
    versao_calculo: int = 1,
) -> RelatorioRecalculoClassificacao:
    """Classifica e persiste todo o histórico do grupo sequencial.

    O grupo e os três padrões são resolvidos pelos códigos estáveis. Toda a
    leitura, classificação e gravação ocorre em uma transação. Uma falha desfaz
    integralmente a execução. Repetir o processo atualiza as mesmas linhas pelo
    par resultado/grupo, permitindo recalcular com outra versão sem duplicar.
    """

    if not isinstance(conexao, psycopg.Connection):
        raise TypeError("O recálculo exige uma conexão Psycopg válida.")
    if isinstance(versao_calculo, bool) or not isinstance(versao_calculo, int):
        raise TypeError("versao_calculo deve ser inteira.")
    if versao_calculo <= 0:
        raise ValueError("versao_calculo deve ser positiva.")

    resultados_repo = RepositorioResultados(conexao)
    padroes_repo = RepositorioPadroes(conexao)
    classificacoes_repo = RepositorioClassificacoesPadrao(conexao)

    with conexao.transaction():
        por_funcao = {
            padrao.funcao_detectora: padrao
            for padrao in padroes_repo.listar()
            if padrao.funcao_detectora in FUNCOES_POR_CHAVE.values()
        }
        padroes = {
            chave: por_funcao.get(funcao)
            for chave, funcao in FUNCOES_POR_CHAVE.items()
        }
        ausentes = tuple(chave for chave, padrao in padroes.items() if padrao is None)
        if ausentes:
            raise ErroRecalculoClassificacao(
                "PADROES_AUSENTES",
                "O grupo sequencial não possui todos os padrões classificáveis.",
            )

        resultados = _listar_todos_resultados(resultados_repo)
        ids_grupos = {padrao.id_grupo for padrao in padroes.values()}
        if len(ids_grupos) != 1:
            raise ErroRecalculoClassificacao(
                "GRUPOS_DIVERGENTES", "Os padrões sequenciais não pertencem ao mesmo grupo."
            )
        id_grupo = ids_grupos.pop()
        grupo_nome = next(iter(padroes.values())).grupo_nome
        contagens: dict[str, int] = {chave: 0 for chave in CHAVES_SEQUENCIAIS}
        identificados: list[int] = []
        for resultado in resultados:
            decisao = classificar_grupo_dezenas_sequenciais(
                resultado.resultado.resultados
            )
            if decisao.chave_padrao is not None:
                padrao = padroes[decisao.chave_padrao]
                classificacoes_repo.salvar(
                    resultado.id_resultado,
                    id_grupo,
                    id_padrao=padrao.id_padrao,
                    versao_calculo=versao_calculo,
                )
                identificados.append(resultado.id_resultado)
                contagens[decisao.chave_padrao] += 1
        classificacoes_repo.excluir_nao_identificados(
            id_grupo, tuple(identificados)
        )

    return RelatorioRecalculoClassificacao(
        id_grupo=id_grupo,
        grupo_nome=grupo_nome,
        versao_calculo=versao_calculo,
        resultados_analisados=len(resultados),
        contagens=tuple(
            ContagemClassificacao(
                padroes[chave].id_padrao,
                padroes[chave].padrao_nome,
                contagens[chave],
            )
            for chave in CHAVES_SEQUENCIAIS
        ),
    )

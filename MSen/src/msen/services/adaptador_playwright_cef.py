"""Adaptador assistido reutilizável; nunca salva ou confirma o carrinho."""

from dataclasses import dataclass
from decimal import Decimal

from .automacao_portal_cef import ErroAutomacaoPortalCef
from .playwright_portal_cef import (
    SeletoresPortalCefValidados,
    inspecionar_controles_remocao,
    inspecionar_resumo_carrinho,
    selecionar_combinacao_para_carrinho,
)


@dataclass(frozen=True, slots=True)
class CargaRemessaPortalCef:
    id_remessa: int
    modo: str
    estado: str
    quantidade_combinacoes: int
    custo_previsto: Decimal
    combinacoes: tuple[tuple[int, ...], ...]


@dataclass(frozen=True, slots=True)
class ResultadoPreenchimentoPortalCef:
    id_remessa: int
    quantidade_preenchida: int
    custo_conferido: Decimal
    estado: str
    salvamento_carrinho_acionado: bool = False


def validar_carga_remessa_portal(carga, parametros) -> Decimal:
    if carga.modo != "REAL" or carga.estado != "VALIDADA":
        raise ErroAutomacaoPortalCef(
            "REMESSA_NAO_ELEGIVEL",
            "Somente uma remessa REAL e VALIDADA pode usar o adaptador assistido.",
        )
    if carga.quantidade_combinacoes != len(carga.combinacoes):
        raise ErroAutomacaoPortalCef(
            "QUANTIDADE_DIVERGENTE", "A quantidade da remessa diverge de seus itens."
        )
    if not 1 <= len(carga.combinacoes) <= parametros.maximo_jogos_remessa:
        raise ErroAutomacaoPortalCef(
            "LIMITE_REMESSA_EXCEDIDO", "A remessa ultrapassa o limite atual de jogos."
        )
    for combinacao in carga.combinacoes:
        dezenas = tuple(sorted({int(numero) for numero in combinacao}))
        if len(dezenas) != 6 or any(numero < 1 or numero > 60 for numero in dezenas):
            raise ErroAutomacaoPortalCef(
                "COMBINACAO_INVALIDA", "A remessa contém combinação inválida."
            )
    preco = next(
        (item.valor_aposta for item in parametros.precos if item.quantidade_dezenas == 6),
        None,
    )
    if preco is None:
        raise ErroAutomacaoPortalCef(
            "PRECO_SEIS_AUSENTE", "O preço atual da aposta simples não foi informado."
        )
    custo = preco * len(carga.combinacoes)
    if custo != carga.custo_previsto:
        raise ErroAutomacaoPortalCef(
            "CUSTO_DIVERGENTE", "O custo da remessa diverge dos parâmetros atuais."
        )
    if parametros.limite_valor_operacao is not None and custo > parametros.limite_valor_operacao:
        raise ErroAutomacaoPortalCef(
            "LIMITE_OPERACAO_EXCEDIDO", "O custo supera o limite por operação."
        )
    if parametros.limite_valor_diario is not None and custo > parametros.limite_valor_diario:
        raise ErroAutomacaoPortalCef(
            "LIMITE_DIARIO_EXCEDIDO", "O custo supera o limite diário configurado."
        )
    return custo


class AdaptadorPlaywrightCefAssistido:
    def __init__(self, page, parametros, *, execucao_assistida_autorizada=False):
        self._page = page
        self._parametros = parametros
        self._autorizado = execucao_assistida_autorizada

    def preencher_remessa(self, carga: CargaRemessaPortalCef):
        if not self._autorizado:
            raise ErroAutomacaoPortalCef(
                "EXECUCAO_NAO_AUTORIZADA",
                "O adaptador exige autorização assistida explícita para cada execução.",
            )
        custo = validar_carga_remessa_portal(carga, self._parametros)
        if inspecionar_controles_remocao(self._page):
            raise ErroAutomacaoPortalCef(
                "CARRINHO_NAO_VAZIO", "Esvazie o carrinho antes de preencher uma remessa."
            )
        seletor = SeletoresPortalCefValidados().colocar_no_carrinho
        for indice, combinacao in enumerate(carga.combinacoes, start=1):
            selecionar_combinacao_para_carrinho(self._page, combinacao)
            self._page.wait_for_timeout(self._parametros.tempo_espera_segundos * 1000)
            self._page.locator(seletor).click()
            self._page.wait_for_timeout(self._parametros.tempo_espera_segundos * 1000)
            if len(inspecionar_controles_remocao(self._page)) != indice:
                raise ErroAutomacaoPortalCef(
                    "CARRINHO_INCONSISTENTE", "A quantidade no carrinho divergiu da remessa."
                )
        resumo = inspecionar_resumo_carrinho(self._page)
        if resumo["itens"] != len(carga.combinacoes):
            raise ErroAutomacaoPortalCef(
                "CARRINHO_INCONSISTENTE", "O carrinho não contém todos os itens esperados."
            )
        return ResultadoPreenchimentoPortalCef(
            carga.id_remessa, len(carga.combinacoes), custo,
            "PRONTA_PARA_SALVAR_CARRINHO",
        )

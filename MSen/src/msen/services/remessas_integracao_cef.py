"""Planejamento e transições seguras das remessas simuladas da Integração CEF."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from hashlib import sha256


class ErroRemessaIntegracaoCef(RuntimeError):
    def __init__(self, codigo: str, mensagem: str) -> None:
        super().__init__(mensagem)
        self.codigo = codigo


@dataclass(frozen=True, slots=True)
class RemessaPlanejada:
    numero_remessa: int
    ordem_inicial: int
    ordem_final: int
    quantidade_combinacoes: int
    custo_previsto: Decimal
    chave_idempotencia: str


@dataclass(frozen=True, slots=True)
class ConfirmacaoApostaCaixa:
    ordem_jogo: int
    id_aposta_caixa: str
    indice_aposta_caixa: str


def validar_confirmacoes_apostas_caixa(confirmacoes, codigo_operacao: str, data_envio: datetime):
    codigo = str(codigo_operacao or "").strip()
    if not codigo:
        raise ErroRemessaIntegracaoCef(
            "OPERACAO_CAIXA_AUSENTE", "A confirmação não contém o código da operação da CEF."
        )
    if not isinstance(data_envio, datetime) or data_envio.tzinfo is None:
        raise ErroRemessaIntegracaoCef(
            "DATA_ENVIO_INVALIDA", "A data do envio deve conter data, hora e fuso horário."
        )
    itens = []
    ordens = set()
    identificacoes = set()
    for item in confirmacoes:
        ordem = item.ordem_jogo if isinstance(item, ConfirmacaoApostaCaixa) else item.get("ordem_jogo")
        identificacao = item.id_aposta_caixa if isinstance(item, ConfirmacaoApostaCaixa) else item.get("id_aposta_caixa")
        indice = item.indice_aposta_caixa if isinstance(item, ConfirmacaoApostaCaixa) else item.get("indice_aposta_caixa")
        identificacao = str(identificacao or "").strip()
        indice = str(indice or "").strip()
        if isinstance(ordem, bool) or not isinstance(ordem, int) or ordem <= 0:
            raise ErroRemessaIntegracaoCef(
                "CONFIRMACAO_APOSTA_INVALIDA", "A confirmação contém ordem de jogo inválida."
            )
        if not identificacao or not indice:
            raise ErroRemessaIntegracaoCef(
                "CONFIRMACAO_APOSTA_INVALIDA",
                "Cada aposta confirmada deve possuir identificação e índice fornecidos pela CEF.",
            )
        if ordem in ordens or identificacao in identificacoes:
            raise ErroRemessaIntegracaoCef(
                "CONFIRMACAO_APOSTA_DUPLICADA", "A confirmação contém aposta duplicada."
            )
        ordens.add(ordem)
        identificacoes.add(identificacao)
        itens.append(ConfirmacaoApostaCaixa(ordem, identificacao, indice))
    if not itens:
        raise ErroRemessaIntegracaoCef(
            "CONFIRMACAO_VAZIA", "Nenhuma aposta foi recebida na confirmação da CEF."
        )
    return codigo, data_envio, tuple(itens)


PROXIMO_ESTADO_SIMULADOR = {
    "RASCUNHO": "VALIDADA",
    "VALIDADA": "EM_PREENCHIMENTO",
    "EM_PREENCHIMENTO": "PRONTA_PARA_CONFIRMACAO",
    "PRONTA_PARA_CONFIRMACAO": "CONFIRMADA",
}


def planejar_remessas_simuladas(
    id_lote_jogos: int,
    quantidade_combinacoes: int,
    maximo_jogos_remessa: int,
    preco_jogo_seis: Decimal,
) -> tuple[RemessaPlanejada, ...]:
    valores = (id_lote_jogos, quantidade_combinacoes, maximo_jogos_remessa)
    if any(isinstance(item, bool) or not isinstance(item, int) or item <= 0 for item in valores):
        raise ErroRemessaIntegracaoCef(
            "DADOS_REMESSA_INVALIDOS", "Lote, quantidade e limite da remessa devem ser positivos."
        )
    if preco_jogo_seis <= 0:
        raise ErroRemessaIntegracaoCef(
            "PRECO_INVALIDO", "O preço atual do jogo de seis dezenas é inválido."
        )
    planejadas = []
    inicio = 1
    numero = 1
    while inicio <= quantidade_combinacoes:
        fim = min(inicio + maximo_jogos_remessa - 1, quantidade_combinacoes)
        quantidade = fim - inicio + 1
        origem = f"SIMULADOR:{id_lote_jogos}:{numero}:{inicio}:{fim}:{preco_jogo_seis}"
        planejadas.append(RemessaPlanejada(
            numero, inicio, fim, quantidade, preco_jogo_seis * quantidade,
            sha256(origem.encode("utf-8")).hexdigest(),
        ))
        inicio = fim + 1
        numero += 1
    return tuple(planejadas)


def proximo_estado_simulador(estado_atual: str) -> str:
    try:
        return PROXIMO_ESTADO_SIMULADOR[estado_atual]
    except KeyError:
        raise ErroRemessaIntegracaoCef(
            "TRANSICAO_INVALIDA", "A remessa não admite nova etapa de simulação."
        ) from None


def chave_fotografia_real(id_remessa_origem: int) -> str:
    if isinstance(id_remessa_origem, bool) or not isinstance(id_remessa_origem, int) or id_remessa_origem <= 0:
        raise ErroRemessaIntegracaoCef(
            "REMESSA_ORIGEM_INVALIDA", "A remessa de origem deve ser um identificador positivo."
        )
    return sha256(f"REAL:ORIGEM:{id_remessa_origem}".encode("utf-8")).hexdigest()


def validar_origem_fotografia_real(modo: str, estado: str) -> None:
    if modo != "SIMULADOR" or estado != "CONFIRMADA":
        raise ErroRemessaIntegracaoCef(
            "ORIGEM_REAL_NAO_ELEGIVEL",
            "A fotografia real exige uma remessa simulada concluída e confirmada.",
        )

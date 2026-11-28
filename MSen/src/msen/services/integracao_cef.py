"""Validação dos parâmetros atuais da integração assistida com a CAIXA."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse


class ErroParametrosIntegracaoCef(ValueError):
    def __init__(self, codigo: str, mensagem: str) -> None:
        super().__init__(mensagem)
        self.codigo = codigo


@dataclass(frozen=True, slots=True)
class PrecoApostaCef:
    quantidade_dezenas: int
    valor_aposta: Decimal


@dataclass(frozen=True, slots=True)
class ParametrosIntegracaoCef:
    url_portal: str
    valor_minimo_compra: Decimal | None
    limite_valor_operacao: Decimal | None
    limite_valor_diario: Decimal | None
    maximo_jogos_remessa: int
    tempo_espera_segundos: int
    maximo_tentativas: int
    fonte: str | None
    conferida_em: datetime | None
    modo_real_habilitado: bool
    precos: tuple[PrecoApostaCef, ...]


def calcular_custo_concurso_integracao_cef(
    quantidade_combinacoes: int,
    parametros: ParametrosIntegracaoCef,
) -> dict:
    """Calcula o custo real e a divisão em remessas de um lote registrado."""
    if (isinstance(quantidade_combinacoes, bool)
            or not isinstance(quantidade_combinacoes, int)
            or quantidade_combinacoes <= 0):
        raise ErroParametrosIntegracaoCef(
            "QUANTIDADE_INVALIDA", "A quantidade de combinações deve ser um inteiro positivo."
        )
    precos = {item.quantidade_dezenas: item.valor_aposta for item in parametros.precos}
    if 6 not in precos:
        raise ErroParametrosIntegracaoCef(
            "PRECO_SEIS_AUSENTE", "Informe o preço da aposta de seis dezenas."
        )
    preco_unitario = precos[6]
    maximo = parametros.maximo_jogos_remessa
    envios_completos, combinacoes_avulsas = divmod(quantidade_combinacoes, maximo)
    combinacoes_completas = envios_completos * maximo
    envios_parciais = 1 if combinacoes_avulsas else 0
    custo_unitario_envio_completo = preco_unitario * maximo
    custo_envios_completos = preco_unitario * combinacoes_completas
    custo_avulsas = preco_unitario * combinacoes_avulsas
    custo_total = custo_envios_completos + custo_avulsas
    return {
        "quantidade_combinacoes": quantidade_combinacoes,
        "preco_jogo_seis_dezenas": preco_unitario,
        "maximo_jogos_remessa": maximo,
        "quantidade_envios_completos": envios_completos,
        "combinacoes_envios_completos": combinacoes_completas,
        "combinacoes_avulsas": combinacoes_avulsas,
        "quantidade_envios_parciais": envios_parciais,
        "quantidade_total_envios": envios_completos + envios_parciais,
        "custo_unitario_envio_completo": custo_unitario_envio_completo,
        "custo_envios_completos": custo_envios_completos,
        "custo_combinacoes_avulsas": custo_avulsas,
        "custo_total_concurso": custo_total,
        "envio_parcial_atinge_valor_minimo": (
            combinacoes_avulsas == 0
            or parametros.valor_minimo_compra is None
            or custo_avulsas >= parametros.valor_minimo_compra
        ),
        "envio_completo_supera_limite_operacao": (
            envios_completos > 0
            and parametros.limite_valor_operacao is not None
            and custo_unitario_envio_completo > parametros.limite_valor_operacao
        ),
        "envio_parcial_supera_limite_operacao": (
            combinacoes_avulsas > 0
            and parametros.limite_valor_operacao is not None
            and custo_avulsas > parametros.limite_valor_operacao
        ),
        "supera_limite_diario": (
            parametros.limite_valor_diario is not None
            and custo_total > parametros.limite_valor_diario
        ),
    }


def _texto(dados: dict, campo: str, limite: int, obrigatorio: bool = True):
    valor = dados.get(campo)
    if valor is None and not obrigatorio:
        return None
    if not isinstance(valor, str) or not valor.strip() or len(valor.strip()) > limite:
        raise ErroParametrosIntegracaoCef(
            "CAMPO_INVALIDO", f"{campo} deve ser um texto preenchido de até {limite} caracteres."
        )
    return valor.strip()


def _decimal(dados: dict, campo: str, *, zero_permitido: bool = False):
    valor = dados.get(campo)
    if valor is None or valor == "":
        return None
    if isinstance(valor, bool):
        raise ErroParametrosIntegracaoCef("VALOR_INVALIDO", f"{campo} possui valor inválido.")
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError):
        raise ErroParametrosIntegracaoCef("VALOR_INVALIDO", f"{campo} possui valor inválido.") from None
    if not numero.is_finite() or numero < 0 or (numero == 0 and not zero_permitido):
        raise ErroParametrosIntegracaoCef("VALOR_INVALIDO", f"{campo} possui valor inválido.")
    return numero.quantize(Decimal("0.01"))


def _inteiro(dados: dict, campo: str, minimo: int, maximo: int) -> int:
    valor = dados.get(campo)
    if isinstance(valor, bool) or not isinstance(valor, int) or not minimo <= valor <= maximo:
        raise ErroParametrosIntegracaoCef(
            "VALOR_INVALIDO", f"{campo} deve estar entre {minimo} e {maximo}."
        )
    return valor


def _instante(dados: dict, campo: str):
    valor = dados.get(campo)
    if valor is None:
        return None
    try:
        instante = datetime.fromisoformat(valor.replace("Z", "+00:00")) if isinstance(valor, str) else None
    except ValueError:
        instante = None
    if instante is None or instante.tzinfo is None:
        raise ErroParametrosIntegracaoCef(
            "DATA_INVALIDA", f"{campo} deve conter data, hora e fuso horário."
        )
    return instante


def validar_parametros_integracao_cef(dados: object) -> ParametrosIntegracaoCef:
    if not isinstance(dados, dict):
        raise ErroParametrosIntegracaoCef("JSON_INVALIDO", "O corpo deve ser um objeto JSON.")
    permitidos = {
        "url_portal", "valor_minimo_compra",
        "limite_valor_operacao", "limite_valor_diario", "maximo_jogos_remessa",
        "tempo_espera_segundos", "maximo_tentativas", "fonte", "conferida_em",
        "modo_real_habilitado", "precos",
    }
    if set(dados) - permitidos:
        raise ErroParametrosIntegracaoCef("CAMPOS_DESCONHECIDOS", "O corpo contém campos não reconhecidos.")

    url = _texto(dados, "url_portal", 500)
    endereco = urlparse(url)
    if endereco.scheme.lower() != "https" or not endereco.netloc:
        raise ErroParametrosIntegracaoCef("URL_INVALIDA", "O portal deve usar um endereço HTTPS válido.")
    conferida = _instante(dados, "conferida_em")
    modo_real = dados.get("modo_real_habilitado")
    if type(modo_real) is not bool:
        raise ErroParametrosIntegracaoCef(
            "MODO_INVALIDO", "modo_real_habilitado deve ser verdadeiro ou falso."
        )
    if modo_real and conferida is None:
        raise ErroParametrosIntegracaoCef(
            "PARAMETROS_NAO_CONFERIDOS",
            "O modo real exige data de conferência.",
        )
    minimo = _decimal(dados, "valor_minimo_compra", zero_permitido=True)
    operacao = _decimal(dados, "limite_valor_operacao")
    diario = _decimal(dados, "limite_valor_diario")
    if operacao is not None and diario is not None and operacao > diario:
        raise ErroParametrosIntegracaoCef(
            "LIMITES_INVALIDOS", "O limite por operação não pode superar o limite diário."
        )

    precos_brutos = dados.get("precos")
    if not isinstance(precos_brutos, list) or not precos_brutos:
        raise ErroParametrosIntegracaoCef("PRECOS_INVALIDOS", "Informe ao menos um preço de aposta.")
    precos = []
    quantidades = set()
    for item in precos_brutos:
        if not isinstance(item, dict) or set(item) != {"quantidade_dezenas", "valor_aposta"}:
            raise ErroParametrosIntegracaoCef("PRECOS_INVALIDOS", "Cada preço deve informar quantidade_dezenas e valor_aposta.")
        quantidade = _inteiro(item, "quantidade_dezenas", 6, 20)
        if quantidade in quantidades:
            raise ErroParametrosIntegracaoCef("PRECO_DUPLICADO", "Há mais de um preço para a mesma quantidade de dezenas.")
        quantidades.add(quantidade)
        precos.append(PrecoApostaCef(quantidade, _decimal(item, "valor_aposta")))
    if 6 not in quantidades:
        raise ErroParametrosIntegracaoCef("PRECO_SEIS_AUSENTE", "Informe o preço da aposta de seis dezenas.")

    return ParametrosIntegracaoCef(
        url_portal=url,
        valor_minimo_compra=minimo, limite_valor_operacao=operacao,
        limite_valor_diario=diario,
        maximo_jogos_remessa=_inteiro(dados, "maximo_jogos_remessa", 1, 10000),
        tempo_espera_segundos=_inteiro(dados, "tempo_espera_segundos", 1, 600),
        maximo_tentativas=_inteiro(dados, "maximo_tentativas", 1, 10),
        fonte=_texto(dados, "fonte", 500, False), conferida_em=conferida,
        modo_real_habilitado=modo_real,
        precos=tuple(sorted(precos, key=lambda item: item.quantidade_dezenas)),
    )

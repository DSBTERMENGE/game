"""Consulta e validação dos resultados oficiais publicados pela Caixa."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
import json
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from msen.modelos import ErroValidacaoResultado, ResultadoEntrada


URL_RESULTADOS_MEGASENA = (
    "https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena"
)
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


class ErroConsultaResultadosCaixa(RuntimeError):
    """Falha previsível ao consultar ou interpretar a fonte oficial."""

    def __init__(self, codigo: str, mensagem: str) -> None:
        super().__init__(mensagem)
        self.codigo = codigo


@dataclass(frozen=True, slots=True)
class ConcursoCaixa:
    resultado: ResultadoEntrada
    ultimo_concurso: bool
    numero_concurso_anterior: int | None
    numero_proximo_concurso: int | None
    data_proximo_concurso: date | None
    indicador_concurso_especial: int | None


TransporteJson = Callable[[str, float], Mapping[str, Any]]


def _inteiro_opcional(valor: object, campo: str) -> int | None:
    if valor is None:
        return None
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
        raise ErroConsultaResultadosCaixa(
            "RESPOSTA_CAIXA_INVALIDA", f"O campo {campo} da Caixa é inválido."
        )
    return valor


def _data_opcional(valor: object, campo: str) -> date | None:
    if valor is None or valor == "":
        return None
    if not isinstance(valor, str):
        raise ErroConsultaResultadosCaixa(
            "RESPOSTA_CAIXA_INVALIDA", f"O campo {campo} da Caixa é inválido."
        )
    try:
        return datetime.strptime(valor.strip(), "%d/%m/%Y").date()
    except ValueError as erro:
        raise ErroConsultaResultadosCaixa(
            "RESPOSTA_CAIXA_INVALIDA", f"O campo {campo} da Caixa é inválido."
        ) from erro


def _dezenas(valor: object) -> tuple[int, ...]:
    if not isinstance(valor, list) or len(valor) != 6:
        raise ErroConsultaResultadosCaixa(
            "RESPOSTA_CAIXA_INVALIDA",
            "A Caixa não retornou exatamente seis dezenas.",
        )
    try:
        dezenas = tuple(int(item) for item in valor)
    except (TypeError, ValueError) as erro:
        raise ErroConsultaResultadosCaixa(
            "RESPOSTA_CAIXA_INVALIDA", "As dezenas retornadas pela Caixa são inválidas."
        ) from erro
    return dezenas


def interpretar_concurso_caixa(
    dados: Mapping[str, Any],
    *,
    numero_esperado: int | None = None,
    exigir_ultimo: bool = False,
) -> ConcursoCaixa:
    """Converte o JSON da Caixa no modelo validado utilizado pelo sistema."""
    if not isinstance(dados, Mapping):
        raise ErroConsultaResultadosCaixa(
            "RESPOSTA_CAIXA_INVALIDA", "A resposta da Caixa não é um objeto JSON."
        )

    ultimo = dados.get("ultimoConcurso")
    if not isinstance(ultimo, bool):
        raise ErroConsultaResultadosCaixa(
            "RESPOSTA_CAIXA_INVALIDA", "A Caixa não informou se este é o último concurso."
        )
    if exigir_ultimo and not ultimo:
        raise ErroConsultaResultadosCaixa(
            "ULTIMO_CONCURSO_NAO_CONFIRMADO",
            "A resposta da Caixa não confirmou o último concurso apurado.",
        )

    numero = dados.get("numero")
    if numero_esperado is not None and numero != numero_esperado:
        raise ErroConsultaResultadosCaixa(
            "CONCURSO_CAIXA_DIVERGENTE",
            f"A Caixa retornou o concurso {numero!r}, mas era esperado {numero_esperado}.",
        )
    try:
        resultado = ResultadoEntrada.criar(
            data_resultado=dados.get("dataApuracao"),
            numero_ap=numero,
            resultados=_dezenas(dados.get("listaDezenas")),
        )
    except ErroValidacaoResultado as erro:
        raise ErroConsultaResultadosCaixa(
            "RESPOSTA_CAIXA_INVALIDA", f"Resultado inválido recebido da Caixa: {erro}"
        ) from erro

    proximo = _inteiro_opcional(dados.get("numeroConcursoProximo"), "numeroConcursoProximo")
    data_proximo = _data_opcional(dados.get("dataProximoConcurso"), "dataProximoConcurso")
    if exigir_ultimo and (proximo is None or data_proximo is None):
        raise ErroConsultaResultadosCaixa(
            "PROXIMO_CONCURSO_AUSENTE",
            "A Caixa não informou o número e a data do próximo concurso.",
        )
    indicador = dados.get("indicadorConcursoEspecial")
    if indicador is not None and (isinstance(indicador, bool) or not isinstance(indicador, int)):
        raise ErroConsultaResultadosCaixa(
            "RESPOSTA_CAIXA_INVALIDA",
            "O indicador de concurso especial da Caixa é inválido.",
        )
    return ConcursoCaixa(
        resultado=resultado,
        ultimo_concurso=ultimo,
        numero_concurso_anterior=_inteiro_opcional(
            dados.get("numeroConcursoAnterior"), "numeroConcursoAnterior"
        ),
        numero_proximo_concurso=proximo,
        data_proximo_concurso=data_proximo,
        indicador_concurso_especial=indicador,
    )


def _transportar_json(url: str, timeout: float) -> Mapping[str, Any]:
    requisicao = Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json, text/plain, */*"},
        method="GET",
    )
    with urlopen(requisicao, timeout=timeout) as resposta:
        conteudo = resposta.read()
    dados = json.loads(conteudo.decode("utf-8-sig"))
    if not isinstance(dados, Mapping):
        raise ValueError("A resposta não é um objeto JSON.")
    return dados


class ClienteResultadosCaixa:
    """Cliente pequeno, testável e sem persistência para a API oficial da Caixa."""

    def __init__(
        self,
        *,
        url_base: str = URL_RESULTADOS_MEGASENA,
        timeout: float = 15,
        maximo_tentativas: int = 5,
        espera_entre_tentativas: float = 0.75,
        transporte: TransporteJson = _transportar_json,
        aguardar: Callable[[float], None] = time.sleep,
    ) -> None:
        if timeout <= 0 or maximo_tentativas < 1 or espera_entre_tentativas < 0:
            raise ValueError("Os parâmetros de consulta da Caixa são inválidos.")
        self._url_base = url_base.rstrip("/")
        self._timeout = timeout
        self._maximo_tentativas = maximo_tentativas
        self._espera = espera_entre_tentativas
        self._transporte = transporte
        self._aguardar = aguardar

    def _consultar(self, url: str) -> Mapping[str, Any]:
        ultimo_erro: Exception | None = None
        for tentativa in range(1, self._maximo_tentativas + 1):
            try:
                return self._transporte(url, self._timeout)
            except (HTTPError, URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as erro:
                ultimo_erro = erro
                if tentativa < self._maximo_tentativas:
                    self._aguardar(self._espera * tentativa)
        raise ErroConsultaResultadosCaixa(
            "CAIXA_INDISPONIVEL",
            "Não foi possível consultar os resultados oficiais da Caixa.",
        ) from ultimo_erro

    def obter_ultimo_concurso(self) -> ConcursoCaixa:
        return interpretar_concurso_caixa(
            self._consultar(self._url_base), exigir_ultimo=True
        )

    def obter_concurso(self, numero: int) -> ConcursoCaixa:
        if isinstance(numero, bool) or not isinstance(numero, int) or numero < 1:
            raise ValueError("O número do concurso deve ser um inteiro positivo.")
        return interpretar_concurso_caixa(
            self._consultar(f"{self._url_base}/{numero}"),
            numero_esperado=numero,
        )

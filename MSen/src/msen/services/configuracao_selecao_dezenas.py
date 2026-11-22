"""Configuração reproduzível da pesquisa de seleção de dezenas."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json


PRECISAO_PARAMETRO = Decimal("0.000001")


def _formatar_parametro_nome(valor: Decimal) -> str:
    texto = format(valor, ".6f").rstrip("0")
    inteira, _, decimais = texto.partition(".")
    decimais = decimais.ljust(2, "0")
    return f"{inteira},{decimais}"


def nome_automatico_configuracao(fator_k: Decimal, fator_j: Decimal) -> str:
    return (
        f"Config: k={_formatar_parametro_nome(fator_k)}; "
        f"j={_formatar_parametro_nome(fator_j)}"
    )


def _decimal_finito(nome: str, valor: Decimal) -> Decimal:
    if not isinstance(valor, Decimal):
        raise TypeError(f"{nome} deve ser Decimal.")
    if not valor.is_finite():
        raise ValueError(f"{nome} deve ser finito.")
    return valor


@dataclass(frozen=True, slots=True)
class ConfiguracaoSelecaoDezenas:
    nome: str
    fator_k: Decimal
    fator_j: Decimal
    observacao: str = ""

    def __post_init__(self) -> None:
        k = _decimal_finito("fator_k", self.fator_k).quantize(
            PRECISAO_PARAMETRO, rounding=ROUND_HALF_UP
        )
        j = _decimal_finito("fator_j", self.fator_j).quantize(
            PRECISAO_PARAMETRO, rounding=ROUND_HALF_UP
        )
        if k <= 0 or k > 1:
            raise ValueError("fator_k deve satisfazer 0 < k <= 1.")
        if j < -k or j > k:
            raise ValueError("fator_j deve satisfazer -k <= j <= k.")
        object.__setattr__(self, "fator_k", k)
        object.__setattr__(self, "fator_j", j)
        object.__setattr__(self, "nome", nome_automatico_configuracao(k, j))
        if not isinstance(self.observacao, str):
            raise TypeError("observacao deve ser texto.")
        observacao = self.observacao.strip()
        if len(observacao) > 1000:
            raise ValueError("observacao deve possuir no máximo 1000 caracteres.")
        object.__setattr__(self, "observacao", observacao)

    def conteudo_assinavel(self) -> dict[str, str]:
        return {
            "fator_j": format(self.fator_j, "f"),
            "fator_k": format(self.fator_k, "f"),
        }

    @property
    def assinatura_sha256(self) -> str:
        conteudo = json.dumps(
            self.conteudo_assinavel(), ensure_ascii=False,
            sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(conteudo).hexdigest()


def configuracao_selecao_inicial() -> ConfiguracaoSelecaoDezenas:
    return ConfiguracaoSelecaoDezenas(
        nome="Seleção inicial",
        fator_k=Decimal("1.000000"),
        fator_j=Decimal("0.000000"),
    )

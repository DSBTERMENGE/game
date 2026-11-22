"""Leitura e validação da configuração de execução do Screener."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import tomllib


LIMITE_EXPERIMENTAL = 5_000


class ErroConfiguracaoScreener(ValueError):
    """Indica configuração ausente, malformada ou insegura do Screener."""

    def __init__(self, codigo: str, mensagem: str) -> None:
        super().__init__(mensagem)
        self.codigo = codigo


@dataclass(frozen=True, slots=True)
class ConfiguracaoScreener:
    """Contrato imutável contendo somente parâmetros da execução."""

    versao: int
    modo: str
    semente: int
    limite_combinacoes: int
    confirmacao_processamento_integral: bool


def _ler_toml(caminho: Path, *, obrigatorio: bool) -> dict[str, Any]:
    if not caminho.is_file():
        if obrigatorio:
            raise ErroConfiguracaoScreener(
                "ARQUIVO_CONFIGURACAO_AUSENTE",
                f"Arquivo de configuração não encontrado: {caminho.name}.",
            )
        return {}
    try:
        with caminho.open("rb") as arquivo:
            return tomllib.load(arquivo)
    except tomllib.TOMLDecodeError as erro:
        raise ErroConfiguracaoScreener(
            "TOML_INVALIDO", f"O arquivo {caminho.name} possui TOML inválido."
        ) from erro


def _mesclar(base: dict[str, Any], local: dict[str, Any]) -> dict[str, Any]:
    resultado = dict(base)
    for chave, valor in local.items():
        anterior = resultado.get(chave)
        if isinstance(anterior, dict) and isinstance(valor, dict):
            resultado[chave] = _mesclar(anterior, valor)
        else:
            resultado[chave] = valor
    return resultado


def _validar(dados: dict[str, Any]) -> ConfiguracaoScreener:
    execucao = dados.get("execucao", {})
    if dados.get("versao") != 1:
        raise ErroConfiguracaoScreener("VERSAO_INVALIDA", "A versão deve ser 1.")

    modo = execucao.get("modo")
    if modo not in {"amostra", "integral"}:
        raise ErroConfiguracaoScreener(
            "MODO_INVALIDO", "O modo deve ser amostra ou integral."
        )

    semente = execucao.get("semente")
    if isinstance(semente, bool) or not isinstance(semente, int) or semente < 0:
        raise ErroConfiguracaoScreener(
            "SEMENTE_INVALIDA", "A semente deve ser inteira e não negativa."
        )

    limite = execucao.get("limite_combinacoes")
    if limite != LIMITE_EXPERIMENTAL:
        raise ErroConfiguracaoScreener(
            "LIMITE_EXPERIMENTAL_INVALIDO",
            "No teste, o limite deve permanecer em 5.000 combinações.",
        )

    confirmacao = execucao.get("confirmacao_processamento_integral")
    if not isinstance(confirmacao, bool):
        raise ErroConfiguracaoScreener(
            "CONFIRMACAO_INVALIDA", "A confirmação deve ser booleana."
        )

    return ConfiguracaoScreener(1, modo, semente, limite, confirmacao)


def carregar_configuracao_screener(
    caminho_padrao: str | Path, caminho_local: str | Path | None = None
) -> ConfiguracaoScreener:
    """Carrega a configuração padrão e aplica uma substituição local opcional."""

    padrao = _ler_toml(Path(caminho_padrao), obrigatorio=True)
    local = (
        {}
        if caminho_local is None
        else _ler_toml(Path(caminho_local), obrigatorio=False)
    )
    return _validar(_mesclar(padrao, local))

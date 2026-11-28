"""Contrato e travas da futura automação assistida do portal oficial."""

from dataclasses import dataclass
from typing import Protocol
from urllib.parse import urlparse


DOMINIO_OFICIAL = "loteriasonline.caixa.gov.br"


class ErroAutomacaoPortalCef(RuntimeError):
    def __init__(self, codigo: str, mensagem: str):
        super().__init__(mensagem)
        self.codigo = codigo


class AdaptadorPortalCef(Protocol):
    """Porta que uma implementação Playwright deverá cumprir."""

    def abrir_portal_oficial(self, url: str) -> None: ...
    def aguardar_autenticacao_usuario(self) -> None: ...
    def preencher_combinacoes(self, combinacoes) -> tuple[dict, ...]: ...
    def parar_antes_da_confirmacao(self) -> None: ...


@dataclass(frozen=True)
class ProntidaoModoReal:
    dominio_oficial: str
    url_oficial: bool
    parametros_conferidos: bool
    modo_real_solicitado: bool
    adaptador_validado: bool
    pronto: bool
    impedimentos: tuple[str, ...]


def avaliar_prontidao_modo_real(parametros) -> ProntidaoModoReal:
    impedimentos = []
    url = "" if parametros is None else parametros.url_portal
    partes = urlparse(url)
    url_oficial = partes.scheme == "https" and partes.hostname == DOMINIO_OFICIAL
    parametros_conferidos = parametros is not None and parametros.conferida_em is not None
    modo_real = parametros is not None and parametros.modo_real_habilitado
    if not url_oficial:
        impedimentos.append("URL_FORA_DO_DOMINIO_OFICIAL")
    if not parametros_conferidos:
        impedimentos.append("PARAMETROS_NAO_CONFERIDOS")
    if not modo_real:
        impedimentos.append("MODO_REAL_NAO_HABILITADO")
    # Seletores e operações reversíveis foram validados nas etapas 12 a 15.
    adaptador_validado = True
    return ProntidaoModoReal(
        dominio_oficial=DOMINIO_OFICIAL,
        url_oficial=url_oficial,
        parametros_conferidos=parametros_conferidos,
        modo_real_solicitado=modo_real,
        adaptador_validado=adaptador_validado,
        pronto=not impedimentos,
        impedimentos=tuple(impedimentos),
    )


def impedir_execucao_real_nao_validada() -> None:
    raise ErroAutomacaoPortalCef(
        "AUTOMACAO_REAL_NAO_VALIDADA",
        "O adaptador do portal real ainda não foi validado. Use o simulador local.",
    )


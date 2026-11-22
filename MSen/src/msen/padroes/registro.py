"""Registro que associa chaves semânticas às funções detectoras de padrões."""

import re

from .contratos import DetectorPadrao


FORMATO_CHAVE = re.compile(r"[a-z][a-z0-9_]*")


class CodigoPadraoInvalido(ValueError):
    """Indica que a chave semântica do detector é inválida."""


class DetectorJaRegistrado(ValueError):
    """Indica tentativa de substituir silenciosamente um detector existente."""


class DetectorNaoRegistrado(LookupError):
    """Indica que ainda não existe função detectora para o código solicitado."""


class RegistroDetectores:
    """Mantém a associação explícita entre chave semântica e detector Python."""

    def __init__(self) -> None:
        """Cria um registro vazio, sem antecipar detectores ainda não aprovados."""

        self._detectores: dict[str, DetectorPadrao] = {}

    def registrar(self, chave: str, detector: DetectorPadrao) -> None:
        """Associa uma chave válida a um detector sem permitir substituição.

        Parâmetros:
            chave: Chave semântica estável do detector.
            detector: Função que recebe as dezenas e devolve um booleano.

        Retorno:
            Nenhum. A associação fica disponível nesta instância do registro.

        Regra:
            Códigos inválidos, objetos não chamáveis e códigos já registrados
            são rejeitados para impedir vínculos ambíguos.
        """

        self._validar_chave(chave)
        if not callable(detector):
            raise TypeError("O detector de padrão deve ser uma função chamável.")
        if chave in self._detectores:
            raise DetectorJaRegistrado(
                f"A chave {chave} já possui um detector registrado."
            )
        self._detectores[chave] = detector

    def obter(self, chave: str) -> DetectorPadrao:
        """Devolve o detector associado ao código informado.

        Parâmetros:
            chave: Chave semântica estável do detector.

        Retorno:
            A função detectora anteriormente registrada.

        Regra:
            Um código válido, mas ainda sem função, produz erro explícito em vez
            de ser tratado como padrão que nunca ocorre.
        """

        self._validar_chave(chave)
        try:
            return self._detectores[chave]
        except KeyError:
            raise DetectorNaoRegistrado(
                f"A chave {chave} ainda não possui detector Python."
            ) from None

    def contem(self, chave: str) -> bool:
        """Informa se um código válido já possui detector registrado.

        Parâmetros:
            chave: Chave semântica estável do detector.

        Retorno:
            `True` quando há detector e `False` quando ele está pendente.

        Regra:
            O formato do código é validado antes da consulta.
        """

        self._validar_chave(chave)
        return chave in self._detectores

    def chaves_registradas(self) -> tuple[str, ...]:
        """Lista em ordem as chaves que já possuem detector.

        Retorno:
            Tupla ordenada de códigos. Um registro vazio devolve tupla vazia.
        """

        return tuple(self._detectores)

    @staticmethod
    def _validar_chave(chave: str) -> None:
        if not isinstance(chave, str) or FORMATO_CHAVE.fullmatch(chave) is None:
            raise CodigoPadraoInvalido(
                "A chave do padrão deve usar letras minúsculas, números e sublinhado."
            )

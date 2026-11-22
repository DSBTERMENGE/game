"""Registro e análise dos padrões aprovados de dezenas na mesma linha."""

from collections.abc import Iterable

from msen.modelos import ResultadoEntrada

from .estatisticas import EstatisticaPadrao, calcular_estatistica_padrao
from .mesma_linha import (
    detectar_duas_dezenas_na_mesma_linha,
    detectar_mais_de_tres_dezenas_na_mesma_linha,
    detectar_tres_dezenas_na_mesma_linha,
)
from .registro import RegistroDetectores


CHAVE_DUAS_NA_MESMA_LINHA = "duas_dezenas_na_mesma_linha"
CHAVE_TRES_NA_MESMA_LINHA = "tres_dezenas_na_mesma_linha"
CHAVE_MAIS_DE_TRES_NA_MESMA_LINHA = "mais_de_tres_dezenas_na_mesma_linha"


def criar_registro_detectores_mesma_linha() -> RegistroDetectores:
    """Cria um registro novo com os três detectores de mesma linha.

    Retorno:
        Registro independente contendo as três chaves semânticas de linha.

    Regra:
        Cada chamada cria uma instância sem estado global compartilhado. Os
        códigos são associados às funções, nunca aos nomes editáveis do banco.
    """

    registro = RegistroDetectores()
    registro.registrar(
        CHAVE_DUAS_NA_MESMA_LINHA,
        detectar_duas_dezenas_na_mesma_linha,
    )
    registro.registrar(
        CHAVE_TRES_NA_MESMA_LINHA,
        detectar_tres_dezenas_na_mesma_linha,
    )
    registro.registrar(
        CHAVE_MAIS_DE_TRES_NA_MESMA_LINHA,
        detectar_mais_de_tres_dezenas_na_mesma_linha,
    )
    return registro


def calcular_estatisticas_mesma_linha(
    resultados: Iterable[ResultadoEntrada],
) -> tuple[EstatisticaPadrao, ...]:
    """Calcula as estatísticas dos três padrões de mesma linha em memória.

    Parâmetros:
        resultados: Série histórica de resultados validados.

    Retorno:
        Três resumos na ordem conceitual dos detectores de linha.

    Regra:
        A série é materializada uma vez e cada resultado pode ocorrer em apenas
        um dos três padrões, conforme a maior ocupação de linha.
    """

    serie = tuple(resultados)
    registro = criar_registro_detectores_mesma_linha()
    return tuple(
        calcular_estatistica_padrao(chave, registro.obter(chave), serie)
        for chave in registro.chaves_registradas()
    )

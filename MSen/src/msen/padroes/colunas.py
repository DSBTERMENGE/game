"""Registro e análise dos padrões aprovados de dezenas na mesma coluna."""

from collections.abc import Iterable

from msen.modelos import ResultadoEntrada

from .estatisticas import EstatisticaPadrao, calcular_estatistica_padrao
from .mesma_coluna import (
    detectar_duas_dezenas_na_mesma_coluna,
    detectar_mais_de_tres_dezenas_na_mesma_coluna,
    detectar_tres_dezenas_na_mesma_coluna,
)
from .registro import RegistroDetectores


CHAVE_DUAS_NA_MESMA_COLUNA = "duas_dezenas_na_mesma_coluna"
CHAVE_TRES_NA_MESMA_COLUNA = "tres_dezenas_na_mesma_coluna"
CHAVE_MAIS_DE_TRES_NA_MESMA_COLUNA = "mais_de_tres_dezenas_na_mesma_coluna"


def criar_registro_detectores_mesma_coluna() -> RegistroDetectores:
    """Cria um registro novo com os três detectores de mesma coluna.

    Retorno:
        Registro independente contendo as três chaves semânticas de coluna.

    Regra:
        Cada chamada cria uma instância sem estado global compartilhado. Os
        códigos são associados às funções, nunca aos nomes editáveis do banco.
    """

    registro = RegistroDetectores()
    registro.registrar(
        CHAVE_DUAS_NA_MESMA_COLUNA,
        detectar_duas_dezenas_na_mesma_coluna,
    )
    registro.registrar(
        CHAVE_TRES_NA_MESMA_COLUNA,
        detectar_tres_dezenas_na_mesma_coluna,
    )
    registro.registrar(
        CHAVE_MAIS_DE_TRES_NA_MESMA_COLUNA,
        detectar_mais_de_tres_dezenas_na_mesma_coluna,
    )
    return registro


def calcular_estatisticas_mesma_coluna(
    resultados: Iterable[ResultadoEntrada],
) -> tuple[EstatisticaPadrao, ...]:
    """Calcula as estatísticas dos três padrões de mesma coluna em memória.

    Parâmetros:
        resultados: Série histórica de resultados validados.

    Retorno:
        Três resumos na ordem conceitual dos detectores de coluna.

    Regra:
        A série é materializada uma vez e cada resultado pode ocorrer em apenas
        um dos três padrões, conforme a maior sequência vertical em linhas
        subjacentes.
    """

    serie = tuple(resultados)
    registro = criar_registro_detectores_mesma_coluna()
    return tuple(
        calcular_estatistica_padrao(chave, registro.obter(chave), serie)
        for chave in registro.chaves_registradas()
    )

"""Catálogo unificado dos detectores de padrões já implementados."""

from .colunas import criar_registro_detectores_mesma_coluna
from .iniciais import criar_registro_detectores_iniciais
from .linhas import criar_registro_detectores_mesma_linha
from .duas_linhas import detectar_dezenas_em_duas_linhas
from .linha_coluna import detectar_dezenas_em_uma_linha_e_uma_coluna
from .registro import RegistroDetectores


def criar_registro_detectores_aprovados() -> RegistroDetectores:
    """Cria um registro novo com todos os detectores aprovados no sistema.

    Retorno:
        Registro contendo todos os códigos com detector aprovado.

    Regra:
        Os registros especializados são combinados em uma instância nova. Uma
        duplicidade de código continua sendo rejeitada pelo registro central.
    """

    registro = RegistroDetectores()
    for origem in (
        criar_registro_detectores_iniciais(),
        criar_registro_detectores_mesma_coluna(),
        criar_registro_detectores_mesma_linha(),
    ):
        for chave in origem.chaves_registradas():
            registro.registrar(chave, origem.obter(chave))
    registro.registrar(
        "dezenas_em_uma_linha_e_uma_coluna",
        detectar_dezenas_em_uma_linha_e_uma_coluna,
    )
    registro.registrar("dezenas_em_duas_linhas", detectar_dezenas_em_duas_linhas)
    return registro

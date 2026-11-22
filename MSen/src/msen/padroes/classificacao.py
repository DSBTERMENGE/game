"""Classificadores exclusivos dos resultados dentro dos grupos de padrões."""

from dataclasses import dataclass
from collections.abc import Sequence

from .sequenciais import AnaliseSequencial, analisar_dezenas_sequenciais


CHAVE_DUAS_SEQUENCIAIS = "duas_dezenas_sequenciais"
CHAVE_TRES_SEQUENCIAIS = "tres_dezenas_sequenciais"
CHAVE_MAIS_DE_TRES_SEQUENCIAIS = "mais_de_tres_dezenas_sequenciais"


@dataclass(frozen=True, slots=True)
class ClassificacaoGrupoSequenciais:
    """Decisão semântica do grupo sequencial acompanhada de sua evidência."""

    chave_padrao: str | None
    evidencia: AnaliseSequencial


def classificar_grupo_dezenas_sequenciais(
    dezenas: Sequence[int],
) -> ClassificacaoGrupoSequenciais:
    """Classifica as seis dezenas pelo maior bloco consecutivo.

    A resposta usa uma chave conceitual, sem depender do identificador do banco.
    Quando o maior bloco possui somente uma dezena, não identifica padrão.
    """

    evidencia = analisar_dezenas_sequenciais(dezenas)
    chaves_por_tamanho = {
        2: CHAVE_DUAS_SEQUENCIAIS,
        3: CHAVE_TRES_SEQUENCIAIS,
    }
    if evidencia.maior_tamanho > 3:
        chave_padrao = CHAVE_MAIS_DE_TRES_SEQUENCIAIS
    else:
        chave_padrao = chaves_por_tamanho.get(evidencia.maior_tamanho)
    return ClassificacaoGrupoSequenciais(
        chave_padrao=chave_padrao,
        evidencia=evidencia,
    )

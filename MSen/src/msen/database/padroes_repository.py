"""Persistência do cadastro e das estatísticas de padrões por identificador."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

import psycopg

from msen.padroes import EstatisticaPadrao, resolver_funcao_detectora


# As duas colunas técnicas permanecem na seleção somente até a Etapa E.5.
COLUNAS_PADRAO = """
p.id_padrao, p.padrao_cod, p.padrao_nome, p.padrao_descr,
p.num_oco, p.intervalo_medio, p.desv_padrao,
p.id_grupo, g.grupo_cod, g.grupo_nome,
p.total_sorteios, p.percentual_ocorrencia, p.funcao_detectora
"""


class ErroRepositorioPadrao(RuntimeError):
    def __init__(
        self, codigo: str, mensagem: str, *, id_padrao: int | None = None
    ) -> None:
        super().__init__(mensagem)
        self.codigo = codigo
        self.id_padrao = id_padrao


@dataclass(frozen=True, slots=True)
class PadraoPersistido:
    id_padrao: int
    padrao_nome: str
    padrao_descr: str
    num_oco: int | None
    intervalo_medio: Decimal | None
    desv_padrao: Decimal | None
    id_grupo: int | None = None
    grupo_nome: str | None = None
    total_sorteios: int | None = None
    percentual_ocorrencia: Decimal | None = None
    funcao_detectora: str | None = None


def _linha_para_padrao(linha: tuple[Any, ...]) -> PadraoPersistido:
    if len(linha) != 13:
        raise ValueError("A consulta de padrão deve retornar exatamente 13 colunas.")
    return PadraoPersistido(
        linha[0], linha[2], linha[3], linha[4], linha[5], linha[6],
        linha[7], linha[9], linha[10], linha[11], linha[12],
    )


def _validar_id(nome: str, valor: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise TypeError(f"{nome} deve ser inteiro.")
    if valor <= 0:
        raise ValueError(f"{nome} deve ser positivo.")
    return valor


def _validar_texto(nome: str, valor: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{nome} deve ser um texto preenchido.")
    return valor.strip()


def _validar_funcao_detectora(funcao_detectora: str | None) -> str | None:
    if funcao_detectora is None:
        return None
    if not isinstance(funcao_detectora, str):
        raise TypeError("funcao_detectora deve ser texto ou nula.")
    funcao = funcao_detectora.strip()
    if len(funcao) > 500:
        raise ValueError("funcao_detectora deve possuir no máximo 500 caracteres.")
    resolver_funcao_detectora(funcao)
    return funcao


class RepositorioPadroes:
    """Executa todas as operações públicas por chaves primárias."""

    def __init__(self, conexao: psycopg.Connection) -> None:
        if not isinstance(conexao, psycopg.Connection):
            raise TypeError("O repositório exige uma conexão Psycopg válida.")
        self._conexao = conexao

    @staticmethod
    def _selecionar_por_id(cursor, id_padrao: int):
        cursor.execute(
            f"SELECT {COLUNAS_PADRAO} FROM padroes_subgrupo p "
            "JOIN padroes_grupo g USING (id_grupo) WHERE p.id_padrao = %s",
            (id_padrao,),
        )
        return cursor.fetchone()

    def listar(self) -> tuple[PadraoPersistido, ...]:
        return self._listar_com_filtro()

    def listar_por_grupo_id(self, id_grupo: int) -> tuple[PadraoPersistido, ...]:
        return self._listar_com_filtro(_validar_id("id_grupo", id_grupo))

    def _listar_com_filtro(
        self, id_grupo: int | None = None
    ) -> tuple[PadraoPersistido, ...]:
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    consulta = (
                        f"SELECT {COLUNAS_PADRAO} FROM padroes_subgrupo p "
                        "JOIN padroes_grupo g USING (id_grupo)"
                    )
                    parametros: tuple[int, ...] = ()
                    if id_grupo is not None:
                        consulta += " WHERE p.id_grupo = %s"
                        parametros = (id_grupo,)
                    consulta += " ORDER BY p.padrao_nome, p.id_padrao"
                    cursor.execute(consulta, parametros)
                    return tuple(_linha_para_padrao(linha) for linha in cursor.fetchall())
        except psycopg.Error:
            raise ErroRepositorioPadrao(
                "FALHA_LISTAGEM", "Não foi possível listar os padrões."
            ) from None

    def criar_por_grupo_id(
        self, padrao_nome: str, padrao_descr: str, id_grupo: int
    ) -> PadraoPersistido:
        grupo = _validar_id("id_grupo", id_grupo)
        nome = _validar_texto("padrao_nome", padrao_nome)
        descricao = _validar_texto("padrao_descr", padrao_descr)
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "SELECT 1 FROM padroes_grupo WHERE id_grupo = %s", (grupo,)
                    )
                    if cursor.fetchone() is None:
                        raise ErroRepositorioPadrao(
                            "GRUPO_NAO_ENCONTRADO",
                            "O grupo de padrões não foi encontrado.",
                        )
                    # Compatibilidade transitória com o esquema anterior à E.5.
                    cursor.execute("SELECT NEXTVAL('padroes_subgrupo_codigo_seq')")
                    codigo_transitorio = f"PD_{cursor.fetchone()[0]:03d}"
                    cursor.execute(
                        "INSERT INTO padroes_subgrupo "
                        "(id_grupo, padrao_cod, padrao_nome, padrao_descr, funcao_detectora) "
                        "VALUES (%s, %s, %s, %s, NULL) RETURNING id_padrao",
                        (grupo, codigo_transitorio, nome, descricao),
                    )
                    return _linha_para_padrao(
                        self._selecionar_por_id(cursor, cursor.fetchone()[0])
                    )
        except ErroRepositorioPadrao:
            raise
        except psycopg.errors.UniqueViolation:
            raise ErroRepositorioPadrao(
                "PADRAO_DUPLICADO",
                "Já existe um padrão com o nome informado neste grupo.",
            ) from None
        except psycopg.Error:
            raise ErroRepositorioPadrao(
                "FALHA_CADASTRO", "Não foi possível cadastrar o padrão."
            ) from None

    def atualizar_funcao_detectora(
        self, id_padrao: int, funcao_detectora: str | None
    ) -> PadraoPersistido:
        identificador = _validar_id("id_padrao", id_padrao)
        funcao = _validar_funcao_detectora(funcao_detectora)
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "UPDATE padroes_subgrupo SET funcao_detectora = %s "
                        "WHERE id_padrao = %s RETURNING id_padrao",
                        (funcao, identificador),
                    )
                    if cursor.fetchone() is None:
                        raise ErroRepositorioPadrao(
                            "PADRAO_NAO_ENCONTRADO", "O padrão não foi encontrado.",
                            id_padrao=identificador,
                        )
                    return _linha_para_padrao(
                        self._selecionar_por_id(cursor, identificador)
                    )
        except ErroRepositorioPadrao:
            raise
        except psycopg.Error:
            raise ErroRepositorioPadrao(
                "FALHA_ATUALIZACAO", "Não foi possível atualizar o detector.",
                id_padrao=identificador,
            ) from None

    def atualizar_textos_por_id(
        self, id_padrao: int, padrao_nome: str, padrao_descr: str, id_grupo: int
    ) -> PadraoPersistido:
        identificador = _validar_id("id_padrao", id_padrao)
        grupo = _validar_id("id_grupo", id_grupo)
        nome = _validar_texto("padrao_nome", padrao_nome)
        descricao = _validar_texto("padrao_descr", padrao_descr)
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "UPDATE padroes_subgrupo SET id_grupo = %s, padrao_nome = %s, "
                        "padrao_descr = %s WHERE id_padrao = %s RETURNING id_padrao",
                        (grupo, nome, descricao, identificador),
                    )
                    if cursor.fetchone() is None:
                        raise ErroRepositorioPadrao(
                            "PADRAO_NAO_ENCONTRADO", "O padrão não foi encontrado.",
                            id_padrao=identificador,
                        )
                    return _linha_para_padrao(
                        self._selecionar_por_id(cursor, identificador)
                    )
        except ErroRepositorioPadrao:
            raise
        except psycopg.errors.ForeignKeyViolation:
            raise ErroRepositorioPadrao(
                "GRUPO_NAO_ENCONTRADO", "O grupo de padrões não foi encontrado.",
                id_padrao=identificador,
            ) from None
        except psycopg.errors.UniqueViolation:
            raise ErroRepositorioPadrao(
                "PADRAO_DUPLICADO",
                "Já existe um padrão com o nome informado neste grupo.",
                id_padrao=identificador,
            ) from None
        except psycopg.Error:
            raise ErroRepositorioPadrao(
                "FALHA_ATUALIZACAO", "Não foi possível atualizar o padrão.",
                id_padrao=identificador,
            ) from None

    def excluir_por_id(self, id_padrao: int) -> PadraoPersistido:
        identificador = _validar_id("id_padrao", id_padrao)
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    linha = self._selecionar_por_id(cursor, identificador)
                    if linha is None:
                        raise ErroRepositorioPadrao(
                            "PADRAO_NAO_ENCONTRADO", "O padrão não foi encontrado.",
                            id_padrao=identificador,
                        )
                    item = _linha_para_padrao(linha)
                    cursor.execute(
                        "DELETE FROM padroes_subgrupo WHERE id_padrao = %s",
                        (identificador,),
                    )
                    return item
        except ErroRepositorioPadrao:
            raise
        except psycopg.Error:
            raise ErroRepositorioPadrao(
                "FALHA_EXCLUSAO", "Não foi possível excluir o padrão.",
                id_padrao=identificador,
            ) from None

    def atualizar_estatistica_por_id(
        self, id_padrao: int, estatistica: EstatisticaPadrao, total_sorteios: int
    ) -> PadraoPersistido:
        identificador = _validar_id("id_padrao", id_padrao)
        if not isinstance(estatistica, EstatisticaPadrao):
            raise TypeError("A atualização exige uma EstatisticaPadrao.")
        if (
            isinstance(total_sorteios, bool)
            or not isinstance(total_sorteios, int)
            or total_sorteios < 0
        ):
            raise ValueError("total_sorteios deve ser um inteiro não negativo.")
        if estatistica.num_oco > total_sorteios:
            raise ValueError("As ocorrências não podem superar o total de sorteios.")
        percentual = (
            None if total_sorteios == 0 else
            (Decimal(estatistica.num_oco) * Decimal("100") / Decimal(total_sorteios))
            .quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
        )
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "UPDATE padroes_subgrupo SET num_oco = %s, total_sorteios = %s, "
                        "percentual_ocorrencia = %s, intervalo_medio = %s, "
                        "desv_padrao = %s WHERE id_padrao = %s RETURNING id_padrao",
                        (
                            estatistica.num_oco,
                            None if total_sorteios == 0 else total_sorteios,
                            percentual,
                            estatistica.intervalo_medio,
                            estatistica.desv_padrao,
                            identificador,
                        ),
                    )
                    if cursor.fetchone() is None:
                        raise ErroRepositorioPadrao(
                            "PADRAO_NAO_ENCONTRADO", "O padrão não está cadastrado.",
                            id_padrao=identificador,
                        )
                    return _linha_para_padrao(
                        self._selecionar_por_id(cursor, identificador)
                    )
        except ErroRepositorioPadrao:
            raise
        except psycopg.Error:
            raise ErroRepositorioPadrao(
                "FALHA_ATUALIZACAO",
                "Não foi possível atualizar a estatística do padrão.",
                id_padrao=identificador,
            ) from None

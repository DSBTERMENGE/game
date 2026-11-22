"""Persistência dos grupos conceituais de padrões por identificador."""

from dataclasses import dataclass
from typing import Any

import psycopg


# A coluna técnica permanece somente até a migração física da Etapa E.5.
COLUNAS_GRUPO = "id_grupo, grupo_cod, grupo_nome, grupo_descr"


class ErroRepositorioGrupoPadrao(RuntimeError):
    """Representa uma falha segura ao acessar grupos de padrões."""

    def __init__(self, codigo: str, mensagem: str, *, id_grupo: int | None = None):
        super().__init__(mensagem)
        self.codigo = codigo
        self.id_grupo = id_grupo


@dataclass(frozen=True, slots=True)
class GrupoPadraoPersistido:
    id_grupo: int
    grupo_nome: str
    grupo_descr: str


def _linha_para_grupo(linha: tuple[Any, ...]) -> GrupoPadraoPersistido:
    if len(linha) != 4:
        raise ValueError("A consulta de grupo deve retornar exatamente 4 colunas.")
    return GrupoPadraoPersistido(linha[0], linha[2], linha[3])


def _validar_id_grupo(id_grupo: int) -> int:
    if isinstance(id_grupo, bool) or not isinstance(id_grupo, int):
        raise TypeError("id_grupo deve ser inteiro.")
    if id_grupo <= 0:
        raise ValueError("id_grupo deve ser positivo.")
    return id_grupo


def _validar_texto_grupo(nome: str, valor: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{nome} deve ser um texto preenchido.")
    return valor.strip()


class RepositorioGruposPadroes:
    """Executa o CRUD usando exclusivamente a chave primária nas operações."""

    def __init__(self, conexao: psycopg.Connection) -> None:
        if not isinstance(conexao, psycopg.Connection):
            raise TypeError("O repositório exige uma conexão Psycopg válida.")
        self._conexao = conexao

    def listar(self) -> tuple[GrupoPadraoPersistido, ...]:
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        f"SELECT {COLUNAS_GRUPO} FROM padroes_grupo "
                        "ORDER BY grupo_nome, id_grupo"
                    )
                    return tuple(_linha_para_grupo(linha) for linha in cursor.fetchall())
        except psycopg.Error:
            raise ErroRepositorioGrupoPadrao(
                "FALHA_LISTAGEM", "Não foi possível listar os grupos de padrões."
            ) from None

    def criar(self, grupo_nome: str, grupo_descr: str) -> GrupoPadraoPersistido:
        nome = _validar_texto_grupo("grupo_nome", grupo_nome)
        descricao = _validar_texto_grupo("grupo_descr", grupo_descr)
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    # Compatibilidade transitória com o esquema anterior à E.5.
                    cursor.execute("SELECT NEXTVAL('padroes_grupo_codigo_seq')")
                    codigo_transitorio = f"PG_{cursor.fetchone()[0]:03d}"
                    cursor.execute(
                        "INSERT INTO padroes_grupo "
                        "(grupo_cod, grupo_nome, grupo_descr) VALUES (%s, %s, %s) "
                        f"RETURNING {COLUNAS_GRUPO}",
                        (codigo_transitorio, nome, descricao),
                    )
                    return _linha_para_grupo(cursor.fetchone())
        except psycopg.errors.UniqueViolation:
            raise ErroRepositorioGrupoPadrao(
                "GRUPO_DUPLICADO", "Já existe um grupo com o nome informado."
            ) from None
        except psycopg.Error:
            raise ErroRepositorioGrupoPadrao(
                "FALHA_CADASTRO", "Não foi possível cadastrar o grupo de padrões."
            ) from None

    def atualizar_textos_por_id(
        self, id_grupo: int, grupo_nome: str, grupo_descr: str
    ) -> GrupoPadraoPersistido:
        identificador = _validar_id_grupo(id_grupo)
        nome = _validar_texto_grupo("grupo_nome", grupo_nome)
        descricao = _validar_texto_grupo("grupo_descr", grupo_descr)
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "UPDATE padroes_grupo SET grupo_nome = %s, grupo_descr = %s "
                        "WHERE id_grupo = %s " f"RETURNING {COLUNAS_GRUPO}",
                        (nome, descricao, identificador),
                    )
                    linha = cursor.fetchone()
                    if linha is None:
                        raise ErroRepositorioGrupoPadrao(
                            "GRUPO_NAO_ENCONTRADO",
                            "O grupo de padrões não foi encontrado.",
                            id_grupo=identificador,
                        )
                    return _linha_para_grupo(linha)
        except ErroRepositorioGrupoPadrao:
            raise
        except psycopg.errors.UniqueViolation:
            raise ErroRepositorioGrupoPadrao(
                "GRUPO_DUPLICADO", "Já existe um grupo com o nome informado."
            ) from None
        except psycopg.Error:
            raise ErroRepositorioGrupoPadrao(
                "FALHA_ATUALIZACAO", "Não foi possível atualizar o grupo de padrões."
            ) from None

    def excluir_por_id(self, id_grupo: int) -> GrupoPadraoPersistido:
        identificador = _validar_id_grupo(id_grupo)
        try:
            with self._conexao.transaction():
                with self._conexao.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM padroes_grupo WHERE id_grupo = %s "
                        f"RETURNING {COLUNAS_GRUPO}",
                        (identificador,),
                    )
                    linha = cursor.fetchone()
                    if linha is None:
                        raise ErroRepositorioGrupoPadrao(
                            "GRUPO_NAO_ENCONTRADO",
                            "O grupo de padrões não foi encontrado.",
                            id_grupo=identificador,
                        )
                    return _linha_para_grupo(linha)
        except ErroRepositorioGrupoPadrao:
            raise
        except psycopg.errors.ForeignKeyViolation:
            raise ErroRepositorioGrupoPadrao(
                "GRUPO_EM_USO", "O grupo possui padrões e não pode ser excluído.",
                id_grupo=identificador,
            ) from None
        except psycopg.Error:
            raise ErroRepositorioGrupoPadrao(
                "FALHA_EXCLUSAO", "Não foi possível excluir o grupo de padrões.",
                id_grupo=identificador,
            ) from None

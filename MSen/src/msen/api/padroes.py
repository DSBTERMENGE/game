"""API CRUD do cadastro de padrões, com estatísticas protegidas."""

from decimal import Decimal
from typing import Callable

import psycopg
from flask import Blueprint, current_app, jsonify, request

from msen.config import ErroConfiguracaoBanco, carregar_configuracao_banco
from msen.database import (
    ErroConexaoBanco,
    ErroRepositorioPadrao,
    PadraoPersistido,
    RepositorioPadroes,
    abrir_conexao,
)
from msen.padroes import ErroResolucaoDetector, resolver_funcao_detectora


padroes_api = Blueprint("padroes_api", __name__)
CAMPOS_EDITAVEIS = frozenset({"padrao_nome", "padrao_descr", "id_grupo"})
CAMPOS_PROTEGIDOS = frozenset(
    {
        "id_padrao",
        "grupo_nome",
        "funcao_detectora",
        "num_oco",
        "intervalo_medio",
        "desv_padrao",
    }
)


class ErroEntradaPadrao(ValueError):
    """Representa conteúdo inválido recebido pelo CRUD de padrões."""

    def __init__(self, codigo: str, mensagem: str) -> None:
        """Cria um erro com código apropriado para a resposta HTTP."""

        super().__init__(mensagem)
        self.codigo = codigo


def listar_padroes_do_banco(
    id_grupo: int | None = None,
) -> tuple[PadraoPersistido, ...]:
    """Abre uma conexão curta e lista padrões, filtrando o grupo se informado."""

    with abrir_conexao(carregar_configuracao_banco()) as conexao:
        repositorio = RepositorioPadroes(conexao)
        return repositorio.listar() if id_grupo is None else repositorio.listar_por_grupo_id(id_grupo)


def criar_padrao_no_banco(
    nome: str, descricao: str, id_grupo: int
) -> PadraoPersistido:
    """Abre uma conexão curta e cria um padrão com código automático."""

    with abrir_conexao(carregar_configuracao_banco()) as conexao:
        return RepositorioPadroes(conexao).criar_por_grupo_id(nome, descricao, id_grupo)


def editar_padrao_no_banco(
    id_padrao: int, nome: str, descricao: str, id_grupo: int
) -> PadraoPersistido:
    """Abre uma conexão curta e altera grupo, nome e descrição do padrão."""

    with abrir_conexao(carregar_configuracao_banco()) as conexao:
        return RepositorioPadroes(conexao).atualizar_textos_por_id(
            id_padrao, nome, descricao, id_grupo
        )


def excluir_padrao_no_banco(id_padrao: int) -> PadraoPersistido:
    """Abre uma conexão curta e exclui o padrão sem reutilizar seu código."""

    with abrir_conexao(carregar_configuracao_banco()) as conexao:
        return RepositorioPadroes(conexao).excluir_por_id(id_padrao)


def atualizar_funcao_detectora_no_banco(
    id_padrao: int, funcao_detectora: str | None
) -> PadraoPersistido:
    """Altera a função detectora usando o identificador interno do padrão."""

    with abrir_conexao(carregar_configuracao_banco()) as conexao:
        return RepositorioPadroes(conexao).atualizar_funcao_detectora(
            id_padrao, funcao_detectora
        )


def _decimal_texto(valor: Decimal | None) -> str | None:
    return None if valor is None else format(valor, "f")


def serializar_padrao(padrao: PadraoPersistido) -> dict[str, object]:
    """Converte uma linha persistida no contrato JSON do frontend."""

    try:
        resolver_funcao_detectora(padrao.funcao_detectora)
        detector_implementado = True
    except ErroResolucaoDetector:
        detector_implementado = False
    return {
        "id_padrao": padrao.id_padrao,
        "id_grupo": padrao.id_grupo,
        "grupo_nome": padrao.grupo_nome,
        "padrao_nome": padrao.padrao_nome,
        "padrao_descr": padrao.padrao_descr,
        "funcao_detectora": padrao.funcao_detectora,
        "num_oco": padrao.num_oco,
        "intervalo_medio": _decimal_texto(padrao.intervalo_medio),
        "desv_padrao": _decimal_texto(padrao.desv_padrao),
        "detector_implementado": detector_implementado,
    }


def _erro(codigo: str, mensagem: str, status: int):
    return jsonify(erro={"codigo": codigo, "mensagem": mensagem}), status


def _dados_da_requisicao() -> tuple[str, str, int]:
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        raise ErroEntradaPadrao("JSON_INVALIDO", "O corpo deve ser um objeto JSON.")

    protegidos = CAMPOS_PROTEGIDOS.intersection(dados)
    if protegidos:
        raise ErroEntradaPadrao(
            "CAMPOS_PROTEGIDOS",
            "Identificadores, nomes derivados e estatísticas são controlados pelo sistema.",
        )
    desconhecidos = set(dados).difference(CAMPOS_EDITAVEIS)
    if desconhecidos:
        raise ErroEntradaPadrao(
            "CAMPOS_DESCONHECIDOS", "O corpo contém campos não reconhecidos."
        )

    nome = dados.get("padrao_nome")
    descricao = dados.get("padrao_descr")
    id_grupo = dados.get("id_grupo")
    if not isinstance(nome, str) or not nome.strip():
        raise ErroEntradaPadrao(
            "NOME_INVALIDO", "O nome do padrão deve ser preenchido."
        )
    if len(nome.strip()) > 200:
        raise ErroEntradaPadrao(
            "NOME_INVALIDO", "O nome do padrão aceita no máximo 200 caracteres."
        )
    if not isinstance(descricao, str) or not descricao.strip():
        raise ErroEntradaPadrao(
            "DESCRICAO_INVALIDA", "A descrição do padrão deve ser preenchida."
        )
    if len(descricao.strip()) > 4_000:
        raise ErroEntradaPadrao(
            "DESCRICAO_INVALIDA",
            "A descrição do padrão aceita no máximo 4.000 caracteres.",
        )
    if isinstance(id_grupo, bool) or not isinstance(id_grupo, int) or id_grupo <= 0:
        raise ErroEntradaPadrao(
            "GRUPO_INVALIDO", "O grupo do padrão deve ser informado."
        )
    return nome.strip(), descricao.strip(), id_grupo


def _funcao_da_requisicao() -> str | None:
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict) or set(dados) != {"funcao_detectora"}:
        raise ErroEntradaPadrao(
            "JSON_INVALIDO",
            "Informe somente o campo funcao_detectora como texto ou nulo.",
        )
    funcao = dados["funcao_detectora"]
    if funcao is None:
        return None
    if not isinstance(funcao, str) or not funcao.strip() or len(funcao.strip()) > 500:
        raise ErroEntradaPadrao(
            "FUNCAO_INVALIDA",
            "A função detectora deve ser um texto preenchido de até 500 caracteres.",
        )
    normalizada = funcao.strip()
    resolver_funcao_detectora(normalizada)
    return normalizada


def _tratar_erro_repositorio(erro: ErroRepositorioPadrao):
    if erro.codigo == "PADRAO_NAO_ENCONTRADO":
        return _erro(erro.codigo, "O padrão não foi encontrado.", 404)
    if erro.codigo == "GRUPO_NAO_ENCONTRADO":
        return _erro(erro.codigo, "O grupo de padrões não foi encontrado.", 404)
    if erro.codigo in {"PADRAO_DUPLICADO", "CADASTRO_CONFLITANTE"}:
        return _erro("PADRAO_DUPLICADO", "Já existe um padrão com esse nome.", 409)
    return _erro(
        "BANCO_INDISPONIVEL", "Não foi possível concluir a operação.", 503
    )


@padroes_api.get("/api/padroes")
def listar_padroes():
    """Lista cadastro, estatísticas e disponibilidade dos detectores."""

    try:
        id_grupo_texto = request.args.get("id_grupo")
        id_grupo = None
        if id_grupo_texto is not None:
            try:
                id_grupo = int(id_grupo_texto)
            except ValueError:
                raise ErroEntradaPadrao("GRUPO_INVALIDO", "id_grupo deve ser inteiro positivo.") from None
            if id_grupo <= 0:
                raise ErroEntradaPadrao("GRUPO_INVALIDO", "id_grupo deve ser inteiro positivo.")
        servico: Callable[..., tuple[PadraoPersistido, ...]] = current_app.config[
            "LISTAR_PADROES"
        ]
        itens = servico() if id_grupo is None else servico(id_grupo)
    except ErroEntradaPadrao as erro:
        return _erro(erro.codigo, str(erro), 400)
    except (
        ErroConfiguracaoBanco,
        ErroConexaoBanco,
        ErroRepositorioPadrao,
        psycopg.Error,
    ):
        return _erro(
            "BANCO_INDISPONIVEL", "Não foi possível consultar os padrões.", 503
        )
    padroes = [serializar_padrao(item) for item in itens]
    return jsonify(padroes=padroes, total=len(padroes))


@padroes_api.post("/api/padroes")
def criar_padrao():
    """Cria um cadastro textual com código automático e estatísticas nulas."""

    try:
        nome, descricao, id_grupo = _dados_da_requisicao()
        servico = current_app.config["CRIAR_PADRAO"]
        criado = servico(nome, descricao, id_grupo)
    except ErroEntradaPadrao as erro:
        return _erro(erro.codigo, str(erro), 400)
    except ErroRepositorioPadrao as erro:
        return _tratar_erro_repositorio(erro)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro(
            "BANCO_INDISPONIVEL", "Não foi possível cadastrar o padrão.", 503
        )
    return jsonify(padrao=serializar_padrao(criado)), 201


@padroes_api.put("/api/padroes/<int:id_padrao>")
def editar_padrao(id_padrao: int):
    """Edita grupo, nome e descrição do código informado."""

    try:
        nome, descricao, id_grupo = _dados_da_requisicao()
        servico = current_app.config["EDITAR_PADRAO"]
        editado = servico(id_padrao, nome, descricao, id_grupo)
    except ErroEntradaPadrao as erro:
        return _erro(erro.codigo, str(erro), 400)
    except ErroRepositorioPadrao as erro:
        return _tratar_erro_repositorio(erro)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro(
            "BANCO_INDISPONIVEL", "Não foi possível atualizar o padrão.", 503
        )
    return jsonify(padrao=serializar_padrao(editado))


@padroes_api.delete("/api/padroes/<int:id_padrao>")
def excluir_padrao(id_padrao: int):
    """Exclui o padrão indicado; a confirmação visual pertence ao frontend."""

    try:
        servico = current_app.config["EXCLUIR_PADRAO"]
        excluido = servico(id_padrao)
    except ErroEntradaPadrao as erro:
        return _erro(erro.codigo, str(erro), 400)
    except ErroRepositorioPadrao as erro:
        return _tratar_erro_repositorio(erro)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro(
            "BANCO_INDISPONIVEL", "Não foi possível excluir o padrão.", 503
        )
    return jsonify(padrao=serializar_padrao(excluido), mensagem="Padrão excluído.")


@padroes_api.put("/api/padroes/id/<int:id_padrao>/funcao-detectora")
def atualizar_funcao_detectora(id_padrao: int):
    """Define ou remove a função detectora do padrão identificado pelo ID."""

    try:
        funcao = _funcao_da_requisicao()
        servico = current_app.config["ATUALIZAR_FUNCAO_DETECTORA"]
        atualizado = servico(id_padrao, funcao)
    except (ErroEntradaPadrao, ErroResolucaoDetector) as erro:
        return _erro(erro.codigo, str(erro), 400)
    except ErroRepositorioPadrao as erro:
        return _tratar_erro_repositorio(erro)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro(
            "BANCO_INDISPONIVEL",
            "Não foi possível atualizar a função detectora.",
            503,
        )
    return jsonify(padrao=serializar_padrao(atualizado))

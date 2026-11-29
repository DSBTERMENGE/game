"""Rotas de consulta e importação dos resultados."""

from dataclasses import asdict, replace
from datetime import date
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Callable

import psycopg
from flask import Blueprint, current_app, jsonify, request

from msen.config import ErroConfiguracaoBanco, carregar_configuracao_banco
from msen.database import (
    ErroConexaoBanco,
    ErroRepositorioResultado,
    RepositorioResultados,
    ResultadoPersistido,
    abrir_conexao,
)
from msen.importacao import ErroLeituraExcel
from msen.geometria import (
    calcular_area_e_centro_gravidade,
    calcular_extensao_aberta,
    calcular_poligono2,
    calcular_perimetro_fechado,
    construir_vertices,
)
from msen.modelos import ErroValidacaoResultado, ResultadoEntrada
from msen.services import (
    RelatorioImportacaoBanco,
    editar_resultado,
    importar_planilha_no_banco,
    incluir_resultado,
)
from msen.services.cliente_resultados_caixa import ErroConsultaResultadosCaixa
from msen.services.diagnostico_resultados_caixa import (
    CAIXA_INDISPONIVEL,
    DiagnosticoAtualizacaoResultados,
    diagnosticar_atualizacao_resultados,
)
from msen.services.sincronizacao_resultados_caixa import (
    ErroSincronizacaoResultados,
    RelatorioSincronizacaoResultados,
    sincronizar_resultados_caixa,
)


resultados_api = Blueprint("resultados_api", __name__)


def listar_resultados_do_banco() -> tuple[ResultadoPersistido, ...]:
    """Abre a conexão somente durante a consulta e devolve todo o histórico."""

    configuracao = carregar_configuracao_banco()
    with abrir_conexao(configuracao) as conexao:
        return RepositorioResultados(conexao).listar(limite=10_000)


def buscar_resultado_do_banco(numero_ap: int) -> ResultadoPersistido | None:
    """Busca um concurso para calcular sua geometria somente quando solicitada."""

    configuracao = carregar_configuracao_banco()
    with abrir_conexao(configuracao) as conexao:
        return RepositorioResultados(conexao).buscar_por_numero_ap(numero_ap)


def importar_resultados_no_banco(caminho: str | Path) -> RelatorioImportacaoBanco:
    """Importa uma planilha usando uma conexão curta e transacional."""

    configuracao = carregar_configuracao_banco()
    with abrir_conexao(configuracao) as conexao:
        return importar_planilha_no_banco(conexao, caminho)


def incluir_resultado_no_banco(entrada: ResultadoEntrada) -> ResultadoPersistido:
    configuracao = carregar_configuracao_banco()
    with abrir_conexao(configuracao) as conexao:
        return incluir_resultado(conexao, entrada)


def editar_resultado_no_banco(entrada: ResultadoEntrada) -> ResultadoPersistido:
    configuracao = carregar_configuracao_banco()
    with abrir_conexao(configuracao) as conexao:
        return editar_resultado(conexao, entrada)


def diagnosticar_atualizacao_resultados_no_banco() -> DiagnosticoAtualizacaoResultados:
    configuracao = carregar_configuracao_banco()
    with abrir_conexao(configuracao) as conexao:
        return diagnosticar_atualizacao_resultados(conexao)


def sincronizar_resultados_caixa_no_banco() -> RelatorioSincronizacaoResultados:
    configuracao = carregar_configuracao_banco()
    with abrir_conexao(configuracao) as conexao:
        return sincronizar_resultados_caixa(conexao)


def _decimal_texto(valor: Decimal) -> str:
    return format(valor, "f")


def _fracao_texto(valor: Fraction) -> str:
    return format(Decimal(valor.numerator) / Decimal(valor.denominator), ".12f")


def _ponto_json(ponto) -> dict[str, str]:
    return {"x": _fracao_texto(ponto.x), "y": _fracao_texto(ponto.y)}


@lru_cache(maxsize=10_000)
def _analise_geometrica_json(dezenas: tuple[int, ...]) -> dict[str, object]:
    """Calcula uma geometria determinística e a reutiliza nas próximas consultas."""

    geometria = calcular_area_e_centro_gravidade(dezenas)
    poligono_2 = calcular_poligono2(dezenas)
    return {
        "vertices": [_ponto_json(ponto) for ponto in construir_vertices(dezenas)],
        "regioes": [
            [_ponto_json(ponto) for ponto in regiao.vertices]
            for regiao in geometria.regioes
        ],
        "quantidade_regioes": len(geometria.regioes),
        "extensao_aberta": _decimal_texto(calcular_extensao_aberta(dezenas)),
        "perimetro_fechado": _decimal_texto(calcular_perimetro_fechado(dezenas)),
        "area_total": _fracao_texto(geometria.area_total),
        "centro_gravidade": (
            None
            if geometria.centro_gravidade is None
            else _ponto_json(geometria.centro_gravidade)
        ),
        "poligono_2": (
            None
            if poligono_2 is None
            else {
                "dezenas": list(poligono_2.dezenas),
                "vertices": [_ponto_json(ponto) for ponto in poligono_2.vertices],
                "area": _fracao_texto(poligono_2.area),
                "centro_gravidade": _ponto_json(poligono_2.centro_gravidade),
            }
        ),
    }


def serializar_resultado(
    persistido: ResultadoPersistido, *, incluir_geometria: bool = True
) -> dict[str, object]:
    resultado = persistido.resultado
    serializado = {
        "id_resultado": persistido.id_resultado,
        "data_resultado": resultado.data_resultado.isoformat(),
        "numero_ap": resultado.numero_ap,
        "dezenas": list(resultado.resultados),
        "res_01": resultado.res_01,
        "res_02": resultado.res_02,
        "res_03": resultado.res_03,
        "res_04": resultado.res_04,
        "res_05": resultado.res_05,
        "res_06": resultado.res_06,
        "soma_res": resultado.soma_res,
        "media_aritmetica_res": _decimal_texto(resultado.media_aritmetica_res),
        "mediana_res": _decimal_texto(resultado.mediana_res),
        "desvio_padrao_media": _decimal_texto(resultado.desvio_padrao_media),
        "media_coordenada_x": _decimal_texto(resultado.media_coordenada_x),
        "media_coordenada_y": _decimal_texto(resultado.media_coordenada_y),
        "versao_calculo": resultado.versao_calculo,
    }
    if incluir_geometria:
        serializado["analise_geometrica"] = _analise_geometrica_json(
            resultado.resultados
        )
    return serializado


@resultados_api.get("/api/resultados")
def listar_resultados():
    servico: Callable[[], tuple[ResultadoPersistido, ...]] = current_app.config[
        "LISTAR_RESULTADOS"
    ]
    try:
        persistidos = tuple(sorted(servico(), key=lambda item: item.numero_ap))
    except (
        ErroConfiguracaoBanco,
        ErroConexaoBanco,
        ErroRepositorioResultado,
        psycopg.Error,
    ):
        return jsonify(
            erro={
                "codigo": "BANCO_INDISPONIVEL",
                "mensagem": "Não foi possível consultar os resultados.",
            }
        ), 503

    incluir_geometria = request.args.get("incluir_geometria", "1") != "0"
    resultados = [
        serializar_resultado(item, incluir_geometria=incluir_geometria)
        for item in persistidos
    ]
    return jsonify(resultados=resultados, total=len(resultados))


@resultados_api.get("/api/resultados/<int:numero_ap>/geometria")
def consultar_geometria(numero_ap: int):
    """Calcula sob demanda a geometria de um concurso existente."""

    servico: Callable[[int], ResultadoPersistido | None] = current_app.config[
        "BUSCAR_RESULTADO"
    ]
    try:
        persistido = servico(numero_ap)
    except (
        ErroConfiguracaoBanco,
        ErroConexaoBanco,
        ErroRepositorioResultado,
        psycopg.Error,
    ):
        return _erro(
            "BANCO_INDISPONIVEL", "Não foi possível consultar o resultado.", 503
        )
    if persistido is None:
        return _erro("RESULTADO_NAO_ENCONTRADO", "O resultado não foi encontrado.", 404)
    return jsonify(
        numero_ap=persistido.numero_ap,
        analise_geometrica=_analise_geometrica_json(
            persistido.resultado.resultados
        ),
    )


@resultados_api.get("/api/resultados/manchas")
def consultar_pontos_das_manchas():
    """Fornece somente os pontos históricos necessários às manchas do Painel."""

    servico: Callable[[], tuple[ResultadoPersistido, ...]] = current_app.config[
        "LISTAR_RESULTADOS"
    ]
    try:
        persistidos = tuple(sorted(servico(), key=lambda item: item.numero_ap))
    except (ErroConfiguracaoBanco, ErroConexaoBanco, ErroRepositorioResultado, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível consultar as manchas.", 503)

    pontos = []
    for persistido in persistidos:
        analise = _analise_geometrica_json(persistido.resultado.resultados)
        pontos.append({
            "numero_ap": persistido.numero_ap,
            "centro_gravidade_1": analise["centro_gravidade"],
            "centro_gravidade_2": (
                None if analise["poligono_2"] is None
                else analise["poligono_2"]["centro_gravidade"]
            ),
        })
    return jsonify(pontos=pontos, total=len(pontos))


def _erro(codigo: str, mensagem: str, status: int):
    return jsonify(erro={"codigo": codigo, "mensagem": mensagem}), status


def _data_iso(valor: date | None) -> str | None:
    return None if valor is None else valor.isoformat()


def _resultado_essencial(resultado: ResultadoEntrada | None):
    if resultado is None:
        return None
    return {
        "numero": resultado.numero_ap,
        "data": resultado.data_resultado.isoformat(),
        "dezenas": list(resultado.resultados),
    }


def serializar_diagnostico_atualizacao(
    diagnostico: DiagnosticoAtualizacaoResultados,
) -> dict[str, object]:
    return {
        "estado": diagnostico.estado,
        "atualizado": diagnostico.atualizado,
        "mensagem": diagnostico.mensagem,
        "ultimo_local": _resultado_essencial(diagnostico.ultimo_local),
        "ultimo_caixa": _resultado_essencial(diagnostico.ultimo_caixa),
        "proximo_concurso_caixa": diagnostico.proximo_concurso_caixa,
        "data_proximo_concurso_caixa": _data_iso(
            diagnostico.data_proximo_concurso_caixa
        ),
        "primeiro_concurso_pendente": diagnostico.primeiro_concurso_pendente,
        "ultimo_concurso_pendente": diagnostico.ultimo_concurso_pendente,
        "quantidade_pendente": diagnostico.quantidade_pendente,
    }


@resultados_api.get("/api/resultados/atualizacao")
def diagnosticar_atualizacao_resultados_api():
    servico: Callable[[], DiagnosticoAtualizacaoResultados] = current_app.config[
        "DIAGNOSTICAR_ATUALIZACAO_RESULTADOS"
    ]
    try:
        diagnostico = servico()
    except (
        ErroConfiguracaoBanco,
        ErroConexaoBanco,
        ErroRepositorioResultado,
        psycopg.Error,
    ):
        return _erro(
            "DIAGNOSTICO_INDISPONIVEL",
            "Não foi possível verificar a atualização dos resultados.",
            503,
        )
    status = 503 if diagnostico.estado == CAIXA_INDISPONIVEL else 200
    return jsonify(diagnostico=serializar_diagnostico_atualizacao(diagnostico)), status


@resultados_api.post("/api/resultados/atualizacao")
def sincronizar_resultados_caixa_api():
    servico: Callable[[], RelatorioSincronizacaoResultados] = current_app.config[
        "SINCRONIZAR_RESULTADOS_CAIXA"
    ]
    try:
        relatorio = servico()
    except ErroConsultaResultadosCaixa:
        return _erro(
            "CAIXA_INDISPONIVEL",
            "Não foi possível consultar os resultados oficiais da Caixa.",
            503,
        )
    except ErroSincronizacaoResultados as erro:
        return _erro("SINCRONIZACAO_NAO_PERMITIDA", str(erro), 409)
    except (
        ErroConfiguracaoBanco,
        ErroConexaoBanco,
        ErroRepositorioResultado,
        psycopg.Error,
    ):
        return _erro(
            "SINCRONIZACAO_INDISPONIVEL",
            "Não foi possível atualizar os resultados. Nenhuma alteração parcial foi confirmada.",
            503,
        )

    mensagem = (
        "Os resultados já estavam atualizados."
        if relatorio.ja_estava_atualizado
        else (
            f"Atualização concluída: {relatorio.quantidade_inserida} concurso(s) "
            "inserido(s)."
        )
    )
    return jsonify(mensagem=mensagem, relatorio=asdict(relatorio))


@resultados_api.post("/api/resultados/importar")
def importar_resultados():
    arquivo = request.files.get("arquivo")
    if arquivo is None or not arquivo.filename:
        return _erro("ARQUIVO_AUSENTE", "Selecione uma planilha XLSX.", 400)

    nome_original = Path(arquivo.filename).name
    if Path(nome_original).suffix.casefold() != ".xlsx":
        return _erro(
            "FORMATO_NAO_SUPORTADO",
            "A fonte deve ser uma planilha no formato .xlsx.",
            415,
        )

    servico: Callable[[str | Path], RelatorioImportacaoBanco] = current_app.config[
        "IMPORTAR_RESULTADOS"
    ]
    try:
        with TemporaryDirectory(prefix="msen-upload-") as pasta:
            temporario = Path(pasta) / "fonte.xlsx"
            arquivo.save(temporario)
            if temporario.stat().st_size == 0:
                return _erro("ARQUIVO_VAZIO", "A planilha enviada está vazia.", 400)
            relatorio = servico(temporario)
    except ErroLeituraExcel as erro:
        return _erro(erro.codigo, str(erro), 422)
    except (
        ErroConfiguracaoBanco,
        ErroConexaoBanco,
        ErroRepositorioResultado,
        psycopg.Error,
    ):
        return _erro(
            "IMPORTACAO_INDISPONIVEL",
            "Não foi possível armazenar os resultados. Nenhuma alteração parcial foi confirmada.",
            503,
        )

    relatorio = replace(relatorio, arquivo=nome_original)
    return jsonify(
        mensagem=f"Importação concluída: {relatorio.inseridas} resultado(s) inserido(s).",
        relatorio=asdict(relatorio),
    ), 200


def _entrada_json(numero_url: int | None = None) -> ResultadoEntrada:
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        raise ErroValidacaoResultado(
            "JSON_INVALIDO", "O corpo deve ser um objeto JSON.", campo="corpo"
        )

    numero_corpo = dados.get("numero_ap")
    if numero_url is not None:
        if numero_corpo is not None and numero_corpo != numero_url:
            raise ErroValidacaoResultado(
                "NUMERO_AP_DIVERGENTE",
                "O número da URL deve ser igual ao número informado no corpo.",
                campo="numero_ap",
                valor=numero_corpo,
            )
        numero_corpo = numero_url

    dezenas = dados.get("dezenas")
    if dezenas is None and any(f"res_{indice:02d}" in dados for indice in range(1, 7)):
        dezenas = [dados.get(f"res_{indice:02d}") for indice in range(1, 7)]

    data = dados.get("data_resultado")
    if isinstance(data, str):
        partes = data.strip().split("-")
        if len(partes) == 3 and all(parte.isdigit() for parte in partes):
            data = "/".join(reversed(partes))

    return ResultadoEntrada.criar(
        data_resultado=data,
        numero_ap=numero_corpo,
        resultados=dezenas,
    )


def _executar_gravacao(
    servico: Callable[[ResultadoEntrada], ResultadoPersistido],
    entrada: ResultadoEntrada,
):
    try:
        persistido = servico(entrada)
    except ErroRepositorioResultado as erro:
        if erro.codigo == "RESULTADO_DUPLICADO":
            return _erro(erro.codigo, "O concurso já está cadastrado.", 409)
        if erro.codigo == "RESULTADO_NAO_ENCONTRADO":
            return _erro(erro.codigo, "O concurso não foi encontrado.", 404)
        return _erro(
            "GRAVACAO_INDISPONIVEL",
            "Não foi possível salvar o resultado. Nenhuma alteração parcial foi confirmada.",
            503,
        )
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro(
            "GRAVACAO_INDISPONIVEL",
            "Não foi possível salvar o resultado. Nenhuma alteração parcial foi confirmada.",
            503,
        )
    return jsonify(resultado=serializar_resultado(persistido))


@resultados_api.post("/api/resultados")
def incluir_resultado_api():
    try:
        entrada = _entrada_json()
    except ErroValidacaoResultado as erro:
        return _erro(erro.codigo, str(erro), 400)
    servico = current_app.config["INCLUIR_RESULTADO"]
    resposta = _executar_gravacao(servico, entrada)
    if isinstance(resposta, tuple):
        return resposta
    return resposta, 201


@resultados_api.put("/api/resultados/<int:numero_ap>")
def editar_resultado_api(numero_ap: int):
    try:
        entrada = _entrada_json(numero_ap)
    except ErroValidacaoResultado as erro:
        status = 409 if erro.codigo == "NUMERO_AP_DIVERGENTE" else 400
        return _erro(erro.codigo, str(erro), status)
    servico = current_app.config["EDITAR_RESULTADO"]
    return _executar_gravacao(servico, entrada)

"""API dos parâmetros operacionais da futura Integração CEF."""

from flask import Blueprint, current_app, jsonify, request, send_file
from io import BytesIO
from pathlib import Path
from datetime import datetime
import psycopg

from msen.config import ErroConfiguracaoBanco, carregar_configuracao_banco
from msen.database.connection import ErroConexaoBanco, abrir_conexao
from msen.database.integracao_cef_repository import (
    ParametrosIntegracaoCefPersistidos,
    ErroRepositorioIntegracaoCef,
    RepositorioIntegracaoCef,
)
from msen.database.remessas_integracao_cef_repository import (
    RepositorioRemessasIntegracaoCef,
)
from msen.database.conferencia_integracao_cef_repository import (
    RepositorioConferenciaIntegracaoCef,
)
from msen.services.conferencia_integracao_cef import ErroConferenciaIntegracaoCef
from msen.services.relatorio_integracao_cef import gerar_pdf_conferencia, gerar_pdf_envios_cef
from msen.services.automacao_portal_cef import (
    ErroAutomacaoPortalCef,
    avaliar_prontidao_modo_real,
)
from msen.services.sessao_playwright_cef import executar_sessao_assistida
from dataclasses import asdict
from msen.services.integracao_cef import (
    ErroParametrosIntegracaoCef,
    calcular_custo_concurso_integracao_cef,
    validar_parametros_integracao_cef,
)
from msen.services.remessas_integracao_cef import ErroRemessaIntegracaoCef
from msen.services.validacao_envio_cef import validar_pre_envio_cef
from msen.services.adaptador_playwright_cef import CargaRemessaPortalCef
from msen.services.comprovante_cef import extrair_texto_pdf, interpretar_comprovante_cef


integracao_cef_api = Blueprint("integracao_cef_api", __name__)


def _repositorio():
    return abrir_conexao(carregar_configuracao_banco())


def consultar_parametros_integracao_cef_no_banco():
    with _repositorio() as conexao:
        return RepositorioIntegracaoCef(conexao).consultar()


def salvar_parametros_integracao_cef_no_banco(dados):
    with _repositorio() as conexao:
        return RepositorioIntegracaoCef(conexao).salvar(dados)


def calcular_custo_concurso_integracao_cef_no_banco(id_lote_jogos: int):
    with _repositorio() as conexao:
        parametros = RepositorioIntegracaoCef(conexao).consultar()
        if parametros is None:
            raise ErroParametrosIntegracaoCef(
                "PARAMETROS_AUSENTES", "Informe os parâmetros operacionais antes do cálculo."
            )
        lote = RepositorioRemessasIntegracaoCef(conexao).consultar_lote_elegivel(
            id_lote_jogos
        )
    return {
        **lote,
        **calcular_custo_concurso_integracao_cef(
            lote["quantidade_combinacoes"], parametros
        ),
    }


def preparar_remessas_simuladas_no_banco(id_lote_jogos: int):
    with _repositorio() as conexao:
        parametros = RepositorioIntegracaoCef(conexao).consultar()
        if parametros is None:
            raise ErroRemessaIntegracaoCef(
                "PARAMETROS_AUSENTES", "Informe os parâmetros operacionais antes da simulação."
            )
        return RepositorioRemessasIntegracaoCef(conexao).preparar_simulacao(
            id_lote_jogos, parametros
        )


def listar_remessas_simuladas_no_banco(id_lote_jogos: int):
    with _repositorio() as conexao:
        return RepositorioRemessasIntegracaoCef(conexao).listar(id_lote_jogos)


def listar_lotes_elegiveis_integracao_cef_no_banco():
    with _repositorio() as conexao:
        return RepositorioRemessasIntegracaoCef(conexao).listar_lotes_elegiveis()


def validar_pre_envio_integracao_cef_no_banco(id_lote_jogos: int):
    with _repositorio() as conexao:
        parametros = RepositorioIntegracaoCef(conexao).consultar()
        lote = RepositorioRemessasIntegracaoCef(conexao).consultar_resumo_pre_envio(
            id_lote_jogos
        )
    pasta = Path(current_app.config["PASTA_COMPROVANTES_CEF"])
    return validar_pre_envio_cef(parametros, lote, pasta)


def preparar_grupos_envio_cef_no_banco(id_lote_jogos: int):
    with _repositorio() as conexao:
        parametros = RepositorioIntegracaoCef(conexao).consultar()
        pendentes = RepositorioRemessasIntegracaoCef(conexao).listar_combinacoes_pendentes(
            id_lote_jogos
        )
    if parametros is None:
        raise ErroRemessaIntegracaoCef(
            "PARAMETROS_AUSENTES", "Informe os parâmetros operacionais antes do envio."
        )
    preco = next(
        (item.valor_aposta for item in parametros.precos if item.quantidade_dezenas == 6),
        None,
    )
    if preco is None:
        raise ErroRemessaIntegracaoCef(
            "PRECO_SEIS_AUSENTE", "Informe o preço da aposta de seis dezenas."
        )
    maximo = parametros.maximo_jogos_remessa
    grupos = []
    for inicio in range(0, len(pendentes), maximo):
        itens = pendentes[inicio:inicio + maximo]
        numero_grupo = len(grupos) + 1
        grupos.append({
            "numero": numero_grupo,
            "ordens": tuple(item["ordem_jogo"] for item in itens),
            "parametros": parametros,
            "carga": CargaRemessaPortalCef(
                id_remessa=-numero_grupo,
                modo="REAL",
                estado="VALIDADA",
                quantidade_combinacoes=len(itens),
                custo_previsto=preco * len(itens),
                combinacoes=tuple(item["dezenas"] for item in itens),
            ),
        })
    return tuple(grupos)


def executar_grupo_envio_cef(grupo, notificar):
    resultado = executar_sessao_assistida(
        grupo["carga"], grupo["parametros"], notificar
    )
    return {"confirmado": False, "resultado": resultado}


def registrar_confirmacao_grupo_cef_no_banco(id_lote_jogos, grupo, dados):
    if not isinstance(dados, dict):
        raise ErroRemessaIntegracaoCef(
            "CONFIRMACAO_INVALIDA", "A confirmação da CEF possui formato inválido."
        )
    apostas = dados.get("apostas")
    if not isinstance(apostas, list):
        raise ErroRemessaIntegracaoCef(
            "CONFIRMACAO_INVALIDA", "Informe as apostas confirmadas pela CEF."
        )
    ordens_recebidas = {item.get("ordem_jogo") for item in apostas if isinstance(item, dict)}
    if ordens_recebidas != set(grupo["ordens"]) or len(apostas) != len(grupo["ordens"]):
        raise ErroRemessaIntegracaoCef(
            "GRUPO_CONFIRMADO_DIVERGENTE",
            "A confirmação da CEF não corresponde exatamente ao grupo atual.",
        )
    try:
        data_envio = datetime.fromisoformat(str(dados.get("data_envio") or "").replace("Z", "+00:00"))
    except ValueError:
        data_envio = None
    with _repositorio() as conexao:
        return RepositorioRemessasIntegracaoCef(conexao).registrar_confirmacao_apostas(
            id_lote_jogos,
            apostas,
            dados.get("codigo_operacao"),
            data_envio,
            dados.get("caminho_comprovante"),
            dados.get("hash_comprovante"),
        )


def processar_comprovante_grupo_cef(id_lote_jogos, grupo, conteudo, pasta):
    texto = extrair_texto_pdf(conteudo)
    comprovante = interpretar_comprovante_cef(texto, grupo, conteudo)
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    operacao_segura = "".join(
        caractere for caractere in comprovante.codigo_operacao
        if caractere.isalnum() or caractere in "-_"
    )[:80]
    destino = pasta / (
        f"lote-{id_lote_jogos}-operacao-{operacao_segura}-"
        f"{comprovante.hash_sha256[:12]}.pdf"
    )
    if destino.exists() and destino.read_bytes() != conteudo:
        raise ErroRemessaIntegracaoCef(
            "COMPROVANTE_CONFLITANTE", "Já existe outro comprovante com esta identificação."
        )
    destino.write_bytes(conteudo)
    return {
        "codigo_operacao": comprovante.codigo_operacao,
        "data_envio": comprovante.data_envio.isoformat(),
        "apostas": list(comprovante.apostas),
        "caminho_comprovante": str(destino),
        "hash_comprovante": comprovante.hash_sha256,
    }


def consultar_relatorio_envios_cef_no_banco(id_lote_jogos):
    with _repositorio() as conexao:
        return RepositorioRemessasIntegracaoCef(conexao).consultar_relatorio_envios(
            id_lote_jogos
        )


def avancar_remessa_simulada_no_banco(id_remessa: int):
    with _repositorio() as conexao:
        return RepositorioRemessasIntegracaoCef(conexao).avancar_simulacao(id_remessa)


def executar_preenchimento_simulado_no_banco(id_remessa: int):
    with _repositorio() as conexao:
        return RepositorioRemessasIntegracaoCef(conexao).executar_preenchimento_simulado(
            id_remessa
        )


def confirmar_remessa_simulada_no_banco(id_remessa: int):
    with _repositorio() as conexao:
        return RepositorioRemessasIntegracaoCef(conexao).confirmar_simulacao(id_remessa)


def criar_fotografia_real_no_banco(id_remessa_origem: int):
    with _repositorio() as conexao:
        parametros = RepositorioIntegracaoCef(conexao).consultar()
        if parametros is None:
            raise ErroRemessaIntegracaoCef(
                "PARAMETROS_AUSENTES",
                "Informe os parâmetros operacionais antes da fotografia real.",
            )
        return RepositorioRemessasIntegracaoCef(conexao).criar_fotografia_real(
            id_remessa_origem, parametros
        )


def executar_remessa_real_no_banco(id_remessa: int, notificar):
    preenchimento_concluido = False
    try:
        with _repositorio() as conexao:
            parametros = RepositorioIntegracaoCef(conexao).consultar()
            if parametros is None or not avaliar_prontidao_modo_real(parametros).pronto:
                raise ErroRemessaIntegracaoCef(
                    "MODO_REAL_NAO_PRONTO", "Os parâmetros do modo real não estão prontos."
                )
            repositorio = RepositorioRemessasIntegracaoCef(conexao)
            carga = repositorio.carregar_para_adaptador(id_remessa)
            repositorio.iniciar_preenchimento_real(id_remessa)
        def registrar_etapa(estado, resultado=None):
            nonlocal preenchimento_concluido
            if estado == "PRONTA_PARA_SALVAR_CARRINHO" and not preenchimento_concluido:
                with _repositorio() as conexao:
                    RepositorioRemessasIntegracaoCef(conexao).concluir_preenchimento_real(
                        id_remessa
                    )
                preenchimento_concluido = True
            notificar(estado, resultado)

        resultado = executar_sessao_assistida(carga, parametros, registrar_etapa)
        return resultado
    except Exception as erro:
        if not preenchimento_concluido:
            try:
                with _repositorio() as conexao:
                    RepositorioRemessasIntegracaoCef(conexao).falhar_preenchimento_real(
                        id_remessa, str(erro)
                    )
            finally:
                raise
        raise


def conferir_lote_integracao_cef_no_banco(id_lote_jogos: int):
    with _repositorio() as conexao:
        return RepositorioConferenciaIntegracaoCef(conexao).conferir(id_lote_jogos)


def consultar_conferencia_integracao_cef_no_banco(id_lote_jogos: int):
    with _repositorio() as conexao:
        return RepositorioConferenciaIntegracaoCef(conexao).consultar(id_lote_jogos)


def gerar_relatorio_integracao_cef_no_banco(
    id_lote_jogos: int, somente_maior_que_tres: bool
):
    with _repositorio() as conexao:
        return RepositorioConferenciaIntegracaoCef(conexao).relatorio(
            id_lote_jogos, somente_maior_que_tres
        )


def consultar_prontidao_modo_real_no_banco():
    with _repositorio() as conexao:
        parametros = RepositorioIntegracaoCef(conexao).consultar()
    return asdict(avaliar_prontidao_modo_real(parametros))


def _decimal(valor):
    return None if valor is None else format(valor, ".2f")


def serializar(item: ParametrosIntegracaoCefPersistidos):
    return {
        "id_parametros": item.id_parametros,
        "url_portal": item.url_portal,
        "valor_minimo_compra": _decimal(item.valor_minimo_compra),
        "limite_valor_operacao": _decimal(item.limite_valor_operacao),
        "limite_valor_diario": _decimal(item.limite_valor_diario),
        "maximo_jogos_remessa": item.maximo_jogos_remessa,
        "tempo_espera_segundos": item.tempo_espera_segundos,
        "maximo_tentativas": item.maximo_tentativas,
        "fonte": item.fonte,
        "conferida_em": None if item.conferida_em is None else item.conferida_em.isoformat(),
        "modo_real_habilitado": item.modo_real_habilitado,
        "atualizada_em": item.atualizada_em.isoformat(),
        "precos": [
            {"quantidade_dezenas": preco.quantidade_dezenas,
             "valor_aposta": _decimal(preco.valor_aposta)}
            for preco in item.precos
        ],
    }


def _erro(codigo, mensagem, status):
    return jsonify(erro={"codigo": codigo, "mensagem": mensagem}), status


def _serializar_custo_concurso(custo):
    resultado = dict(custo)
    for campo in (
        "preco_jogo_seis_dezenas",
        "custo_unitario_envio_completo",
        "custo_envios_completos",
        "custo_combinacoes_avulsas",
        "custo_total_concurso",
    ):
        resultado[campo] = _decimal(custo[campo])
    if resultado.get("concluido_em") is not None:
        resultado["concluido_em"] = resultado["concluido_em"].isoformat()
    return resultado


def _serializar_validacao_pre_envio(resultado):
    serializado = dict(resultado)
    if resultado.get("resumo") is not None:
        serializado["resumo"] = _serializar_custo_concurso(resultado["resumo"])
    return serializado


def _serializar_remessa(item):
    return {
        **item,
        "custo_previsto": _decimal(item["custo_previsto"]),
        "criada_em": item["criada_em"].isoformat(),
        "atualizada_em": item["atualizada_em"].isoformat(),
    }


def _serializar_lote(item):
    return {
        **item,
        "concluido_em": None if item["concluido_em"] is None else item["concluido_em"].isoformat(),
    }


def _serializar_conferencia(item):
    resultado = {
        **item,
        "resultado": list(item["resultado"]),
        "dezenas_selecionadas": list(item["dezenas_selecionadas"]),
        "conferida_em": item["conferida_em"].isoformat(),
    }
    if "combinacoes" in item:
        resultado["combinacoes"] = [
            {**combinacao, "dezenas": list(combinacao["dezenas"])}
            for combinacao in item["combinacoes"]
        ]
    return resultado


def _filtro_relatorio():
    filtro = request.args.get("filtro", "todos")
    if filtro not in {"todos", "maior_3"}:
        raise ErroConferenciaIntegracaoCef(
            "FILTRO_INVALIDO", "Use o filtro todos ou maior_3."
        )
    return filtro, filtro == "maior_3"


@integracao_cef_api.get("/api/integracao-cef/parametros")
def consultar_parametros():
    try:
        item = current_app.config["CONSULTAR_PARAMETROS_INTEGRACAO_CEF"]()
        return jsonify(parametros=None if item is None else serializar(item))
    except (ErroConfiguracaoBanco, ErroConexaoBanco, ErroRepositorioIntegracaoCef, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível consultar as configurações.", 503)


@integracao_cef_api.put("/api/integracao-cef/parametros")
def salvar_parametros():
    try:
        dados = validar_parametros_integracao_cef(request.get_json(silent=True))
        item = current_app.config["SALVAR_PARAMETROS_INTEGRACAO_CEF"](dados)
        return jsonify(parametros=serializar(item), mensagem="Parametros atualizados.")
    except ErroParametrosIntegracaoCef as erro:
        return _erro(erro.codigo, str(erro), 400)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, ErroRepositorioIntegracaoCef, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível consultar a configuração.", 503)


@integracao_cef_api.get("/api/integracao-cef/lotes/<int:id_lote>/custo")
def consultar_custo_concurso(id_lote):
    try:
        custo = current_app.config["CALCULAR_CUSTO_CONCURSO_CEF"](id_lote)
        return jsonify(custo=_serializar_custo_concurso(custo))
    except (ErroParametrosIntegracaoCef, ErroRemessaIntegracaoCef) as erro:
        return _erro(erro.codigo, str(erro), 400)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, ErroRepositorioIntegracaoCef, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível calcular o custo do concurso.", 503)


@integracao_cef_api.post("/api/integracao-cef/lotes/<int:id_lote>/envio/validacao")
def validar_pre_envio(id_lote):
    try:
        resultado = current_app.config["VALIDAR_PRE_ENVIO_CEF"](id_lote)
        return jsonify(validacao=_serializar_validacao_pre_envio(resultado))
    except ErroRemessaIntegracaoCef as erro:
        return _erro(erro.codigo, str(erro), 409)
    except (
        ErroConfiguracaoBanco,
        ErroConexaoBanco,
        ErroRepositorioIntegracaoCef,
        psycopg.Error,
    ):
        return _erro(
            "BANCO_INDISPONIVEL", "Não foi possível validar o envio das apostas.", 503
        )


@integracao_cef_api.post("/api/integracao-cef/lotes/<int:id_lote>/envio/execucoes")
def iniciar_envio_apostas(id_lote):
    try:
        if request.get_json(silent=True) != {"confirmacao": "CONFIRMAR_ENVIO_APOSTAS"}:
            return _erro(
                "CONFIRMACAO_EXPLICITA_AUSENTE",
                "Confirme explicitamente o envio das apostas.",
                400,
            )
        grupos = current_app.config["PREPARAR_GRUPOS_ENVIO_CEF"](id_lote)
        executor = current_app.config["EXECUTAR_GRUPO_ENVIO_CEF"]
        execucao = current_app.config["GERENCIADOR_ENVIO_APOSTAS_CEF"].iniciar(
            id_lote, grupos, executor
        )
        return jsonify(execucao=execucao), 202
    except (ErroRemessaIntegracaoCef, ErroAutomacaoPortalCef) as erro:
        return _erro(erro.codigo, str(erro), 409)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível iniciar o envio.", 503)


@integracao_cef_api.get("/api/integracao-cef/envio/execucoes/<identificador>")
def consultar_envio_apostas(identificador):
    try:
        execucao = current_app.config["GERENCIADOR_ENVIO_APOSTAS_CEF"].consultar(
            identificador
        )
        return jsonify(execucao=execucao)
    except ErroAutomacaoPortalCef as erro:
        return _erro(erro.codigo, str(erro), 404)


@integracao_cef_api.post(
    "/api/integracao-cef/envio/execucoes/<identificador>/confirmacao"
)
def confirmar_grupo_envio_apostas(identificador):
    return _erro(
        "COMPROVANTE_OBRIGATORIO",
        "A confirmação manual foi desativada. Importe o comprovante oficial da CEF.",
        409,
    )


@integracao_cef_api.post(
    "/api/integracao-cef/envio/execucoes/<identificador>/comprovante"
)
def importar_comprovante_grupo_envio(identificador):
    try:
        arquivo = request.files.get("comprovante")
        if arquivo is None or not arquivo.filename:
            return _erro("COMPROVANTE_AUSENTE", "Selecione o comprovante PDF da CEF.", 400)
        conteudo = arquivo.read()
        gerenciador = current_app.config["GERENCIADOR_ENVIO_APOSTAS_CEF"]
        execucao = gerenciador.consultar(identificador)
        grupo = gerenciador.grupo_pendente(identificador)
        dados = current_app.config["PROCESSAR_COMPROVANTE_GRUPO_CEF"](
            execucao["id_lote"], grupo, conteudo,
            current_app.config["PASTA_COMPROVANTES_CEF"],
        )
        atualizada = gerenciador.confirmar_grupo(
            identificador,
            dados,
            lambda grupo_atual, confirmacao: current_app.config[
                "REGISTRAR_CONFIRMACAO_GRUPO_CEF"
            ](execucao["id_lote"], grupo_atual, confirmacao),
        )
        return jsonify(execucao=atualizada, comprovante={
            "codigo_operacao": dados["codigo_operacao"],
            "data_envio": dados["data_envio"],
            "quantidade_apostas": len(dados["apostas"]),
        })
    except (ErroRemessaIntegracaoCef, ErroAutomacaoPortalCef) as erro:
        return _erro(erro.codigo, str(erro), 409)
    except OSError:
        return _erro(
            "FALHA_ARQUIVO_COMPROVANTE", "Não foi possível armazenar o comprovante da CEF.", 503
        )
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível confirmar as apostas.", 503)


@integracao_cef_api.get("/api/integracao-cef/lotes/<int:id_lote>/envios/relatorio")
def relatorio_envios_cef(id_lote):
    try:
        item = current_app.config["CONSULTAR_RELATORIO_ENVIOS_CEF"](id_lote)
        return jsonify(relatorio=item)
    except ErroRemessaIntegracaoCef as erro:
        return _erro(erro.codigo, str(erro), 404)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível consultar os envios.", 503)


@integracao_cef_api.get("/api/integracao-cef/lotes/<int:id_lote>/envios/relatorio.pdf")
def pdf_relatorio_envios_cef(id_lote):
    try:
        item = current_app.config["CONSULTAR_RELATORIO_ENVIOS_CEF"](id_lote)
        arquivo = BytesIO(gerar_pdf_envios_cef(item))
        return send_file(
            arquivo, mimetype="application/pdf", as_attachment=True,
            download_name=f"envios-cef-concurso-{item['numero_concurso_alvo']}.pdf",
        )
    except ErroRemessaIntegracaoCef as erro:
        return _erro(erro.codigo, str(erro), 404)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível gerar o relatório de envios.", 503)


@integracao_cef_api.get("/api/integracao-cef/lotes/<int:id_lote>/remessas")
def listar_remessas(id_lote):
    try:
        itens = current_app.config["LISTAR_REMESSAS_SIMULADAS_CEF"](id_lote)
        return jsonify(remessas=[_serializar_remessa(item) for item in itens])
    except (ErroConfiguracaoBanco, ErroConexaoBanco, ErroRemessaIntegracaoCef, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível consultar as remessas.", 503)


@integracao_cef_api.get("/api/integracao-cef/lotes-elegiveis")
def listar_lotes_elegiveis():
    try:
        itens = current_app.config["LISTAR_LOTES_ELEGIVEIS_INTEGRACAO_CEF"]()
        return jsonify(lotes=[_serializar_lote(item) for item in itens])
    except (ErroConfiguracaoBanco, ErroConexaoBanco, ErroRemessaIntegracaoCef, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível consultar os lotes encerrados.", 503)


@integracao_cef_api.post("/api/integracao-cef/lotes/<int:id_lote>/remessas/simulacao")
def preparar_remessas(id_lote):
    try:
        itens = current_app.config["PREPARAR_REMESSAS_SIMULADAS_CEF"](id_lote)
        return jsonify(remessas=[_serializar_remessa(item) for item in itens]), 201
    except ErroRemessaIntegracaoCef as erro:
        status = 404 if erro.codigo == "LOTE_NAO_ENCONTRADO" else 409
        return _erro(erro.codigo, str(erro), status)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível preparar as remessas.", 503)


@integracao_cef_api.post("/api/integracao-cef/remessas/<int:id_remessa>/simulacao/avanco")
def avancar_remessa(id_remessa):
    try:
        item = current_app.config["AVANCAR_REMESSA_SIMULADA_CEF"](id_remessa)
        return jsonify(remessa=_serializar_remessa(item))
    except ErroRemessaIntegracaoCef as erro:
        status = 404 if erro.codigo == "REMESSA_NAO_ENCONTRADA" else 409
        return _erro(erro.codigo, str(erro), status)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível avançar a simulação.", 503)


@integracao_cef_api.post("/api/integracao-cef/remessas/<int:id_remessa>/simulacao/execucao")
def executar_preenchimento_simulado(id_remessa):
    try:
        item = current_app.config["EXECUTAR_PREENCHIMENTO_SIMULADO_CEF"](id_remessa)
        return jsonify(remessa=_serializar_remessa(item))
    except ErroRemessaIntegracaoCef as erro:
        status = 404 if erro.codigo == "REMESSA_NAO_ENCONTRADA" else 409
        return _erro(erro.codigo, str(erro), status)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro(
            "BANCO_INDISPONIVEL", "Não foi possível executar o preenchimento simulado.", 503
        )


@integracao_cef_api.post("/api/integracao-cef/remessas/<int:id_remessa>/simulacao/confirmacao")
def confirmar_remessa_simulada(id_remessa):
    try:
        item = current_app.config["CONFIRMAR_REMESSA_SIMULADA_CEF"](id_remessa)
        return jsonify(remessa=_serializar_remessa(item))
    except ErroRemessaIntegracaoCef as erro:
        status = 404 if erro.codigo == "REMESSA_NAO_ENCONTRADA" else 409
        return _erro(erro.codigo, str(erro), status)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível confirmar a simulação.", 503)


@integracao_cef_api.post("/api/integracao-cef/remessas/<int:id_remessa>/real/fotografia")
def criar_fotografia_real(id_remessa):
    """Prepara dados imutáveis; não abre navegador nem preenche o portal."""
    try:
        item = current_app.config["CRIAR_FOTOGRAFIA_REAL_CEF"](id_remessa)
        return jsonify(
            remessa=_serializar_remessa(item),
            mensagem="Fotografia real validada. Nenhum acesso ao portal foi iniciado.",
        ), 201
    except ErroRemessaIntegracaoCef as erro:
        status = 404 if erro.codigo == "REMESSA_NAO_ENCONTRADA" else 409
        return _erro(erro.codigo, str(erro), status)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível criar a fotografia real.", 503)


@integracao_cef_api.post("/api/integracao-cef/remessas/<int:id_remessa>/real/execucao")
def iniciar_execucao_real(id_remessa):
    try:
        dados = request.get_json(silent=True)
        if dados != {"confirmacao": "PREENCHER_ATE_ANTES_DE_SALVAR_CARRINHO"}:
            return _erro(
                "CONFIRMACAO_EXPLICITA_AUSENTE",
                "Confirme explicitamente o preenchimento assistido antes de salvar o carrinho.",
                400,
            )
        executor = current_app.config["EXECUTAR_REMESSA_REAL_CEF"]
        execucao = current_app.config["GERENCIADOR_EXECUCAO_ASSISTIDA_CEF"].iniciar(
            id_remessa, lambda notificar: executor(id_remessa, notificar)
        )
        return jsonify(execucao=execucao), 202
    except (ErroRemessaIntegracaoCef, ErroAutomacaoPortalCef) as erro:
        return _erro(erro.codigo, str(erro), 409)


@integracao_cef_api.get("/api/integracao-cef/execucoes-reais/<identificador>")
def consultar_execucao_real(identificador):
    try:
        item = current_app.config["GERENCIADOR_EXECUCAO_ASSISTIDA_CEF"].consultar(
            identificador
        )
        return jsonify(execucao=item)
    except ErroAutomacaoPortalCef as erro:
        return _erro(erro.codigo, str(erro), 404)


@integracao_cef_api.post("/api/integracao-cef/lotes/<int:id_lote>/conferencia")
def conferir_lote(id_lote):
    try:
        item = current_app.config["CONFERIR_LOTE_INTEGRACAO_CEF"](id_lote)
        return jsonify(conferencia=_serializar_conferencia(item))
    except ErroConferenciaIntegracaoCef as erro:
        return _erro(erro.codigo, str(erro), 409)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível conferir o lote.", 503)


@integracao_cef_api.get("/api/integracao-cef/lotes/<int:id_lote>/conferencia")
def consultar_conferencia_lote(id_lote):
    try:
        item = current_app.config["CONSULTAR_CONFERENCIA_INTEGRACAO_CEF"](id_lote)
        return jsonify(conferencia=None if item is None else _serializar_conferencia(item))
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível consultar a conferência.", 503)


@integracao_cef_api.get("/api/integracao-cef/lotes/<int:id_lote>/relatorio")
def relatorio_conferencia_lote(id_lote):
    try:
        _, somente_maior_que_tres = _filtro_relatorio()
        item = current_app.config["GERAR_RELATORIO_INTEGRACAO_CEF"](
            id_lote, somente_maior_que_tres
        )
        if item is None:
            return _erro("CONFERENCIA_PENDENTE", "Execute primeiro a conferência do lote.", 409)
        return jsonify(relatorio=_serializar_conferencia(item))
    except ErroConferenciaIntegracaoCef as erro:
        return _erro(erro.codigo, str(erro), 400)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível gerar o relatório.", 503)


@integracao_cef_api.get("/api/integracao-cef/lotes/<int:id_lote>/relatorio.pdf")
def pdf_conferencia_lote(id_lote):
    try:
        filtro, somente_maior_que_tres = _filtro_relatorio()
        item = current_app.config["GERAR_RELATORIO_INTEGRACAO_CEF"](
            id_lote, somente_maior_que_tres
        )
        if item is None:
            return _erro("CONFERENCIA_PENDENTE", "Execute primeiro a conferência do lote.", 409)
        if somente_maior_que_tres and not item["combinacoes"]:
            return _erro(
                "SEM_ACERTOS_MAIOR_QUE_TRES",
                "Não houve combinações com mais de três acertos.",
                409,
            )
        arquivo = BytesIO(gerar_pdf_conferencia(item))
        return send_file(
            arquivo,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"conferencia-{item['numero_concurso']}-{filtro}.pdf",
        )
    except ErroConferenciaIntegracaoCef as erro:
        return _erro(erro.codigo, str(erro), 400)
    except (ErroConfiguracaoBanco, ErroConexaoBanco, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível gerar o PDF.", 503)


@integracao_cef_api.get("/api/integracao-cef/modo-real/prontidao")
def prontidao_modo_real():
    try:
        return jsonify(prontidao=current_app.config["CONSULTAR_PRONTIDAO_MODO_REAL_CEF"]())
    except (ErroConfiguracaoBanco, ErroConexaoBanco, ErroRepositorioIntegracaoCef, psycopg.Error):
        return _erro("BANCO_INDISPONIVEL", "Não foi possível verificar o modo real.", 503)



"""Configuração central da aplicação Flask."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from flask import Flask, jsonify
from werkzeug.exceptions import RequestEntityTooLarge

from .resultados import (
    buscar_resultado_do_banco,
    diagnosticar_atualizacao_resultados_no_banco,
    editar_resultado_no_banco,
    importar_resultados_no_banco,
    incluir_resultado_no_banco,
    listar_resultados_do_banco,
    resultados_api,
    sincronizar_resultados_caixa_no_banco,
)
from .padroes import (
    atualizar_funcao_detectora_no_banco,
    criar_padrao_no_banco,
    editar_padrao_no_banco,
    excluir_padrao_no_banco,
    listar_padroes_do_banco,
    padroes_api,
)
from .grupos_padroes import (
    criar_grupo_padrao_no_banco,
    editar_grupo_padrao_no_banco,
    excluir_grupo_padrao_no_banco,
    grupos_padroes_api,
    listar_grupos_padroes_do_banco,
)
from .screener import GerenciadorExecucoesScreener, screener_api
from .distribuicoes import calcular_distribuicoes_no_banco, distribuicoes_api
from .screener_extensivel_service import (
    gerar_quadro_screener_extensivel, gerar_quadro_screener_integral,
)
from .frequencias import (
    GerenciadorExecucoesFrequencia,
    consultar_estado_no_banco,
    consultar_fotografia_no_banco,
    consultar_serie_no_banco,
    frequencias_api,
    preparar_no_banco,
)
from .selecao_dezenas import (
    GerenciadorBacktests,
    atualizar_configuracao_no_banco,
    atualizar_previsoes_no_banco,
    aplicar_screener_selecao,
    detalhar_previsao_no_banco,
    excluir_configuracao_no_banco,
    listar_configuracoes_no_banco,
    listar_previsoes_configuracao_no_banco,
    registrar_selecao_aprovada_no_banco,
    gerar_excel_selecao_no_banco,
    persistir_jogos_no_banco,
    preparar_pesquisa_no_banco,
    preparar_backtest_no_banco,
    previa_jogos_no_banco,
    registrar_estudo_configuracao_no_banco,
    registrar_screener_estudo_no_banco,
    listar_estudos_concurso_no_banco,
    consultar_registro_ativo_atual_no_banco,
    ativar_estudo_configuracao_no_banco,
    salvar_configuracao_no_banco,
    selecao_dezenas_api,
)
from msen.services import aplicar_screener_estudo as executar_screener_estudo
from .gestao_desenvolvimento import (
    arquivar_no_banco as arquivar_gestao_desenvolvimento_no_banco,
    atualizar_no_banco as atualizar_gestao_desenvolvimento_no_banco,
    consultar_no_banco as consultar_gestao_desenvolvimento_no_banco,
    criar_no_banco as criar_gestao_desenvolvimento_no_banco,
    gestao_desenvolvimento_api,
    historico_no_banco as historico_gestao_desenvolvimento_no_banco,
    listar_no_banco as listar_gestao_desenvolvimento_no_banco,
)
from .validacao_nova import (
    executar_teste_validacao_nova_no_banco,
    GerenciadorExecucoesValidacaoNova,
    GerenciadorTestesDirigidosValidacaoNova,
    preparar_teste_dirigido_no_banco,
    testar_colecao_dirigida_no_banco,
    consultar_catalogo_validacao_nova_no_banco,
    validacao_nova_api,
)
from .integracao_cef import (
    avancar_remessa_simulada_no_banco,
    calcular_custo_concurso_integracao_cef_no_banco,
    conferir_lote_integracao_cef_no_banco,
    confirmar_remessa_simulada_no_banco,
    criar_fotografia_real_no_banco,
    executar_remessa_real_no_banco,
    consultar_conferencia_integracao_cef_no_banco,
    consultar_prontidao_modo_real_no_banco,
    consultar_parametros_integracao_cef_no_banco,
    executar_preenchimento_simulado_no_banco,
    gerar_relatorio_integracao_cef_no_banco,
    integracao_cef_api,
    listar_lotes_elegiveis_integracao_cef_no_banco,
    listar_remessas_simuladas_no_banco,
    preparar_remessas_simuladas_no_banco,
    preparar_grupos_envio_cef_no_banco,
    salvar_parametros_integracao_cef_no_banco,
    validar_pre_envio_integracao_cef_no_banco,
    executar_grupo_envio_cef,
    registrar_confirmacao_grupo_cef_no_banco,
    processar_comprovante_grupo_cef,
    consultar_relatorio_envios_cef_no_banco,
)
from msen.services.gerenciador_execucao_cef import GerenciadorExecucaoAssistidaCef
from msen.services.gerenciador_envio_apostas_cef import GerenciadorEnvioApostasCef


def criar_app(configuracao: Mapping[str, Any] | None = None) -> Flask:
    """Cria uma instância isolada da API, adequada a testes e WSGI."""

    frontend = Path(__file__).resolve().parents[4] / "frontend"
    app = Flask(
        __name__,
        static_folder=str(frontend),
        static_url_path="",
    )
    app.config.from_mapping(
        TESTING=False,
        PROPAGATE_EXCEPTIONS=False,
        MAX_CONTENT_LENGTH=10 * 1024 * 1024,
        EDITAR_RESULTADO=editar_resultado_no_banco,
        IMPORTAR_RESULTADOS=importar_resultados_no_banco,
        INCLUIR_RESULTADO=incluir_resultado_no_banco,
        LISTAR_RESULTADOS=listar_resultados_do_banco,
        BUSCAR_RESULTADO=buscar_resultado_do_banco,
        DIAGNOSTICAR_ATUALIZACAO_RESULTADOS=(
            diagnosticar_atualizacao_resultados_no_banco
        ),
        SINCRONIZAR_RESULTADOS_CAIXA=sincronizar_resultados_caixa_no_banco,
        CRIAR_PADRAO=criar_padrao_no_banco,
        EDITAR_PADRAO=editar_padrao_no_banco,
        ATUALIZAR_FUNCAO_DETECTORA=atualizar_funcao_detectora_no_banco,
        EXCLUIR_PADRAO=excluir_padrao_no_banco,
        LISTAR_PADROES=listar_padroes_do_banco,
        CRIAR_GRUPO_PADRAO=criar_grupo_padrao_no_banco,
        EDITAR_GRUPO_PADRAO=editar_grupo_padrao_no_banco,
        EXCLUIR_GRUPO_PADRAO=excluir_grupo_padrao_no_banco,
        LISTAR_GRUPOS_PADROES=listar_grupos_padroes_do_banco,
        GERAR_QUADRO_SCREENER=gerar_quadro_screener_extensivel,
        GERAR_QUADRO_SCREENER_INTEGRAL=gerar_quadro_screener_integral,
        GERENCIADOR_SCREENER=GerenciadorExecucoesScreener(),
        CALCULAR_DISTRIBUICOES=calcular_distribuicoes_no_banco,
        CONSULTAR_ESTADO_FREQUENCIA=consultar_estado_no_banco,
        CONSULTAR_FOTOGRAFIA_FREQUENCIA=consultar_fotografia_no_banco,
        CONSULTAR_SERIE_FREQUENCIA=consultar_serie_no_banco,
        PREPARAR_FREQUENCIA=preparar_no_banco,
        GERENCIADOR_FREQUENCIA=GerenciadorExecucoesFrequencia(),
        LISTAR_CONFIGURACOES_SELECAO=listar_configuracoes_no_banco,
        SALVAR_CONFIGURACAO_SELECAO=salvar_configuracao_no_banco,
        ATUALIZAR_CONFIGURACAO_SELECAO=atualizar_configuracao_no_banco,
        EXCLUIR_CONFIGURACAO_SELECAO=excluir_configuracao_no_banco,
        PREPARAR_PESQUISA_SELECAO=preparar_pesquisa_no_banco,
        PREPARAR_BACKTEST_SELECAO=preparar_backtest_no_banco,
        GERENCIADOR_BACKTEST_SELECAO=GerenciadorBacktests(),
        DETALHAR_PREVISAO_SELECAO=detalhar_previsao_no_banco,
        ATUALIZAR_PREVISOES_SELECAO=atualizar_previsoes_no_banco,
        LISTAR_PREVISOES_CONFIGURACAO=listar_previsoes_configuracao_no_banco,
        CONSULTAR_REGISTRO_ATIVO_ATUAL=consultar_registro_ativo_atual_no_banco,
        PREVIA_JOGOS_SELECAO=previa_jogos_no_banco,
        PERSISTIR_JOGOS_SELECAO=persistir_jogos_no_banco,
        APLICAR_SCREENER_SELECAO=aplicar_screener_selecao,
        APLICAR_SCREENER_ESTUDO=lambda dezenas, quantidade, _valor: (
            executar_screener_estudo(dezenas, quantidade)
        ),
        REGISTRAR_ESTUDO_CONFIGURACAO=registrar_estudo_configuracao_no_banco,
        REGISTRAR_SCREENER_ESTUDO=registrar_screener_estudo_no_banco,
        LISTAR_ESTUDOS_CONFIGURACAO=listar_estudos_concurso_no_banco,
        ATIVAR_ESTUDO_CONFIGURACAO=ativar_estudo_configuracao_no_banco,
        REGISTRAR_SELECAO_APROVADA=registrar_selecao_aprovada_no_banco,
        GERAR_EXCEL_SELECAO_APROVADA=gerar_excel_selecao_no_banco,
        LISTAR_GESTAO_DESENVOLVIMENTO=listar_gestao_desenvolvimento_no_banco,
        CONSULTAR_GESTAO_DESENVOLVIMENTO=consultar_gestao_desenvolvimento_no_banco,
        HISTORICO_GESTAO_DESENVOLVIMENTO=historico_gestao_desenvolvimento_no_banco,
        CRIAR_GESTAO_DESENVOLVIMENTO=criar_gestao_desenvolvimento_no_banco,
        ATUALIZAR_GESTAO_DESENVOLVIMENTO=atualizar_gestao_desenvolvimento_no_banco,
        ARQUIVAR_GESTAO_DESENVOLVIMENTO=arquivar_gestao_desenvolvimento_no_banco,
        CONSULTAR_CATALOGO_VALIDACAO_NOVA=consultar_catalogo_validacao_nova_no_banco,
        GERENCIADOR_VALIDACAO_NOVA=GerenciadorExecucoesValidacaoNova(
            executar_teste_validacao_nova_no_banco
        ),
        GERENCIADOR_TESTES_DIRIGIDOS_VALIDACAO_NOVA=(
            GerenciadorTestesDirigidosValidacaoNova(
                preparar_teste_dirigido_no_banco,
                testar_colecao_dirigida_no_banco,
            )
        ),
        CONSULTAR_PARAMETROS_INTEGRACAO_CEF=consultar_parametros_integracao_cef_no_banco,
        SALVAR_PARAMETROS_INTEGRACAO_CEF=salvar_parametros_integracao_cef_no_banco,
        CALCULAR_CUSTO_CONCURSO_CEF=calcular_custo_concurso_integracao_cef_no_banco,
        VALIDAR_PRE_ENVIO_CEF=validar_pre_envio_integracao_cef_no_banco,
        PASTA_COMPROVANTES_CEF=(
            Path.home() / "Downloads" / "GameAnalysis" / "comprovantes-cef"
        ),
        PREPARAR_GRUPOS_ENVIO_CEF=preparar_grupos_envio_cef_no_banco,
        EXECUTAR_GRUPO_ENVIO_CEF=executar_grupo_envio_cef,
        GERENCIADOR_ENVIO_APOSTAS_CEF=GerenciadorEnvioApostasCef(),
        REGISTRAR_CONFIRMACAO_GRUPO_CEF=registrar_confirmacao_grupo_cef_no_banco,
        PROCESSAR_COMPROVANTE_GRUPO_CEF=processar_comprovante_grupo_cef,
        CONSULTAR_RELATORIO_ENVIOS_CEF=consultar_relatorio_envios_cef_no_banco,
        LISTAR_REMESSAS_SIMULADAS_CEF=listar_remessas_simuladas_no_banco,
        LISTAR_LOTES_ELEGIVEIS_INTEGRACAO_CEF=listar_lotes_elegiveis_integracao_cef_no_banco,
        PREPARAR_REMESSAS_SIMULADAS_CEF=preparar_remessas_simuladas_no_banco,
        AVANCAR_REMESSA_SIMULADA_CEF=avancar_remessa_simulada_no_banco,
        EXECUTAR_PREENCHIMENTO_SIMULADO_CEF=executar_preenchimento_simulado_no_banco,
        CONFIRMAR_REMESSA_SIMULADA_CEF=confirmar_remessa_simulada_no_banco,
        CRIAR_FOTOGRAFIA_REAL_CEF=criar_fotografia_real_no_banco,
        EXECUTAR_REMESSA_REAL_CEF=executar_remessa_real_no_banco,
        GERENCIADOR_EXECUCAO_ASSISTIDA_CEF=GerenciadorExecucaoAssistidaCef(),
        CONFERIR_LOTE_INTEGRACAO_CEF=conferir_lote_integracao_cef_no_banco,
        CONSULTAR_CONFERENCIA_INTEGRACAO_CEF=consultar_conferencia_integracao_cef_no_banco,
        GERAR_RELATORIO_INTEGRACAO_CEF=gerar_relatorio_integracao_cef_no_banco,
        CONSULTAR_PRONTIDAO_MODO_REAL_CEF=consultar_prontidao_modo_real_no_banco,
    )
    if configuracao is not None:
        app.config.update(configuracao)

    @app.get("/api/saude")
    def saude():
        return jsonify(aplicacao="MSen", status="ok")

    @app.get("/")
    def pagina_inicial():
        return app.send_static_file("index.html")

    @app.errorhandler(RequestEntityTooLarge)
    def arquivo_muito_grande(_erro):
        return jsonify(erro={
            "codigo": "ARQUIVO_MUITO_GRANDE",
            "mensagem": "A planilha excede o limite permitido de 10 MiB.",
        }), 413

    app.register_blueprint(resultados_api)
    app.register_blueprint(padroes_api)
    app.register_blueprint(grupos_padroes_api)
    app.register_blueprint(screener_api)
    app.register_blueprint(distribuicoes_api)
    app.register_blueprint(frequencias_api)
    app.register_blueprint(selecao_dezenas_api)
    app.register_blueprint(gestao_desenvolvimento_api)
    app.register_blueprint(validacao_nova_api)
    app.register_blueprint(integracao_cef_api)

    return app

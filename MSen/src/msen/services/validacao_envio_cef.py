"""Pré-validação ordenada do envio de apostas, sem iniciar o portal."""

from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .automacao_portal_cef import DOMINIO_OFICIAL
from .integracao_cef import calcular_custo_concurso_integracao_cef


def testar_conexao_portal_cef(url: str, timeout: int = 10) -> tuple[bool, str | None]:
    hostname = (urlparse(url).hostname or "").lower()
    if hostname not in {DOMINIO_OFICIAL, f"www.{DOMINIO_OFICIAL}"}:
        return False, "O endereço informado não pertence ao portal oficial da CEF."
    requisicao = Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urlopen(requisicao, timeout=timeout) as resposta:
            return resposta.status < 500, None if resposta.status < 500 else f"Portal respondeu com HTTP {resposta.status}."
    except HTTPError as erro:
        if erro.code < 500:
            return True, None
        return False, f"Portal respondeu com HTTP {erro.code}."
    except (URLError, TimeoutError, OSError) as erro:
        return False, f"Não foi possível conectar ao portal da CEF: {erro}."


def validar_pasta_comprovantes(pasta: Path) -> tuple[bool, str | None]:
    try:
        pasta.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(prefix=".teste-gravacao-", dir=pasta, delete=True):
            pass
        return True, None
    except OSError as erro:
        return False, f"Não foi possível gravar relatórios e comprovantes em {pasta}: {erro}."


def validar_pre_envio_cef(parametros, lote: dict, pasta_comprovantes: Path, *, testar_conexao=testar_conexao_portal_cef, validar_pasta=validar_pasta_comprovantes) -> dict:
    erros = []
    avisos = []
    if parametros is None:
        erros.append({"codigo": "PARAMETROS_AUSENTES", "mensagem": "Preencha e salve os parâmetros de envio."})
        return {"pronto": False, "erros": erros, "avisos": avisos, "resumo": None, "conexao_testada": False}

    obrigatorios = {
        "valor_minimo_compra": "Valor mínimo de compra",
        "limite_valor_operacao": "Limite por operação",
        "limite_valor_diario": "Limite diário",
        "fonte": "Fonte da conferência",
        "conferida_em": "Data da conferência",
    }
    ausentes = [rotulo for campo, rotulo in obrigatorios.items() if getattr(parametros, campo, None) in (None, "")]
    preco_seis = next((item.valor_aposta for item in parametros.precos if item.quantidade_dezenas == 6), None)
    if preco_seis is None:
        ausentes.append("Preço do jogo de seis dezenas")
    if ausentes:
        erros.append({"codigo": "PARAMETROS_INCOMPLETOS", "mensagem": "Preencha: " + ", ".join(ausentes) + "."})

    pendentes = int(lote.get("quantidade_pendente") or 0)
    enviadas = int(lote.get("quantidade_enviada") or 0)
    if pendentes <= 0:
        mensagem = "Todas as combinações registradas já foram enviadas." if enviadas else "Não existem combinações registradas para envio."
        erros.append({"codigo": "SEM_COMBINACOES_PENDENTES", "mensagem": mensagem})

    resumo = None
    if not erros:
        resumo = calcular_custo_concurso_integracao_cef(pendentes, parametros)
        if not resumo["envio_parcial_atinge_valor_minimo"]:
            erros.append({"codigo": "VALOR_MINIMO_NAO_ATINGIDO", "mensagem": "O grupo parcial não atinge o valor mínimo de compra."})
        if resumo["envio_completo_supera_limite_operacao"] or resumo["envio_parcial_supera_limite_operacao"]:
            erros.append({"codigo": "LIMITE_OPERACAO_EXCEDIDO", "mensagem": "Um dos grupos supera o limite financeiro por operação."})
        if resumo["supera_limite_diario"]:
            preco = Decimal(preco_seis)
            capacidade_dia = int(parametros.limite_valor_diario // preco)
            if capacidade_dia <= 0:
                erros.append({"codigo": "LIMITE_DIARIO_INSUFICIENTE", "mensagem": "O limite diário não permite enviar sequer uma aposta."})
            else:
                avisos.append({"codigo": "ENVIO_EM_MAIS_DE_UM_DIA", "mensagem": "O total supera o limite diário e deverá continuar em outro dia."})

    if not erros:
        pasta_ok, mensagem_pasta = validar_pasta(pasta_comprovantes)
        if not pasta_ok:
            erros.append({"codigo": "PASTA_COMPROVANTES_INDISPONIVEL", "mensagem": mensagem_pasta})

    conexao_testada = False
    if not erros:
        conexao_testada = True
        conexao_ok, mensagem_conexao = testar_conexao(parametros.url_portal)
        if not conexao_ok:
            erros.append({"codigo": "CONEXAO_CEF_INDISPONIVEL", "mensagem": mensagem_conexao})

    return {
        "pronto": not erros,
        "erros": erros,
        "avisos": avisos,
        "resumo": resumo,
        "conexao_testada": conexao_testada,
        "concurso_alvo": lote.get("numero_concurso_alvo"),
        "quantidade_enviada": enviadas,
        "quantidade_pendente": pendentes,
    }

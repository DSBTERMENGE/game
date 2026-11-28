"""Leitura e validação de comprovantes reais de apostas da CEF."""

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from io import BytesIO
import re

from .remessas_integracao_cef import ErroRemessaIntegracaoCef


@dataclass(frozen=True)
class ComprovanteCef:
    codigo_operacao: str
    data_envio: datetime
    apostas: tuple[dict, ...]
    hash_sha256: str


def extrair_texto_pdf(conteudo: bytes) -> str:
    if not conteudo.startswith(b"%PDF"):
        raise ErroRemessaIntegracaoCef(
            "COMPROVANTE_INVALIDO", "O arquivo informado não é um PDF válido."
        )
    try:
        from pypdf import PdfReader
        leitor = PdfReader(BytesIO(conteudo))
        texto = "\n".join((pagina.extract_text() or "") for pagina in leitor.pages)
    except ImportError:
        raise ErroRemessaIntegracaoCef(
            "LEITOR_PDF_INDISPONIVEL", "O leitor de comprovantes PDF não está instalado."
        ) from None
    except Exception:
        raise ErroRemessaIntegracaoCef(
            "COMPROVANTE_ILEGIVEL", "Não foi possível ler o comprovante PDF da CEF."
        ) from None
    if not texto.strip():
        raise ErroRemessaIntegracaoCef(
            "COMPROVANTE_SEM_TEXTO", "O comprovante não possui texto pesquisável."
        )
    return texto


def interpretar_comprovante_cef(texto: str, grupo: dict, conteudo: bytes) -> ComprovanteCef:
    operacao = re.search(
        r"(?:opera[cç][aã]o|nsbi|c[oó]digo\s+da\s+opera[cç][aã]o)\s*[:#-]?\s*([A-Z0-9.-]{5,})",
        texto, re.IGNORECASE,
    )
    data = re.search(
        r"(?:data(?:\s+e\s+hora)?|pagamento)\s*[:#-]?\s*"
        r"(\d{2}/\d{2}/\d{4})(?:\s+(\d{2}:\d{2}(?::\d{2})?))?",
        texto, re.IGNORECASE,
    )
    if not operacao or not data:
        raise ErroRemessaIntegracaoCef(
            "IDENTIFICACAO_CEF_AUSENTE",
            "O comprovante não contém código da operação e data reconhecíveis.",
        )
    horario = data.group(2) or "00:00:00"
    if horario.count(":") == 1:
        horario += ":00"
    instante = datetime.strptime(f"{data.group(1)} {horario}", "%d/%m/%Y %H:%M:%S")

    esperadas = {
        tuple(sorted(dezenas)): ordem
        for ordem, dezenas in zip(grupo["ordens"], grupo["carga"].combinacoes)
    }
    encontradas = []
    usados = set()
    for linha in texto.splitlines():
        numeros = [int(valor) for valor in re.findall(r"(?<!\d)(?:0?[1-9]|[1-5]\d|60)(?!\d)", linha)]
        for inicio in range(max(1, len(numeros) - 5)):
            dezenas = tuple(sorted(numeros[inicio:inicio + 6]))
            if len(set(dezenas)) != 6 or dezenas not in esperadas or dezenas in usados:
                continue
            indice = re.search(r"(?:aposta|jogo|índice|indice)\s*[:#-]?\s*(\d+)", linha, re.I)
            indice_valor = indice.group(1).zfill(2) if indice else str(len(encontradas) + 1).zfill(2)
            encontrados_id = f"{operacao.group(1)}-{indice_valor}"
            encontradas.append({
                "ordem_jogo": esperadas[dezenas],
                "id_aposta_caixa": encontrados_id,
                "indice_aposta_caixa": indice_valor,
            })
            usados.add(dezenas)
            break
    if set(usados) != set(esperadas):
        raise ErroRemessaIntegracaoCef(
            "COMPROVANTE_DIVERGENTE",
            "As apostas do comprovante não correspondem exatamente ao grupo atual.",
        )
    return ComprovanteCef(
        codigo_operacao=operacao.group(1), data_envio=instante,
        apostas=tuple(encontradas), hash_sha256=sha256(conteudo).hexdigest(),
    )

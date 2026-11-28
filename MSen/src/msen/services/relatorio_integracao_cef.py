"""Geração autocontida do PDF de conferência da Integração CEF."""

from io import BytesIO


def _texto_pdf(texto: str) -> bytes:
    seguro = texto.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return seguro.encode("cp1252", errors="replace")


def gerar_pdf_conferencia(relatorio: dict) -> bytes:
    linhas = [
        "Relatorio de conferencia - Integracao CEF",
        f"Concurso: {relatorio['numero_concurso']}",
        "Resultado: " + " - ".join(f"{n:02d}" for n in relatorio["resultado"]),
        "Dezenas selecionadas: " + " - ".join(
            f"{n:02d}" for n in relatorio["dezenas_selecionadas"]
        ),
        f"Acertos nas dezenas selecionadas: {relatorio['acertos_selecao']}",
        "Totais: " + "; ".join(
            f"{n} acertos = {relatorio['totais_acertos'].get(str(n), 0)}"
            for n in range(7)
        ),
        "",
    ]
    for item in relatorio["combinacoes"]:
        identificacao = item["identificacao_externa"] or "sem identificacao externa"
        dezenas = " - ".join(f"{n:02d}" for n in item["dezenas"])
        linhas.append(
            f"Remessa {item['id_remessa']} / jogo {item['ordem_remessa']}: "
            f"{dezenas} | {item['acertos']} acertos | {identificacao}"
        )
    if not relatorio["combinacoes"]:
        linhas.append("Nenhuma combinacao encontrada para o filtro solicitado.")

    paginas = [linhas[indice:indice + 46] for indice in range(0, len(linhas), 46)]
    objetos = []
    objetos.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    filhos = " ".join(f"{4 + pagina * 2} 0 R" for pagina in range(len(paginas)))
    objetos.append(f"<< /Type /Pages /Kids [{filhos}] /Count {len(paginas)} >>".encode())
    objetos.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    for indice, pagina in enumerate(paginas):
        pagina_id = 4 + indice * 2
        conteudo_id = pagina_id + 1
        objetos.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {conteudo_id} 0 R >>".encode()
        )
        comandos = [b"BT /F1 9 Tf 40 805 Td 12 TL"]
        for numero_linha, linha in enumerate(pagina):
            if numero_linha:
                comandos.append(b"T*")
            comandos.append(b"(" + _texto_pdf(linha[:112]) + b") Tj")
        comandos.append(b"ET")
        fluxo = b"\n".join(comandos)
        objetos.append(b"<< /Length " + str(len(fluxo)).encode() + b" >>\nstream\n" + fluxo + b"\nendstream")

    arquivo = BytesIO()
    arquivo.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for numero_objeto, objeto in enumerate(objetos, 1):
        offsets.append(arquivo.tell())
        arquivo.write(f"{numero_objeto} 0 obj\n".encode() + objeto + b"\nendobj\n")
    inicio_xref = arquivo.tell()
    arquivo.write(f"xref\n0 {len(objetos) + 1}\n".encode())
    arquivo.write(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        arquivo.write(f"{offset:010d} 00000 n \n".encode())
    arquivo.write(
        f"trailer << /Size {len(objetos) + 1} /Root 1 0 R >>\n"
        f"startxref\n{inicio_xref}\n%%EOF\n".encode()
    )
    return arquivo.getvalue()


def gerar_pdf_envios_cef(relatorio: dict) -> bytes:
    linhas = [
        "Relatorio de envios - Integracao CEF",
        f"Concurso-alvo: {relatorio['numero_concurso_alvo']}",
        f"Total: {relatorio['quantidade_total']}",
        f"Enviadas: {relatorio['quantidade_enviada']}",
        f"Pendentes: {relatorio['quantidade_pendente']}",
        "",
    ]
    for item in relatorio["operacoes"]:
        linhas.append(
            f"Operacao {item['codigo_operacao']} | {item['data_envio']} | "
            f"{item['quantidade_apostas']} apostas | SHA-256 {item['hash_comprovante']}"
        )
    paginas = [linhas[indice:indice + 46] for indice in range(0, len(linhas), 46)]
    objetos = [b"<< /Type /Catalog /Pages 2 0 R >>"]
    filhos = " ".join(f"{4 + pagina * 2} 0 R" for pagina in range(len(paginas)))
    objetos.append(f"<< /Type /Pages /Kids [{filhos}] /Count {len(paginas)} >>".encode())
    objetos.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    for indice, pagina in enumerate(paginas):
        pagina_id = 4 + indice * 2
        conteudo_id = pagina_id + 1
        objetos.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {conteudo_id} 0 R >>".encode()
        )
        comandos = [b"BT /F1 9 Tf 40 805 Td 12 TL"]
        for numero_linha, linha in enumerate(pagina):
            if numero_linha:
                comandos.append(b"T*")
            comandos.append(b"(" + _texto_pdf(str(linha)[:112]) + b") Tj")
        comandos.append(b"ET")
        fluxo = b"\n".join(comandos)
        objetos.append(b"<< /Length " + str(len(fluxo)).encode() + b" >>\nstream\n" + fluxo + b"\nendstream")
    arquivo = BytesIO()
    arquivo.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for numero_objeto, objeto in enumerate(objetos, 1):
        offsets.append(arquivo.tell())
        arquivo.write(f"{numero_objeto} 0 obj\n".encode() + objeto + b"\nendobj\n")
    inicio_xref = arquivo.tell()
    arquivo.write(f"xref\n0 {len(objetos) + 1}\n".encode())
    arquivo.write(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        arquivo.write(f"{offset:010d} 00000 n \n".encode())
    arquivo.write(
        f"trailer << /Size {len(objetos) + 1} /Root 1 0 R >>\n"
        f"startxref\n{inicio_xref}\n%%EOF\n".encode()
    )
    return arquivo.getvalue()

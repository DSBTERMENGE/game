"""Validação controlada do futuro adaptador Playwright da CEF."""

from dataclasses import dataclass
import re
from urllib.parse import urlparse

from .automacao_portal_cef import DOMINIO_OFICIAL, ErroAutomacaoPortalCef


DOMINIOS_OFICIAIS = frozenset({DOMINIO_OFICIAL, f"www.{DOMINIO_OFICIAL}"})


@dataclass(frozen=True)
class SeletoresControladosCef:
    dezena: str = '[data-dezena="{dezena:02d}"]'
    adicionar: str = '[data-acao="adicionar"]'
    limpar: str = '[data-acao="limpar"]'
    identificacao: str = '[data-identificacao]'
    confirmar: str = '[data-acao="confirmar-compra"]'


@dataclass(frozen=True)
class SeletoresPortalCefValidados:
    """Estrutura observada em 25/11/2026, sem executar ações de aposta."""

    dezenas: str = "a:has(> span > span.ng-binding)"
    numero_dezena: str = "span.ng-binding"
    colocar_no_carrinho: str = 'button:has-text("Colocar no Carrinho")'
    salvar_carrinho: str = 'button:has-text("Salvar carrinho")'
    remover_item_carrinho: str = "a.data-remover_aposta_carrinho_resumido"
    resumo_carrinho: str = ".volantes-box"


def _localizador_dezena_real(page, dezena: int):
    return page.locator("a > span > span.ng-binding").filter(
        has_text=re.compile(rf"^\s*0?{dezena}\s*$")
    )


def _estado_estrutural_dezena(localizador) -> dict:
    return localizador.evaluate(
        """elemento => ({
            classe: elemento.parentElement?.className || '',
            ariaPressed: elemento.parentElement?.getAttribute('aria-pressed'),
            classePai: elemento.parentElement?.parentElement?.className || '',
            classeNumero: elemento.className || ''
        })"""
    )


def testar_combinacao_piloto(page, combinacao) -> dict:
    """Seleciona e desmarca seis dezenas; nunca aciona o carrinho."""
    validar_url_oficial(page.url)
    if "#/mega-sena" not in page.url:
        raise ErroAutomacaoPortalCef(
            "PAGINA_INCORRETA", "O piloto somente pode operar no volante da Mega-Sena."
        )
    dezenas = tuple(sorted({int(dezena) for dezena in combinacao}))
    if len(dezenas) != 6 or any(dezena < 1 or dezena > 60 for dezena in dezenas):
        raise ErroAutomacaoPortalCef(
            "COMBINACAO_INVALIDA", "O piloto exige exatamente seis dezenas distintas."
        )
    selecao = page.evaluate(
        """dezenas => {
            const spans = [...document.querySelectorAll('a > span > span.ng-binding')];
            const mapa = new Map();
            for (const span of spans) {
                const numero = Number((span.textContent || '').trim());
                if (!Number.isInteger(numero) || numero < 1 || numero > 60) continue;
                if (!mapa.has(numero)) mapa.set(numero, []);
                mapa.get(numero).push(span);
            }
            const divergencias = [];
            for (let numero = 1; numero <= 60; numero++) {
                const quantidade = (mapa.get(numero) || []).length;
                if (quantidade !== 1) divergencias.push({numero, quantidade});
            }
            if (divergencias.length) {
                throw new Error(`VOLANTE_NAO_VALIDADO:${JSON.stringify(divergencias)}`);
            }
            const carrinhos = [...document.querySelectorAll('button')].filter(
                botao => (botao.textContent || '').replace(/\\s+/g, ' ').trim()
                    === 'Colocar no Carrinho'
            );
            if (carrinhos.length !== 1) {
                throw new Error(`CARRINHO_NAO_IDENTIFICADO:${carrinhos.length}`);
            }
            const estado = span => ({
                classe: span.closest('a')?.className || '',
                ariaPressed: span.closest('a')?.getAttribute('aria-pressed'),
                classeNumero: span.className || ''
            });
            const alvos = dezenas.map(numero => mapa.get(numero)[0]);
            const antes = alvos.map(estado);
            const clicados = [];
            try {
                for (const span of alvos) {
                    span.click();
                    clicados.push(span);
                }
            } catch (erro) {
                for (const span of clicados.reverse()) span.click();
                throw erro;
            }
            return {antes, durante: alvos.map(estado)};
        }""",
        list(dezenas),
    )
    try:
        page.wait_for_timeout(600)
    finally:
        page.evaluate(
            """dezenas => {
                const mapa = new Map(
                    [...document.querySelectorAll('a > span > span.ng-binding')]
                        .map(span => [Number((span.textContent || '').trim()), span])
                );
                for (const numero of [...dezenas].reverse()) {
                    const span = mapa.get(numero);
                    if (!span) throw new Error(`DEZENA_AUSENTE_NA_REVERSAO:${numero}`);
                    span.click();
                }
            }""",
            list(dezenas),
        )
    page.wait_for_timeout(600)
    depois = page.evaluate(
        """dezenas => {
            const mapa = new Map(
                [...document.querySelectorAll('a > span > span.ng-binding')]
                    .map(span => [Number((span.textContent || '').trim()), span])
            );
            return dezenas.map(numero => {
                const span = mapa.get(numero);
                if (!span) throw new Error(`DEZENA_AUSENTE_NA_CONFERENCIA:${numero}`);
                return {
                    classe: span.closest('a')?.className || '',
                    ariaPressed: span.closest('a')?.getAttribute('aria-pressed'),
                    classeNumero: span.className || ''
                };
            });
        }""",
        list(dezenas),
    )
    return {
        "dezenas": dezenas,
        "estado_alterado": tuple(
            antes != durante
            for antes, durante in zip(selecao["antes"], selecao["durante"])
        ),
        "estado_restaurado": tuple(
            antes == atual for antes, atual in zip(selecao["antes"], depois)
        ),
        "carrinho_acionado": False,
    }


def selecionar_combinacao_para_carrinho(page, combinacao) -> tuple[int, ...]:
    """Seleciona uma combinação validada, sem acionar qualquer botão posterior."""
    validar_url_oficial(page.url)
    if "#/mega-sena" not in page.url:
        raise ErroAutomacaoPortalCef(
            "PAGINA_INCORRETA", "A seleção exige o volante da Mega-Sena."
        )
    dezenas = tuple(sorted({int(dezena) for dezena in combinacao}))
    if len(dezenas) != 6 or any(dezena < 1 or dezena > 60 for dezena in dezenas):
        raise ErroAutomacaoPortalCef(
            "COMBINACAO_INVALIDA", "O piloto exige seis dezenas distintas."
        )
    page.evaluate(
        """dezenas => {
            const spans = [...document.querySelectorAll('a > span > span.ng-binding')];
            const mapa = new Map();
            for (const span of spans) {
                const numero = Number((span.textContent || '').trim());
                if (!Number.isInteger(numero) || numero < 1 || numero > 60) continue;
                if (!mapa.has(numero)) mapa.set(numero, []);
                mapa.get(numero).push(span);
            }
            for (let numero = 1; numero <= 60; numero++) {
                if ((mapa.get(numero) || []).length !== 1) {
                    throw new Error(`VOLANTE_NAO_VALIDADO:${numero}`);
                }
            }
            const carrinhos = [...document.querySelectorAll('button')].filter(
                botao => (botao.textContent || '').replace(/\\s+/g, ' ').trim()
                    === 'Colocar no Carrinho'
            );
            if (carrinhos.length !== 1) {
                throw new Error(`CARRINHO_NAO_IDENTIFICADO:${carrinhos.length}`);
            }
            for (const numero of dezenas) mapa.get(numero)[0].click();
        }""",
        list(dezenas),
    )
    return dezenas


def inspecionar_controles_remocao(page) -> tuple[dict, ...]:
    """Marca controles candidatos visíveis sem acioná-los."""
    validar_url_oficial(page.url)
    candidatos = page.evaluate(
        """() => {
            document.querySelectorAll('[data-msen-remover-piloto]')
                .forEach(elemento => elemento.removeAttribute('data-msen-remover-piloto'));
            const vistos = new Set();
            const controles = [];
            const elementos = [...document.querySelectorAll('button, a, [role="button"]')];
            for (const elemento of elementos) {
                if (!elemento.getClientRects().length) continue;
                const texto = (elemento.textContent || '').replace(/\\s+/g, ' ').trim();
                const titulo = elemento.getAttribute('title') || '';
                const aria = elemento.getAttribute('aria-label') || '';
                const classe = typeof elemento.className === 'string' ? elemento.className : '';
                const descendente = elemento.querySelector(
                    '[class*="trash" i], [class*="remove" i], [class*="exclu" i], [class*="lixeira" i]'
                );
                const sinal = [texto, titulo, aria, classe].join(' ');
                if (!/remov|exclu|lixeira|trash/i.test(sinal) && !descendente) continue;
                if (vistos.has(elemento)) continue;
                vistos.add(elemento);
                const indice = controles.length;
                elemento.setAttribute('data-msen-remover-piloto', String(indice));
                controles.push({
                    indice,
                    tag: elemento.tagName.toLowerCase(),
                    texto: texto.slice(0, 80),
                    titulo: titulo.slice(0, 80),
                    aria: aria.slice(0, 80),
                    classe: classe.trim().split(/\\s+/).slice(0, 6).join('.')
                });
            }
            return controles;
        }"""
    )
    return tuple(candidatos)


def inspecionar_resumo_carrinho(page) -> dict:
    """Obtém somente quantidade e valores monetários do menor contêiner comum."""
    validar_url_oficial(page.url)
    return page.evaluate(
        """() => {
            const controles = [...document.querySelectorAll(
                'a.data-remover_aposta_carrinho_resumido'
            )].filter(elemento => elemento.getClientRects().length);
            if (!controles.length) return {itens: 0, valores: []};
            let conteiner = controles[0];
            while (conteiner && !controles.every(controle => conteiner.contains(controle))) {
                conteiner = conteiner.parentElement;
            }
            const extrairValores = elemento => {
                const texto = (elemento?.textContent || '').replace(/\\s+/g, ' ');
                return [...new Set(
                    [...texto.matchAll(/R\\$\\s*\\d+(?:[.,]\\d{3})*,\\d{2}/g)]
                        .map(resultado => resultado[0].replace(/\\s+/g, ' '))
                )];
            };
            const resumoCarrinho = controles[0].closest('.volantes-box') || conteiner;
            const valoresResumo = extrairValores(resumoCarrinho);
            const texto = (conteiner?.textContent || '').replace(/\\s+/g, ' ');
            const valores = [...texto.matchAll(/R\\$\\s*\\d+(?:[.,]\\d{3})*,\\d{2}/g)]
                .map(resultado => resultado[0].replace(/\\s+/g, ' '));
            const camadas = [];
            let cursor = conteiner;
            for (let nivel = 0; cursor && nivel < 10; nivel++, cursor = cursor.parentElement) {
                const valoresCamada = extrairValores(cursor);
                if (valoresCamada.length) {
                    camadas.push({
                        nivel,
                        tag: cursor.tagName.toLowerCase(),
                        classe: typeof cursor.className === 'string'
                            ? cursor.className.trim().split(/\\s+/).slice(0, 6).join('.') : '',
                        valores: valoresCamada
                    });
                }
            }
            return {
                itens: controles.length,
                valores: [...new Set(valores)],
                valor_unitario: valoresResumo[0] || null,
                valor_total: valoresResumo.at(-1) || null,
                camadas
            };
        }"""
    )


def validar_url_oficial(url: str) -> None:
    partes = urlparse(url)
    if partes.scheme != "https" or partes.hostname not in DOMINIOS_OFICIAIS:
        raise ErroAutomacaoPortalCef(
            "DOMINIO_NAO_OFICIAL", "A inspeção aceita somente o domínio oficial da CAIXA."
        )


def inspecionar_area_publica(page, url: str) -> dict:
    """Abre somente a entrada pública; não autentica nem interage com jogos."""
    validar_url_oficial(url)
    resposta = page.goto(url, wait_until="domcontentloaded", timeout=30_000)
    url_final = page.url
    validar_url_oficial(url_final)
    return {
        "url_final": url_final,
        "titulo": page.title(),
        "status_http": None if resposta is None else resposta.status,
        "possui_formulario_senha": page.locator('input[type="password"]').count() > 0,
    }


def observar_area_assistida(page) -> dict:
    """Lê somente sinais estruturais seguros; não captura campos nem clica."""
    validar_url_oficial(page.url)
    botoes_numericos = page.locator("button").evaluate_all(
        """elementos => elementos.filter(elemento =>
            /^\\d{1,2}$/.test((elemento.textContent || '').trim())
        ).length"""
    )
    assinaturas_numericas = page.locator("body *").evaluate_all(
        """elementos => {
            const contagens = {};
            for (const elemento of elementos) {
                const texto = (elemento.textContent || '').trim();
                if (!/^\\d{1,2}$/.test(texto) || elemento.children.length) continue;
                const classe = typeof elemento.className === 'string'
                    ? elemento.className.trim().split(/\\s+/).slice(0, 3).join('.')
                    : '';
                const chave = `${elemento.tagName.toLowerCase()}${classe ? '.' + classe : ''}`;
                contagens[chave] = (contagens[chave] || 0) + 1;
            }
            return Object.entries(contagens)
                .sort((a, b) => b[1] - a[1])
                .slice(0, 10)
                .map(([seletor, quantidade]) => ({seletor, quantidade}));
        }"""
    )
    estruturas_numericas = page.locator("body *").evaluate_all(
        """elementos => {
            const assinatura = elemento => {
                if (!elemento) return '-';
                const classe = typeof elemento.className === 'string'
                    ? elemento.className.trim().split(/\\s+/).slice(0, 4).join('.')
                    : '';
                return `${elemento.tagName.toLowerCase()}${classe ? '.' + classe : ''}`;
            };
            const contagens = {};
            for (const elemento of elementos) {
                const texto = (elemento.textContent || '').trim();
                if (!/^\\d{1,2}$/.test(texto) || elemento.children.length) continue;
                const chave = [elemento, elemento.parentElement, elemento.parentElement?.parentElement]
                    .map(assinatura).join(' <= ');
                contagens[chave] = (contagens[chave] || 0) + 1;
            }
            return Object.entries(contagens)
                .sort((a, b) => b[1] - a[1])
                .slice(0, 10)
                .map(([estrutura, quantidade]) => ({estrutura, quantidade}));
        }"""
    )
    acoes_aposta = page.locator("button, a, [role='button']").evaluate_all(
        """elementos => elementos.map(elemento => ({
            texto: (elemento.textContent || '').replace(/\\s+/g, ' ').trim(),
            tag: elemento.tagName.toLowerCase(),
            classe: typeof elemento.className === 'string'
                ? elemento.className.trim().split(/\\s+/).slice(0, 4).join('.') : ''
        })).filter(item => /apost|carrinho|inclu|adicion|finaliz/i.test(item.texto))
          .slice(0, 20)"""
    )
    return {
        "url_final": page.url,
        "titulo": page.title(),
        "protecao_azion": "azion" in page.title().lower(),
        "possui_formulario_senha": page.locator('input[type="password"]').count() > 0,
        "referencias_mega_sena": page.get_by_text("Mega-Sena", exact=True).count(),
        "botoes_numericos": botoes_numericos,
        "elementos_numericos": sum(
            item["quantidade"] for item in assinaturas_numericas
        ),
        "assinaturas_numericas": assinaturas_numericas,
        "estruturas_numericas": estruturas_numericas,
        "acoes_aposta": acoes_aposta,
        "iframes": page.locator("iframe").count(),
        "atributos_dezena": page.locator(
            "[data-dezena], [data-numero], [data-number]"
        ).count(),
        "acoes_finais_visiveis": sum(
            page.get_by_text(rotulo, exact=True).count()
            for rotulo in ("Confirmar", "Finalizar", "Pagar")
        ),
    }


def preencher_fixture_controlada(page, combinacoes, seletores=None) -> tuple[dict, ...]:
    """Exercita seletores apenas em fixture local, nunca no portal oficial."""
    if urlparse(page.url).hostname in DOMINIOS_OFICIAIS:
        raise ErroAutomacaoPortalCef(
            "PREENCHIMENTO_REAL_BLOQUEADO",
            "A Etapa 11 não permite preencher jogos no portal oficial.",
        )
    seletores = seletores or SeletoresControladosCef()
    capturadas = []
    for combinacao in combinacoes:
        dezenas = tuple(sorted({int(dezena) for dezena in combinacao}))
        if len(dezenas) != 6 or any(dezena < 1 or dezena > 60 for dezena in dezenas):
            raise ErroAutomacaoPortalCef(
                "COMBINACAO_INVALIDA", "Cada combinação deve ter seis dezenas distintas."
            )
        for dezena in dezenas:
            page.locator(seletores.dezena.format(dezena=dezena)).click()
        page.locator(seletores.adicionar).click()
        identificacao = page.locator(seletores.identificacao).last.get_attribute(
            "data-identificacao"
        )
        capturadas.append({"dezenas": dezenas, "identificacao_externa": identificacao})
        page.locator(seletores.limpar).click()
    # O seletor de confirmação é conhecido somente para provar que nunca foi acionado.
    return tuple(capturadas)


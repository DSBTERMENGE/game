import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const html = await readFile(new URL("../selecao-dezenas.html", import.meta.url), "utf8");
const css = await readFile(new URL("../css/selecao-dezenas.css", import.meta.url), "utf8");
const javascript = await readFile(new URL("../js/selecao-dezenas.js", import.meta.url), "utf8");
const graficos = await readFile(new URL("../js/selecao-dezenas-graficos.js", import.meta.url), "utf8");

test("persiste limite e aprovadas do Screener para estudo e registro ativo", () => {
  const inicio = javascript.indexOf("async function iniciarScreenerJogos()");
  const fim = javascript.indexOf("async function proteger(acao)", inicio);
  const rotina = javascript.slice(inicio, fim);
  assert.match(rotina, /let idEstudo = previaJogos\.id_estudo_configuracao/);
  assert.match(rotina, /if \(!idEstudo\)/);
  assert.match(rotina, /"\/api\/selecao-dezenas\/estudos"/);
  assert.match(rotina, /numero_concurso_alvo: previaJogos\.concurso/);
  assert.match(rotina, /numero_concurso_corte: previaJogos\.numero_concurso_corte/);
  assert.match(rotina, /`\/api\/selecao-dezenas\/estudos\/\$\{idEstudo\}\/screener`/);
  assert.match(rotina, /quantidade_maxima_jogos: configuracao\.quantidade/);
  assert.match(rotina, /quantidade_combinacoes_aprovadas: Number\(resultado\.total_aprovado\)/);
});

test("oferece diagnostico e atualizacao explicita dos resultados", () => {
  assert.match(html, /id="botao-atualizar-resultados"/);
  assert.match(html, /id="dialogo-atualizacao-resultados"/);
  assert.match(html, /id="dialogo-progresso-atualizacao-resultados"/);
  assert.match(javascript, /\/api\/resultados\/atualizacao/);
  assert.match(javascript, /estado !== "DESATUALIZADO"/);
});

test("exige resultados oficiais atualizados antes de registrar combinacoes CEF", () => {
  const inicio = javascript.indexOf("async function abrirConfirmacaoCombinacoes()");
  const fim = javascript.indexOf("async function confirmarCombinacoes()", inicio);
  const rotina = javascript.slice(inicio, fim);
  assert.match(rotina, /fetch\("\/api\/resultados\/atualizacao"\)/);
  assert.match(rotina, /diagnostico\.estado !== "ATUALIZADO"/);
  assert.match(rotina, /apresentarDiagnosticoAtualizacao/);
  assert.ok(
    rotina.indexOf('diagnostico.estado !== "ATUALIZADO"')
      < rotina.indexOf("dialogo_confirmar_combinacoes.showModal"),
    "a atualização deve ser validada antes da confirmação do registro",
  );
});

test("recarrega somente o registro ativo do concurso-alvo atual", () => {
  const inicio = javascript.indexOf("async function recarregarRegistroAtivo()");
  const fim = javascript.indexOf("function alternarTabelaPrevisoes()", inicio);
  const rotina = javascript.slice(inicio, fim);
  assert.match(javascript, /\/api\/selecao-dezenas\/registro-ativo-atual/);
  assert.match(rotina, /consultarRegistroAtivoAtual\(\)/);
  assert.match(rotina, /Ainda não há um registro ativo para o concurso-alvo/);
  assert.match(rotina, /renderizarPrevisoesRegistradas\(\[dados\.registro_ativo\]\)/);
  assert.doesNotMatch(rotina, /sort\(/);
  assert.ok(rotina.indexOf("if (!dados.registro_ativo)") < rotina.indexOf("estudoAtual = null"),
    "a ausência deve preservar o estudo exibido");
});

test("filtra registros históricos também na abertura e após selecionar dezenas", () => {
  const inicioCarga = javascript.indexOf("async function carregarPrevisoesRegistradas()");
  const fimCarga = javascript.indexOf("async function recarregarRegistroAtivo()", inicioCarga);
  const rotinaCarga = javascript.slice(inicioCarga, fimCarga);
  const inicioPrevia = javascript.indexOf("async function calcularPrevia()");
  const fimPrevia = javascript.indexOf("function abrirConfirmacaoConfiguracao()", inicioPrevia);
  const rotinaPrevia = javascript.slice(inicioPrevia, fimPrevia);
  assert.match(javascript, /Number\(registro\.numero_concurso_alvo\) === concursoAtual/);
  assert.match(rotinaCarga, /consultarRegistroAtivoAtual/);
  assert.match(rotinaCarga, /renderizarPrevisoesRegistradas\(\[dados\.registro_ativo\]\)/);
  assert.match(rotinaCarga, /Ainda não há registro ativo para o concurso-alvo/);
  assert.match(rotinaCarga, /preencherConfiguracao\(itemConfiguracao\.configuracao\)/);
  assert.match(rotinaPrevia, /filtrarRegistroConcursoAtual/);
  assert.match(rotinaPrevia, /Number\(analise\.concurso_alvo\)/);
});

test("protege o recarregamento enquanto a página inicializa", () => {
  const inicioConfirmacao = javascript.indexOf("async function confirmarRegistro()");
  const fimConfirmacao = javascript.indexOf("function configuracaoEstudoSelecionada()", inicioConfirmacao);
  const rotinaConfirmacao = javascript.slice(inicioConfirmacao, fimConfirmacao);
  assert.match(rotinaConfirmacao, /configuracoes\.find/);
  assert.match(rotinaConfirmacao, /configuracao_gravada_selecao\.value = String\(itemConfiguracao\.id_configuracao_selecao\)/);
  assert.match(rotinaConfirmacao, /preencherConfiguracao\(itemConfiguracao\.configuracao\)/);
  assert.match(rotinaConfirmacao, /atualizarConcursoAlvoRegistro\(nova\.concurso_alvo_inicial\)/);
  assert.ok(
    rotinaConfirmacao.indexOf("preencherConfiguracao(itemConfiguracao.configuracao)")
      < rotinaConfirmacao.indexOf("renderizarPrevisoesRegistradas(detalhes.detalhes)"),
    "a configuracao nova deve ser selecionada antes de renderizar a tabela",
  );
  assert.match(html, /id="botao-recarregar-previsoes"[^>]*disabled/);
  assert.match(javascript, /await carregarConfiguracoes\(\)/);
  assert.match(javascript, /botao_recarregar_previsoes\.disabled = false/);
});

test("mostra andamento não cancelável ao localizar o registro ativo", () => {
  assert.match(html, /id="dialogo-progresso-registro-ativo"/);
  assert.match(html, /Aguarde\. Localizando o registro ativo do concurso-alvo/);
  assert.match(javascript, /dialogo_progresso_registro_ativo\.showModal\(\)/);
  assert.match(javascript, /dialogo_progresso_registro_ativo\.close\(\)/);
  assert.match(javascript, /dialogo_progresso_registro_ativo\.addEventListener\("cancel"/);
});

test("página possui navegação e blocos da subetapa 23.10", () => {
  assert.match(html, /aria-current="page">Seleção de dezenas/);
  for (const id of [
    "form-configuracao-selecao", "titulo-concurso-alvo", "controles-backtest-selecao",
    "backtest-configuracao",
    "painel-jogos",
    "botao-gerar-backtest", "estado-backtest", "relatorio-backtest",
    "grafico-backtest-quantidade", "grafico-backtest-acertos",
  ]) assert.match(html, new RegExp(`id="${id}"`));
  assert.match(html, /js\/selecao-dezenas\.js/);
});

test("página abre a ajuda operacional central", () => {
  assert.match(html, /id="botao-ajuda-selecao"/);
  assert.match(html, /ajuda\.html\?origem=%2Fselecao-dezenas\.html#pagina-selecao-dezenas/);
  assert.doesNotMatch(html, /<dialog id="dialogo-ajuda-selecao"/);
});

test("javascript usa os endpoints da API e prepara jogos sem gravação", () => {
  for (const trecho of [
    "/api/selecao-dezenas/configuracoes", "/api/selecao-dezenas/previa",
    "/api/selecao-dezenas/previsoes",
    "/jogos/previa", "/api/selecao-dezenas/backtests",
  ]) assert.match(javascript, new RegExp(trecho.replaceAll("/", "\\/")));
  assert.match(javascript, /criarModalAndamento/);
  assert.match(javascript, /dialogo_previa_backtest\.showModal/);
  assert.match(javascript, /Dados analíticos da configuração/);
  assert.match(javascript, /Esta análise é momentânea e não foi armazenada/);
  assert.match(html, /id="dialogo-confirmar-registro"/);
  assert.match(html, /id="registro-confirmacao"/);
  assert.match(html, /id="dialogo-confirmar-configuracao"/);
  assert.match(html, /Nenhuma configuração será criada até sua confirmação/);
  assert.match(html, /Confirmar e salvar/);
  assert.match(javascript, /NOME_CONFIGURACAO_EXISTENTE/);
  assert.doesNotMatch(javascript, /const rotulo = `\$\{item\.id_configuracao_selecao\}/);
  assert.match(html, /Cancelar — não registrar/);
  assert.match(html, /Confirmar e tornar ativa/);
  assert.doesNotMatch(html, /Executar e gravar backtest/);
  assert.doesNotMatch(html, /Confirmar e gravar backtest/);
  assert.match(html, /Selecione uma configuração/);
  assert.doesNotMatch(html, /id="backtest-final"/);
  assert.match(javascript, /id_configuracao_selecao: idConfiguracao/);
  assert.match(javascript, /renderizarGraficosBacktest/);
  assert.match(graficos, /concurso \+= 100/);
  assert.match(graficos, /nivel\.premiado \? "premiado" : "sem-premio"/);
  assert.match(javascript, /Operação cancelada\. Nenhum dado foi gravado/);
  assert.match(html, /Formação de jogos com as dezenas selecionadas/);
  assert.match(html, /id="jogos-quantidade-solicitada"/);
  assert.match(html, /id="jogos-valor-unitario"/);
  assert.match(html, /id="jogos-valor-previsto"/);
  assert.match(html, /id="dialogo-previa-jogos"/);
  assert.match(html, /id="botao-iniciar-screener-jogos"[^>]*disabled/);
  assert.doesNotMatch(javascript, /autorizar_persistencia/);
  assert.doesNotMatch(javascript, /method:\s*"POST"[^}]*\/jogos/s);
});

test("layout possui duas colunas e adaptação responsiva", () => {
  assert.match(css, /\.selecao-duas-colunas\s*\{[^}]*grid-template-columns:\s*1fr 1fr/s);
  assert.match(css, /@media \(max-width: 950px\)/);
  assert.match(css, /\.selecao-diagrama-faixa svg/);
  assert.match(css, /\.backtest-grafico__grade-vertical/);
  assert.match(css, /\.backtest-grafico__nivel--premiado/);
});

test("modal comparativo usa linhas e espaçamentos verticais compactos", () => {
  assert.match(css, /#dialogo-comparar-estudos \.selecao-previa__conteudo \{ padding: \.35rem 1rem \.45rem; \}/);
  assert.match(css, /#resumo-comparar-estudos \{ margin: 0 0 \.35rem; \}/);
  assert.match(css, /height: 1\.7rem/);
  assert.match(css, /input\[type="radio"\][^}]*min-height: \.9rem/);
  assert.match(css, /\.legenda-comparar-estudos \{ margin: \.4rem 0 0/);
});

test("compara somente configurações estudadas no concurso atual", () => {
  assert.match(html, /id="dialogo-comparar-estudos"/);
  assert.match(html, /id="corpo-comparar-estudos"/);
  assert.match(javascript, /\/api\/selecao-dezenas\/estudos\/concurso\/\$\{concurso\}/);
  assert.match(javascript, /aprovada >= 80 && aprovada <= 120/);
  assert.match(javascript, /Screener não executado/);
  assert.match(javascript, /Registro ativo/);
  assert.match(css, /tr\.estudo-recomendado/);
  assert.match(html, /id="botao-escolher-estudo-ativo"[^>]*disabled/);
  assert.match(javascript, /name = "estudo-registro-ativo"/);
  assert.match(javascript, /Confirma tornar a configuração/);
  assert.match(javascript, /dialogo_confirmar_registro\.showModal/);
  assert.doesNotMatch(javascript, /Execute o Screener antes de escolher esta configuração/);
  assert.match(javascript, /\/estudos\/\$\{idEstudo\}\/ativacao/);
  assert.match(javascript, /O registro ativo foi mantido\. Nenhum dado foi alterado/);
});

test("inclui e marca o registro ativo sem exigir Screener", () => {
  const inicio = javascript.indexOf("async function abrirComparacaoEstudos()");
  const fim = javascript.indexOf("function continuarEscolhaEstudoAtivo()", inicio);
  const rotina = javascript.slice(inicio, fim);
  assert.match(rotina, /consultarRegistroAtivoAtual\(\)/);
  assert.match(rotina, /chave_escolha: "registro-ativo-atual"/);
  assert.match(rotina, /registro_ativo: true/);
  assert.match(rotina, /escolha\.checked = Boolean\(estudo\.registro_ativo\)/);
  assert.doesNotMatch(rotina, /escolha\.disabled = aprovada == null/);
});

test("abre a comparação pelos dados persistidos mesmo sem estudo temporário", () => {
  const inicio = javascript.indexOf("async function abrirComparacaoEstudos()");
  const fim = javascript.indexOf("function continuarEscolhaEstudoAtivo()", inicio);
  const rotina = javascript.slice(inicio, fim);
  assert.doesNotMatch(rotina, /estudoAtual\?\.numero_concurso_alvo/);
  assert.match(rotina, /const dadosAtivo = await consultarRegistroAtivoAtual\(\)/);
  assert.match(rotina, /numero_concurso_alvo/);
  assert.match(rotina, /Nenhuma configuração foi testada para este concurso/);
});

test("oferece confirmação para calcular somente configurações faltantes", () => {
  assert.match(html, /id="botao-calcular-configuracoes-faltantes"[^>]*disabled/);
  assert.match(html, /id="dialogo-confirmar-calculo-configuracoes"/);
  assert.match(html, /limite comparativo de <strong>120 combinações aprovadas/);
  const inicio = javascript.indexOf("async function abrirComparacaoEstudos()");
  const fim = javascript.indexOf("function continuarEscolhaEstudoAtivo()", inicio);
  const rotina = javascript.slice(inicio, fim);
  assert.match(rotina, /semEstudo: configuracoes\.filter/);
  assert.match(rotina, /semScreener: estudosPersistidos\.filter/);
  assert.match(rotina, /quantidade_combinacoes_aprovadas == null/);
  assert.match(rotina, /botao_calcular_configuracoes_faltantes\.disabled = totalPendencias === 0/);
  assert.match(rotina, /Serão processadas \$\{total\} configuração\(ões\)/);
});

test("calcula e persiste sequencialmente os estudos ainda ausentes", () => {
  const inicio = javascript.indexOf("async function calcularEstudosFaltantes()");
  const fim = javascript.indexOf("function continuarEscolhaEstudoAtivo()", inicio);
  const rotina = javascript.slice(inicio, fim);
  assert.match(rotina, /pendenciasCalculoConfiguracoes\.semEstudo/);
  assert.match(rotina, /for \(const item of pendentes\)/);
  assert.match(rotina, /fetch\("\/api\/selecao-dezenas\/previa"/);
  assert.match(rotina, /fetch\("\/api\/selecao-dezenas\/estudos"/);
  assert.match(rotina, /id_configuracao_selecao: item\.id_configuracao_selecao/);
  assert.match(rotina, /dezenas: analise\.dezenas_retornadas/);
  assert.match(rotina, /await abrirComparacaoEstudos\(\)/);
});

test("aplica Screener 120 nos pendentes e permite encerrar o lote com segurança", () => {
  assert.match(html, /id="dialogo-progresso-calculo-configuracoes"/);
  assert.match(html, /id="botao-interromper-calculo-configuracoes"/);
  const inicio = javascript.indexOf("async function calcularEstudosFaltantes()");
  const fim = javascript.indexOf("function continuarEscolhaEstudoAtivo()", inicio);
  const rotina = javascript.slice(inicio, fim);
  assert.match(rotina, /estudosParaScreener = \[\.\.\.pendenciasCalculoConfiguracoes\.semScreener\]/);
  assert.match(rotina, /estudosParaScreener\.push\(\{/);
  assert.match(rotina, /quantidade_maxima_jogos: 120/);
  assert.match(rotina, /quantidade_combinacoes_aprovadas: Number\(resultado\.total_aprovado\)/);
  assert.match(rotina, /if \(interromperCalculoConfiguracoes\) break/);
  assert.match(rotina, /Os resultados foram preservados/);
  assert.match(javascript, /function solicitarInterrupcaoCalculoConfiguracoes\(\)/);
  assert.match(javascript, /dialogo_progresso_calculo_configuracoes\.addEventListener\("cancel"/);
});

test("continua após falha isolada e deixa a pendência disponível para retomada", () => {
  const inicio = javascript.indexOf("async function calcularEstudosFaltantes()");
  const fim = javascript.indexOf("function solicitarInterrupcaoCalculoConfiguracoes()", inicio);
  const rotina = javascript.slice(inicio, fim);
  assert.match(rotina, /const falhas = \[\]/);
  assert.match(rotina, /Operação \$\{operacaoAtual\} de \$\{totalOperacoes\}/);
  assert.match(rotina, /falhas\.push\(`\$\{item\.configuracao\.nome\}: \$\{erro\.message\}`\)/);
  assert.match(rotina, /falhas\.push\(`\$\{nome\}: \$\{erro\.message\}`\)/);
  assert.match(rotina, /As pendências podem ser retomadas/);
  assert.match(rotina, /await abrirComparacaoEstudos\(\)/);
});

test("mostra atividade contínua e envia somente o contrato aceito da configuração", () => {
  assert.match(html, /id="dialogo-progresso-calculo-configuracoes"/);
  assert.match(html, /modal-andamento__barra--indeterminada/);
  assert.match(html, /id="duracao-progresso-calculo-configuracoes"/);
  const inicio = javascript.indexOf("async function calcularEstudosFaltantes()");
  const fim = javascript.indexOf("function solicitarInterrupcaoCalculoConfiguracoes()", inicio);
  const rotina = javascript.slice(inicio, fim);
  assert.match(rotina, /const configuracaoCalculo = \{/);
  assert.match(rotina, /observacao: item\.configuracao\.observacao \|\| ""/);
  assert.match(rotina, /JSON\.stringify\(\{ configuracao: configuracaoCalculo \}\)/);
  assert.doesNotMatch(rotina, /JSON\.stringify\(\{ configuracao: item\.configuracao \}\)/);
  assert.match(rotina, /relogioCalculoConfiguracoes = window\.setInterval/);
  assert.match(rotina, /window\.clearInterval\(relogioCalculoConfiguracoes\)/);
  assert.match(rotina, /await abrirComparacaoEstudos\(\)/);
});

test("exibe Retido e ordena por dezenas e impacto decrescentes", () => {
  assert.match(html, /Retido \(%\)/);
  assert.match(html, /combinações examinadas que foram barradas pelos filtros/);
  const inicio = javascript.indexOf("async function abrirComparacaoEstudos()");
  const fim = javascript.indexOf("function abrirConfirmacaoCalculoConfiguracoes()", inicio);
  const rotina = javascript.slice(inicio, fim);
  assert.match(rotina, /Number\(b\.quantidade_dezenas\) - Number\(a\.quantidade_dezenas\)/);
  assert.match(rotina, /quantidade_combinacoes_excluidas/);
  assert.match(rotina, /quantidade_combinacoes_examinadas/);
  assert.match(rotina, /return retido\(b\) - retido\(a\)/);
  assert.match(javascript, /quantidade_combinacoes_examinadas: Number\(resultado\.total_recebido\)/);
  assert.match(javascript, /screener_interrompido_limite: Boolean\(resultado\.interrompido_por_limite\)/);
});

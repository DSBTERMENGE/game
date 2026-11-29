import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const html = await readFile(new URL("../selecao-dezenas.html", import.meta.url), "utf8");
const css = await readFile(new URL("../css/selecao-dezenas.css", import.meta.url), "utf8");
const javascript = await readFile(new URL("../js/selecao-dezenas.js", import.meta.url), "utf8");
const graficos = await readFile(new URL("../js/selecao-dezenas-graficos.js", import.meta.url), "utf8");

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

test("nao recarrega como atual um registro ativo de concurso antigo", () => {
  const inicio = javascript.indexOf("async function recarregarRegistroAtivo()");
  const fim = javascript.indexOf("function alternarTabelaPrevisoes()", inicio);
  const rotina = javascript.slice(inicio, fim);
  assert.match(rotina, /diagnostico\?\.ultimo_local\?\.numero/);
  assert.match(rotina, /concursoRegistro !== concursoAtual/);
  assert.match(rotina, /Registro ativo desatualizado/);
  assert.match(rotina, /Registrar dezenas para o concurso/);
  assert.ok(
    rotina.indexOf("concursoRegistro !== concursoAtual")
      < rotina.indexOf("estudoAtual = null"),
    "o registro antigo deve ser bloqueado antes de alterar o estudo exibido",
  );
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
  assert.match(javascript, /Execute o Screener antes de escolher esta configuração/);
  assert.match(javascript, /\/estudos\/\$\{idEstudo\}\/ativacao/);
  assert.match(javascript, /O registro ativo foi mantido\. Nenhum dado foi alterado/);
});

import { formatarDezenas, montarConfiguracao } from "./selecao-dezenas-controles.js";
import { criarModalAndamento } from "./modal-andamento.js";
import { renderizarGraficosBacktest } from "./selecao-dezenas-graficos.js";
import { criarFluxoCadastroConfirmado } from "./fluxo-cadastro-confirmado.js";

const e = Object.fromEntries([
  "mensagem-selecao", "form-configuracao-selecao", "configuracao-gravada-selecao", "selecao-nome", "selecao-fator-k",
  "selecao-fator-j", "selecao-observacao", "estado-edicao-configuracao",
  "botao-nova-configuracao", "botao-editar-configuracao", "botao-excluir-configuracao",
  "botao-previa-selecao", "botao-salvar-configuracao",
  "resultado-previa-selecao", "botao-atualizar-previsao", "botao-recarregar-previsoes",
  "botao-expandir-previsoes", "cabecalho-registros-screener", "tabela-previsoes",
  "resumo-previsao", "corpo-previsoes",
  "backtest-configuracao", "backtest-inicial", "estado-backtest",
  "painel-jogos", "jogos-origem-concurso", "jogos-origem-configuracao",
  "jogos-origem-dezenas", "jogos-origem-combinacoes", "jogos-quantidade-solicitada",
  "jogos-valor-unitario", "jogos-valor-previsto", "estado-configuracao-jogos",
  "botao-conferir-jogos", "dialogo-pendencias-jogos", "pendencias-jogos-lista",
  "dialogo-previa-jogos", "previa-jogos-concurso",
  "previa-jogos-configuracao", "previa-jogos-dezenas", "previa-jogos-combinacoes",
  "previa-jogos-quantidade", "previa-jogos-valor-unitario",
  "previa-jogos-valor-previsto", "botao-iniciar-screener-jogos",
  "dialogo-progresso-screener-jogos", "progresso-screener-jogos-etapa",
  "progresso-screener-jogos-total", "progresso-screener-jogos-duracao",
  "resultado-screener-jogos", "screener-total-universo", "screener-total-examinado",
  "screener-excluidos-estatisticos", "screener-excluidos-geometricos",
  "screener-excluidos-padroes", "screener-total-excluido",
  "screener-total-aprovado", "screener-estado-lista",
  "botao-relatorio-detalhado-screener", "dialogo-relatorio-detalhado-screener",
  "corpo-relatorio-detalhado-screener",
  "dialogo-confirmar-combinacoes", "encerramento-configuracao",
  "encerramento-concurso", "encerramento-quantidade", "botao-confirmar-combinacoes",
  "botao-registrar-selecao", "botao-exportar-selecao",
  "screener-tabela-aprovadas", "screener-corpo-aprovadas",
  "dialogo-aviso-registro", "titulo-aviso-registro", "mensagem-aviso-registro",
  "dialogo-progresso-registro-ativo",
  "dialogo-confirmar-registro", "registro-confirmacao", "registro-configuracao", "registro-concurso",
  "registro-corte", "registro-quantidade", "registro-dezenas", "registro-combinacoes",
  "botao-cancelar-registro", "botao-confirmar-registro",
  "dialogo-comparar-estudos", "titulo-comparar-estudos",
  "resumo-comparar-estudos", "corpo-comparar-estudos",
  "botao-escolher-estudo-ativo", "botao-calcular-configuracoes-faltantes",
  "dialogo-confirmar-calculo-configuracoes", "resumo-calculo-configuracoes",
  "botao-confirmar-calculo-configuracoes",
  "dialogo-progresso-calculo-configuracoes", "etapa-progresso-calculo-configuracoes",
  "duracao-progresso-calculo-configuracoes", "botao-interromper-calculo-configuracoes",
  "dialogo-confirmar-configuracao", "titulo-confirmar-configuracao",
  "configuracao-confirmar-nome", "configuracao-confirmar-k",
  "configuracao-confirmar-j", "configuracao-confirmar-observacao",
  "botao-confirmar-configuracao",
  "botao-gerar-backtest", "relatorio-backtest",
  "periodo-backtest", "resumo-backtest",
  "classes-backtest", "grafico-backtest-quantidade", "grafico-backtest-acertos",
  "botao-fechar-backtest", "dialogo-previa-backtest",
  "previa-backtest-configuracao", "previa-backtest-resultados",
  "previa-backtest-periodo", "previa-backtest-quantidade",
  "botao-confirmar-backtest",
  "botao-atualizar-resultados", "dialogo-atualizacao-resultados",
  "titulo-atualizacao-resultados", "mensagem-atualizacao-resultados",
  "detalhes-atualizacao-resultados", "atualizacao-ultimo-local",
  "atualizacao-ultimo-caixa", "atualizacao-proximo-caixa", "atualizacao-pendentes",
  "botao-confirmar-atualizacao-resultados",
  "dialogo-progresso-atualizacao-resultados", "duracao-atualizacao-resultados",
].map((id) => [id.replaceAll("-", "_"), document.getElementById(id)]));

let configuracoes = [];
let estudoAtual = null;
let previsoesRegistradasAtuais = [];
let alvoJogos = null;
let previaJogos = null;
let detalhamentoScreener = [];
let combinacoesAprovadasScreener = [];
let solicitacaoRegistro = null;
let modalBacktest = null;
let solicitacaoBacktest = null;
let idBacktest = null;
let contextoBacktest = null;
let relogioProgressoScreener = null;
let formularioBaseConfiguracao = "";
let configuracaoPendente = false;
let configuracaoSelecionadaAnterior = "";
let idConfiguracaoEmEdicao = null;
let diagnosticoAtualizacaoResultados = null;
let relogioAtualizacaoResultados = null;
let estudosComparados = [];
let pendenciasCalculoConfiguracoes = { semEstudo: [], semScreener: [] };
let interromperCalculoConfiguracoes = false;
let relogioCalculoConfiguracoes = null;

function dataConcursoTexto(valor) {
  if (!valor) return "data não informada";
  const [ano, mes, dia] = valor.split("-");
  return `${dia}/${mes}/${ano}`;
}

function concursoDiagnosticoTexto(concurso) {
  if (!concurso) return "—";
  return `${Number(concurso.numero).toLocaleString("pt-BR")} — ${dataConcursoTexto(concurso.data)}`;
}

function apresentarDiagnosticoAtualizacao(diagnostico) {
  diagnosticoAtualizacaoResultados = diagnostico;
  const estado = diagnostico?.estado || "ERRO";
  const titulos = {
    ATUALIZADO: "Resultados atualizados",
    DESATUALIZADO: "Atualização disponível",
    DIVERGENTE: "Resultados divergentes",
    CAIXA_INDISPONIVEL: "Consulta indisponível",
    ERRO: "Não foi possível verificar",
  };
  e.titulo_atualizacao_resultados.textContent = titulos[estado] || titulos.ERRO;
  e.mensagem_atualizacao_resultados.textContent = diagnostico?.mensagem
    || "Não foi possível verificar a atualização dos resultados.";
  e.mensagem_atualizacao_resultados.dataset.tipo = estado === "ATUALIZADO"
    ? "sucesso" : (["DIVERGENTE", "CAIXA_INDISPONIVEL", "ERRO"].includes(estado) ? "erro" : "");
  e.atualizacao_ultimo_local.textContent = concursoDiagnosticoTexto(diagnostico?.ultimo_local);
  e.atualizacao_ultimo_caixa.textContent = concursoDiagnosticoTexto(diagnostico?.ultimo_caixa);
  e.atualizacao_proximo_caixa.textContent = diagnostico?.proximo_concurso_caixa
    ? `${Number(diagnostico.proximo_concurso_caixa).toLocaleString("pt-BR")} — ${dataConcursoTexto(diagnostico.data_proximo_concurso_caixa)}`
    : "—";
  e.atualizacao_pendentes.textContent = diagnostico?.quantidade_pendente
    ? `${Number(diagnostico.quantidade_pendente).toLocaleString("pt-BR")} — concursos ${diagnostico.primeiro_concurso_pendente} a ${diagnostico.ultimo_concurso_pendente}`
    : "Nenhum";
  e.detalhes_atualizacao_resultados.hidden = estado === "ERRO" || diagnostico?.ocultar_detalhes === true;
  e.botao_confirmar_atualizacao_resultados.hidden = estado !== "DESATUALIZADO";
  if (estado === "DESATUALIZADO") {
    e.botao_confirmar_atualizacao_resultados.textContent = `Atualizar ${diagnostico.quantidade_pendente} concurso(s)`;
  }
}

async function consultarDiagnosticoAtualizacao() {
  e.botao_atualizar_resultados.disabled = true;
  try {
    const resposta = await fetch("/api/resultados/atualizacao");
    const dados = await resposta.json().catch(() => ({}));
    if (dados.diagnostico) apresentarDiagnosticoAtualizacao(dados.diagnostico);
    else throw new Error(dados.erro?.mensagem || "Não foi possível consultar os resultados.");
  } catch (erro) {
    apresentarDiagnosticoAtualizacao({ estado: "ERRO", mensagem: erro.message });
  } finally {
    e.botao_atualizar_resultados.disabled = false;
  }
  e.dialogo_atualizacao_resultados.showModal();
}

function iniciarRelogioAtualizacao() {
  const inicio = performance.now();
  e.duracao_atualizacao_resultados.textContent = "0,0 s";
  relogioAtualizacaoResultados = window.setInterval(() => {
    const segundos = (performance.now() - inicio) / 1000;
    e.duracao_atualizacao_resultados.textContent = `${segundos.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} s`;
  }, 200);
}

function pararRelogioAtualizacao() {
  if (relogioAtualizacaoResultados !== null) window.clearInterval(relogioAtualizacaoResultados);
  relogioAtualizacaoResultados = null;
}

async function confirmarAtualizacaoResultados() {
  if (diagnosticoAtualizacaoResultados?.estado !== "DESATUALIZADO") return;
  e.dialogo_atualizacao_resultados.close("atualizar");
  e.dialogo_progresso_atualizacao_resultados.showModal();
  iniciarRelogioAtualizacao();
  try {
    const dados = await respostaJson(await fetch("/api/resultados/atualizacao", { method: "POST" }));
    let diagnosticoFinal = {
      estado: "ATUALIZADO", atualizado: true,
      mensagem: dados.mensagem, quantidade_pendente: 0,
    };
    try {
      const consulta = await respostaJson(await fetch("/api/resultados/atualizacao"));
      if (consulta.diagnostico) diagnosticoFinal = consulta.diagnostico;
    } catch (_erroConsultaFinal) {
      // A sincronização já foi concluída; conserva o sucesso mesmo se a
      // conferência complementar estiver temporariamente indisponível.
    }
    apresentarDiagnosticoAtualizacao({
      ...diagnosticoFinal,
      mensagem: dados.mensagem || diagnosticoFinal.mensagem,
    });
  } catch (erro) {
    apresentarDiagnosticoAtualizacao({ estado: "ERRO", mensagem: erro.message });
  } finally {
    pararRelogioAtualizacao();
    if (e.dialogo_progresso_atualizacao_resultados.open) e.dialogo_progresso_atualizacao_resultados.close();
  }
  e.dialogo_atualizacao_resultados.showModal();
}

function estadoBrutoConfiguracao() {
  return JSON.stringify({
    nome: e.selecao_nome.value,
    fator_k: e.selecao_fator_k.value,
    fator_j: e.selecao_fator_j.value,
    observacao: e.selecao_observacao.value,
  });
}

function fixarEstadoConfiguracao({ pendente = false } = {}) {
  formularioBaseConfiguracao = estadoBrutoConfiguracao();
  configuracaoPendente = pendente;
  configuracaoSelecionadaAnterior = e.configuracao_gravada_selecao.value;
}

function registrarAlteracaoConfiguracao() {
  configuracaoPendente = e.configuracao_gravada_selecao.value === ""
    || estadoBrutoConfiguracao() !== formularioBaseConfiguracao;
}

function confirmarDescarteConfiguracao() {
  if (!configuracaoPendente) return true;
  const descartada = window.confirm(
    "Uma configuração nova ou uma alteração está em andamento. Deseja cancelar essas alterações?",
  );
  if (descartada) configuracaoPendente = false;
  return descartada;
}
async function respostaJson(resposta) {
  const dados = await resposta.json().catch(() => ({}));
  if (!resposta.ok) {
    const codigo = dados.erro?.codigo;
    const mensagens = {
      ASSINATURA_DIVERGENTE: "Não foi possível salvar porque os dados internos ficaram inconsistentes. Nenhuma configuração foi gravada.",
      FALHA_CONFIGURACAO: "Não foi possível salvar a configuração. Nenhuma configuração foi gravada.",
      CONFIGURACAO_INVALIDA: "Não foi possível usar a configuração. Confira os campos preenchidos.",
      CONFIGURACAO_NAO_ENCONTRADA: "A configuração salva não está mais disponível. Selecione outra configuração.",
      NOME_CONFIGURACAO_EXISTENTE: "Já existe uma configuração salva com esse nome. Escolha outro nome.",
      CONFIGURACAO_DUPLICADA: "Já existe uma configuração com os mesmos valores de k e j.",
      CONFIGURACAO_EM_USO: "Esta configuração já foi utilizada e não pode ser alterada ou excluída.",
      FALHA_ATUALIZACAO_CONFIGURACAO: "Não foi possível alterar a configuração.",
      FALHA_EXCLUSAO_CONFIGURACAO: "Não foi possível excluir a configuração.",
    };
    throw new Error(mensagens[codigo] || dados.erro?.mensagem || "Não foi possível concluir a operação. Tente novamente.");
  }
  return dados;
}

function mensagem(texto, tipo = "") {
  e.mensagem_selecao.textContent = texto;
  e.mensagem_selecao.dataset.tipo = tipo;
}

function mensagemConfiguracao(texto) {
  e.estado_edicao_configuracao.textContent = texto;
}

function configuracaoFormulario() {
  return montarConfiguracao({
    nome: e.selecao_nome.value, fator_k: e.selecao_fator_k.value,
    fator_j: e.selecao_fator_j.value, observacao: e.selecao_observacao.value,
  });
}

function formatarParametroNome(valor) {
  const numero = Number(valor);
  if (!Number.isFinite(numero)) return "—";
  const [inteira, decimal = ""] = numero.toFixed(6).replace(/0+$/, "").replace(/\.$/, "").split(".");
  return `${inteira},${decimal.padEnd(2, "0")}`;
}

function atualizarNomeAutomatico() {
  e.selecao_nome.value = `Config: k=${formatarParametroNome(e.selecao_fator_k.value)}; j=${formatarParametroNome(e.selecao_fator_j.value)}`;
}

function definirEdicaoConfiguracao(editavel) {
  e.selecao_nome.disabled = true;
  for (const campo of [e.selecao_fator_k, e.selecao_fator_j, e.selecao_observacao]) {
    campo.disabled = !editavel;
  }
  const possuiSalva = Number(e.configuracao_gravada_selecao.value) > 0;
  e.botao_salvar_configuracao.disabled = !editavel;
  e.botao_editar_configuracao.disabled = editavel || !possuiSalva;
  e.botao_excluir_configuracao.disabled = editavel || !possuiSalva;
  e.botao_atualizar_previsao.disabled = editavel;
  e.botao_atualizar_previsao.title = editavel
    ? "Salve a configuração antes de tornar o estudo uma seleção ativa."
    : "Registrar as dezenas do estudo como seleção ativa do concurso.";
  e.botao_gerar_backtest.title = "Calcular com a configuração escolhida no bloco Backtest.";
  e.estado_edicao_configuracao.textContent = editavel
    ? "Configuração em elaboração: use Selecionar dezenas para testar sem salvar. Salve somente quando decidir mantê-la."
    : "Configuração salva. Use Editar para alterar ou Selecionar dezenas para iniciar um estudo.";
}

function preencherConfiguracao(configuracao, editavel = false, nova = editavel) {
  e.selecao_nome.value = configuracao.nome;
  e.selecao_fator_k.value = configuracao.fator_k;
  e.selecao_fator_j.value = configuracao.fator_j;
  e.selecao_observacao.value = configuracao.observacao ?? "";
  atualizarNomeAutomatico();
  definirEdicaoConfiguracao(editavel);
  idConfiguracaoEmEdicao = null;
  fixarEstadoConfiguracao({ pendente: nova });
}

function adicionarOpcaoNovaTemporaria() {
  let opcao = e.configuracao_gravada_selecao.querySelector('option[value=""]');
  if (!opcao) {
    opcao = new Option("Nova configuração em andamento", "");
    e.configuracao_gravada_selecao.prepend(opcao);
  }
  opcao.textContent = "Nova configuração em andamento";
  opcao.disabled = false;
  e.configuracao_gravada_selecao.value = "";
}

function removerOpcaoNovaTemporaria() {
  e.configuracao_gravada_selecao.querySelector('option[value=""]')?.remove();
}

function iniciarNovaConfiguracao() {
  adicionarOpcaoNovaTemporaria();
  preencherConfiguracao({
    nome: "Config: k=1,00; j=0,00", fator_k: "1.000000",
    fator_j: "0.000000", observacao: "",
  }, true);
}

async function carregarConfiguracoes(idSelecionar = null) {
  const dados = await respostaJson(await fetch("/api/selecao-dezenas/configuracoes"));
  configuracoes = dados.configuracoes || [];
  e.configuracao_gravada_selecao.replaceChildren();
  e.backtest_configuracao.replaceChildren(new Option("Selecione uma configuração", ""));
  for (const item of configuracoes) {
    const rotulo = item.configuracao.nome;
    e.configuracao_gravada_selecao.append(new Option(rotulo, item.id_configuracao_selecao));
    e.backtest_configuracao.append(new Option(rotulo, item.id_configuracao_selecao));
  }
  if (configuracoes.length) {
    const selecionada = configuracoes.find(
      (item) => item.id_configuracao_selecao === Number(idSelecionar),
    ) || configuracoes.at(-1);
    e.configuracao_gravada_selecao.value = selecionada.id_configuracao_selecao;
    preencherConfiguracao(selecionada.configuracao);
    await carregarPrevisoesRegistradas();
    mensagem(`${configuracoes.length} configuração(ões) salva(s). A selecionada está disponível somente para leitura.`, "sucesso");
  } else {
    iniciarNovaConfiguracao();
    mensagem("Ainda não há configurações salvas. Preencha uma nova configuração para começar.");
  }
}

function renderizarPrevisoesRegistradas(detalhes) {
  previsoesRegistradasAtuais = [...detalhes];
  e.corpo_previsoes.replaceChildren();
  const itemConfiguracao = configuracoes.find(
    (item) => String(item.id_configuracao_selecao) === e.configuracao_gravada_selecao.value,
  );
  const parametros = itemConfiguracao
    ? descricaoParametros(itemConfiguracao.configuracao) : "—";
  const itens = estudoAtual ? [estudoAtual] : detalhes;
  for (const item of itens) {
    const linha = document.createElement("tr");
    linha.append(td(item.numero_concurso_alvo), td(item.numero_concurso_corte),
      td(item.tipo_origem === "ESTUDO"
        ? "Estudo não registrado"
        : item.encerrado
          ? "Registro encerrado"
          : `Registro ativo — ${rotuloSituacao(item.situacao).toLowerCase()}`),
      td(formatarDezenas(item.dezenas_retornadas)),
      td(item.quantidade_retornada), td(parametros));
    linha.className = item.tipo_origem === "ESTUDO"
      ? "selecao-tabela__estudo" : "selecao-tabela__ativa";
    const acao = td("");
    acao.replaceChildren(criarBotaoAlvo({
      ...item,
      configuracao: itemConfiguracao?.configuracao || null,
    }));
    linha.append(acao);
    e.corpo_previsoes.append(linha);
  }
  e.resumo_previsao.textContent = estudoAtual
    ? "Estudo atual exibido sem registro. Use Formar jogos para avaliar suas combinações."
    : (detalhes.length ? "" : "Esta configuração não corresponde à seleção ativa do concurso.");
}

async function consultarRegistroAtivoAtual() {
  return respostaJson(await fetch("/api/selecao-dezenas/registro-ativo-atual"));
}

function filtrarRegistroConcursoAtual(detalhes, concursoAtual) {
  return (detalhes || []).filter(
    (registro) => Number(registro.numero_concurso_alvo) === concursoAtual,
  );
}

function limparFluxoPosterior() {
  alvoJogos = null;
  previaJogos = null;
  detalhamentoScreener = [];
  combinacoesAprovadasScreener = [];
  e.painel_jogos.hidden = true;
  e.resultado_screener_jogos.hidden = true;
  e.screener_corpo_aprovadas.replaceChildren();
  e.botao_registrar_selecao.disabled = true;
  e.botao_exportar_selecao.disabled = true;
}

function descartarEstudoAtual() {
  estudoAtual = null;
  limparFluxoPosterior();
}

function atualizarConcursoAlvoRegistro(numeroConcursoAlvo) {
  e.botao_atualizar_previsao.textContent = `Registrar dezenas para o concurso ${numeroConcursoAlvo}`;
}

async function carregarPrevisoesRegistradas() {
  const dados = await consultarRegistroAtivoAtual();
  atualizarConcursoAlvoRegistro(dados.numero_concurso_alvo);
  if (!dados.registro_ativo) {
    renderizarPrevisoesRegistradas([]);
    e.resumo_previsao.textContent = `Ainda não há registro ativo para o concurso-alvo ${dados.numero_concurso_alvo}.`;
    return;
  }
  const itemConfiguracao = configuracoes.find(
    (item) => item.id_configuracao_selecao === Number(dados.id_configuracao_selecao),
  );
  if (itemConfiguracao) {
    e.configuracao_gravada_selecao.value = String(itemConfiguracao.id_configuracao_selecao);
    preencherConfiguracao(itemConfiguracao.configuracao);
  }
  renderizarPrevisoesRegistradas([dados.registro_ativo]);
}

async function recarregarRegistroAtivo() {
  e.botao_recarregar_previsoes.disabled = true;
  e.dialogo_progresso_registro_ativo.showModal();
  let dados;
  try {
    dados = await consultarRegistroAtivoAtual();
  } finally {
    if (e.dialogo_progresso_registro_ativo.open) {
      e.dialogo_progresso_registro_ativo.close();
    }
    e.botao_recarregar_previsoes.disabled = false;
  }
  const concursoAtual = Number(dados.numero_concurso_alvo);
  atualizarConcursoAlvoRegistro(concursoAtual);
  if (!dados.registro_ativo) {
    e.titulo_aviso_registro.textContent = "Registro ativo não encontrado";
    e.mensagem_aviso_registro.textContent = `Ainda não há um registro ativo para o concurso-alvo ${concursoAtual}.`;
    e.dialogo_aviso_registro.showModal();
    return;
  }
  const itemConfiguracao = configuracoes.find(
    (item) => item.id_configuracao_selecao === Number(dados.id_configuracao_selecao),
  );
  if (!itemConfiguracao) throw new Error("A configuração do registro ativo não está disponível.");
  estudoAtual = null;
  limparFluxoPosterior();
  e.configuracao_gravada_selecao.value = String(itemConfiguracao.id_configuracao_selecao);
  preencherConfiguracao(itemConfiguracao.configuracao);
  renderizarPrevisoesRegistradas([dados.registro_ativo]);
  mensagem(`Registro ativo do concurso ${concursoAtual} recarregado.`, "sucesso");
}

function alternarTabelaPrevisoes() {
  const expandida = !e.tabela_previsoes.hidden;
  e.tabela_previsoes.hidden = expandida;
  e.botao_expandir_previsoes.setAttribute("aria-expanded", String(!expandida));
  e.botao_expandir_previsoes.textContent = expandida
    ? "Expandir tabela" : "Contrair tabela";
  e.botao_expandir_previsoes.title = expandida
    ? "Expandir a tabela de registros" : "Contrair a tabela de registros";
}

async function calcularPrevia() {
  const configuracaoUsada = configuracaoFormulario();
  const idConfiguracaoUsada = Number(e.configuracao_gravada_selecao.value);
  const corpo = { configuracao: configuracaoUsada };
  limparFluxoPosterior();
  const inicio = Number(e.backtest_inicial.value);
  if (Number.isInteger(inicio)) corpo.concurso_inicial = inicio;
  const dados = await respostaJson(await fetch("/api/selecao-dezenas/previa", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo),
  }));
  const analise = dados.analise_configuracao;
  descartarEstudoAtual();
  let registroAtivo = null;
  if (Number.isInteger(idConfiguracaoUsada) && idConfiguracaoUsada > 0 && analise) {
    const registrados = await respostaJson(await fetch(
      `/api/selecao-dezenas/configuracoes/${idConfiguracaoUsada}/previsoes`,
    ));
    registroAtivo = (registrados.detalhes || []).find(
      (item) => item.numero_concurso_alvo === analise.concurso_alvo,
    ) || null;
    previsoesRegistradasAtuais = filtrarRegistroConcursoAtual(
      registrados.detalhes, Number(analise.concurso_alvo),
    );
  }
  if (analise) {
    estudoAtual = registroAtivo ? null : {
      tipo_origem: "ESTUDO",
      id_alvo_selecao: null,
      numero_concurso_alvo: analise.concurso_alvo,
      numero_concurso_corte: analise.concurso_corte,
      situacao: "ESTUDO",
      dezenas_retornadas: [...analise.dezenas_retornadas],
      quantidade_retornada: analise.quantidade_retornada,
      quantidade_combinacoes_brutas: analise.quantidade_combinacoes,
      id_configuracao_selecao: Number.isInteger(idConfiguracaoUsada) && idConfiguracaoUsada > 0
        ? idConfiguracaoUsada : null,
      configuracao: configuracaoUsada,
      configuracao_nome: configuracaoUsada.nome,
    };
    if (estudoAtual?.id_configuracao_selecao) {
      const estudoRegistrado = await respostaJson(await fetch(
        "/api/selecao-dezenas/estudos", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            id_configuracao_selecao: estudoAtual.id_configuracao_selecao,
            numero_concurso_alvo: estudoAtual.numero_concurso_alvo,
            numero_concurso_corte: estudoAtual.numero_concurso_corte,
            dezenas: estudoAtual.dezenas_retornadas,
          }),
        },
      ));
      estudoAtual.id_estudo_configuracao = estudoRegistrado.id_estudo_configuracao;
    }
  }
  renderizarPrevisoesRegistradas(previsoesRegistradasAtuais);
  e.resultado_previa_selecao.hidden = false;
  e.resultado_previa_selecao.textContent = analise
    ? `Dados analíticos da configuração: último concurso cadastrado ${analise.concurso_corte}; concurso-alvo ${analise.concurso_alvo}; ${analise.quantidade_aprovada.toLocaleString("pt-BR")} dezenas aprovadas; ${analise.quantidade_retornada.toLocaleString("pt-BR")} dezenas retornadas (${formatarDezenas(analise.dezenas_retornadas)}); ${Number(analise.quantidade_combinacoes).toLocaleString("pt-BR")} combinações de seis. Esta análise é momentânea e não foi armazenada.`
    : "Dados analíticos da configuração indisponíveis: não existem resultados cadastrados.";
  if (analise) e.botao_atualizar_previsao.textContent = `Registrar dezenas para o concurso ${analise.concurso_alvo}`;
  mensagem(registroAtivo
    ? `A configuração corresponde ao registro ativo do concurso ${registroAtivo.numero_concurso_alvo}.`
    : "Estudo da configuração registrado para comparação. Nenhuma seleção foi tornada ativa.", "sucesso");
}

function abrirConfirmacaoConfiguracao() {
  const configuracao = configuracaoFormulario();
  fluxoConfiguracao.preparar(configuracao);
  e.titulo_confirmar_configuracao.textContent = idConfiguracaoEmEdicao
    ? "Alterar configuração" : "Salvar nova configuração";
  e.configuracao_confirmar_nome.textContent = configuracao.nome;
  e.configuracao_confirmar_k.textContent = configuracao.fator_k;
  e.configuracao_confirmar_j.textContent = configuracao.fator_j;
  e.configuracao_confirmar_observacao.textContent = configuracao.observacao || "—";
  e.dialogo_confirmar_configuracao.showModal();
  mensagem("Confira os parâmetros. Nenhuma configuração foi criada.");
}

async function confirmarSalvarConfiguracao() {
  e.dialogo_confirmar_configuracao.close("confirmado");
  const eraEdicao = Boolean(idConfiguracaoEmEdicao);
  const dados = await fluxoConfiguracao.confirmar();
  if (!dados) return;
  configuracaoPendente = false;
  await carregarConfiguracoes(dados.id_configuracao_selecao);
  mensagem(eraEdicao
    ? "Configuração alterada com sucesso."
    : "Configuração salva com sucesso e disponível para novos estudos.", "sucesso");
  mensagemConfiguracao(eraEdicao
    ? "Configuração alterada com sucesso."
    : "Configuração salva com sucesso e disponível para novos estudos.");
}

const fluxoConfiguracao = criarFluxoCadastroConfirmado({
  validar: (configuracao) => montarConfiguracao(configuracao),
  gravar: async (configuracao) => respostaJson(await fetch(
    idConfiguracaoEmEdicao
      ? `/api/selecao-dezenas/configuracoes/${idConfiguracaoEmEdicao}`
      : "/api/selecao-dezenas/configuracoes", {
    method: idConfiguracaoEmEdicao ? "PUT" : "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ configuracao }),
  })),
});

function novaConfiguracao() {
  if (!confirmarDescarteConfiguracao()) return;
  iniciarNovaConfiguracao();
  mensagem("Nova configuração iniciada. Nenhum dado foi gravado.");
  mensagemConfiguracao("Nova configuração em elaboração. Nenhum dado foi gravado.");
}

function editarConfiguracao() {
  const identificador = Number(e.configuracao_gravada_selecao.value);
  const item = configuracoes.find((config) => config.id_configuracao_selecao === identificador);
  if (!item) throw new Error("Selecione uma configuração salva para editar.");
  idConfiguracaoEmEdicao = identificador;
  definirEdicaoConfiguracao(true);
  fixarEstadoConfiguracao();
  mensagem("Alteração iniciada. A configuração somente será modificada depois da confirmação.");
  mensagemConfiguracao("Alteração em andamento. Use Salvar configuração para confirmar.");
}

async function excluirConfiguracao() {
  const identificador = Number(e.configuracao_gravada_selecao.value);
  const item = configuracoes.find((config) => config.id_configuracao_selecao === identificador);
  if (!item) throw new Error("Selecione uma configuração salva para excluir.");
  if (!window.confirm(`Excluir a configuração "${item.configuracao.nome}"?`)) return;
  await respostaJson(await fetch(`/api/selecao-dezenas/configuracoes/${identificador}`, {
    method: "DELETE",
  }));
  configuracaoPendente = false;
  await carregarConfiguracoes();
  mensagem("Configuração excluída com sucesso.", "sucesso");
  mensagemConfiguracao("Configuração excluída com sucesso.");
}

function td(texto) { const celula = document.createElement("td"); celula.textContent = texto ?? "—"; return celula; }

function rotuloSituacao(situacao) {
  return ({
    PENDENTE: "Aguardando resultado",
    AVALIADO: "Avaliado",
    NAO_AVALIAVEL: "Não avaliável",
  })[situacao] || situacao;
}

function descricaoParametros(configuracao) {
  return `k ${configuracao.fator_k}; j ${configuracao.fator_j}`;
}

function descricaoParametrosConfirmacao(configuracao) {
  const formatar = (valor) => Number(valor).toLocaleString("pt-BR", {
    minimumFractionDigits: 2, maximumFractionDigits: 2,
  });
  return `k=${formatar(configuracao.fator_k)}; j=${formatar(configuracao.fator_j)}`;
}

function criarBotaoAlvo(item) {
  const botao = document.createElement("button"); botao.type = "button"; botao.textContent = "Formar jogos";
  botao.disabled = item.quantidade_retornada < 6;
  botao.addEventListener("click", () => selecionarAlvoJogos(item));
  return botao;
}

async function buscarSelecaoAtivaDoConcurso(numeroConcurso) {
  const consultas = await Promise.all(configuracoes.map(async (item) => {
    const dados = await respostaJson(await fetch(
      `/api/selecao-dezenas/configuracoes/${item.id_configuracao_selecao}/previsoes`,
    ));
    const selecao = (dados.detalhes || []).find(
      (detalhe) => detalhe.numero_concurso_alvo === numeroConcurso,
    );
    return selecao ? { item, selecao } : null;
  }));
  return consultas.find(Boolean) || null;
}

async function abrirConfirmacaoRegistro() {
  if (!estudoAtual) {
    e.titulo_aviso_registro.textContent = "Não foi possível registrar";
    e.mensagem_aviso_registro.textContent = "Gere primeiro uma seleção de dezenas para salvar.";
    e.dialogo_aviso_registro.showModal();
    return;
  }
  const idConfiguracao = Number(estudoAtual.id_configuracao_selecao);
  if (!Number.isInteger(idConfiguracao) || idConfiguracao <= 0) {
    e.titulo_aviso_registro.textContent = "Não foi possível registrar";
    e.mensagem_aviso_registro.textContent = "Salve a configuração usada no estudo e selecione as dezenas novamente antes de registrar.";
    e.dialogo_aviso_registro.showModal();
    return;
  }
  const configuracao = estudoAtual.configuracao;
  const ativa = await buscarSelecaoAtivaDoConcurso(estudoAtual.numero_concurso_alvo);
  solicitacaoRegistro = { idConfiguracao, configuracao };
  const parametrosNovos = descricaoParametrosConfirmacao(configuracao);
  e.registro_confirmacao.textContent = ativa
    ? `Deseja substituir a seleção de dezenas relativa à configuração ${descricaoParametrosConfirmacao(ativa.item.configuracao)} pela seleção de dezenas relativa à configuração ${parametrosNovos}?`
    : `Deseja salvar a seleção de dezenas relativa à configuração ${parametrosNovos}?`;
  e.registro_configuracao.textContent = configuracao.nome;
  e.registro_concurso.textContent = estudoAtual.numero_concurso_alvo;
  e.registro_corte.textContent = estudoAtual.numero_concurso_corte;
  e.registro_quantidade.textContent = estudoAtual.quantidade_retornada.toLocaleString("pt-BR");
  e.registro_dezenas.textContent = formatarDezenas(estudoAtual.dezenas_retornadas) || "Nenhuma dezena";
  e.registro_combinacoes.textContent = Number(estudoAtual.quantidade_combinacoes_brutas).toLocaleString("pt-BR");
  e.dialogo_confirmar_registro.showModal();
  mensagem("Confira a seleção. Nenhum dado foi gravado.");
}

function numeroEstudo(valor) {
  return Number(valor).toLocaleString("pt-BR");
}

function celulaEstudo(texto) {
  const celula = document.createElement("td");
  celula.textContent = texto;
  return celula;
}

async function abrirComparacaoEstudos() {
  const dadosAtivo = await consultarRegistroAtivoAtual();
  const concurso = Number(dadosAtivo.numero_concurso_alvo);
  const dados = await respostaJson(await fetch(
    `/api/selecao-dezenas/estudos/concurso/${concurso}`,
  ));
  const estudosPersistidos = dados.estudos || [];
  const idsConfiguracoesEstudadas = new Set(
    estudosPersistidos.map((estudo) => Number(estudo.id_configuracao_selecao)),
  );
  pendenciasCalculoConfiguracoes = {
    semEstudo: configuracoes.filter(
      (item) => !idsConfiguracoesEstudadas.has(Number(item.id_configuracao_selecao)),
    ),
    semScreener: estudosPersistidos.filter(
      (estudo) => estudo.quantidade_combinacoes_aprovadas == null,
    ),
  };
  const totalPendencias = pendenciasCalculoConfiguracoes.semEstudo.length
    + pendenciasCalculoConfiguracoes.semScreener.length;
  e.botao_calcular_configuracoes_faltantes.disabled = totalPendencias === 0;
  const estudos = estudosPersistidos.map((estudo) => ({
    ...estudo, chave_escolha: String(estudo.id_estudo_configuracao),
  }));
  if (dadosAtivo.registro_ativo && !estudos.some((item) => item.registro_ativo)) {
    const configuracaoAtiva = configuracoes.find(
      (item) => item.id_configuracao_selecao === Number(dadosAtivo.id_configuracao_selecao),
    );
    if (configuracaoAtiva) {
      estudos.push({
        chave_escolha: "registro-ativo-atual",
        id_estudo_configuracao: null,
        id_configuracao_selecao: configuracaoAtiva.id_configuracao_selecao,
        nome_configuracao: configuracaoAtiva.configuracao.nome,
        fator_k: configuracaoAtiva.configuracao.fator_k,
        fator_j: configuracaoAtiva.configuracao.fator_j,
        numero_concurso_alvo: dadosAtivo.registro_ativo.numero_concurso_alvo,
        numero_concurso_corte: dadosAtivo.registro_ativo.numero_concurso_corte,
        dezenas_selecionadas: dadosAtivo.registro_ativo.dezenas_retornadas,
        quantidade_dezenas: dadosAtivo.registro_ativo.quantidade_retornada,
        quantidade_combinacoes_brutas: dadosAtivo.registro_ativo.quantidade_combinacoes_brutas,
        quantidade_maxima_jogos: null,
        quantidade_combinacoes_aprovadas: null,
        quantidade_combinacoes_examinadas: null,
        quantidade_combinacoes_excluidas: null,
        screener_interrompido_limite: null,
        registro_ativo: true,
      });
    }
  }
  estudos.sort((a, b) => {
    const porDezenas = Number(b.quantidade_dezenas) - Number(a.quantidade_dezenas);
    if (porDezenas) return porDezenas;
    const retido = (item) => Number(item.quantidade_combinacoes_examinadas) > 0
      ? Number(item.quantidade_combinacoes_excluidas) / Number(item.quantidade_combinacoes_examinadas)
      : -1;
    return retido(b) - retido(a);
  });
  estudosComparados = estudos;
  e.corpo_comparar_estudos.replaceChildren();
  e.botao_escolher_estudo_ativo.disabled = !estudos.some((item) => item.registro_ativo);
  estudos.forEach((estudo) => {
    const linha = document.createElement("tr");
    const aprovada = estudo.quantidade_combinacoes_aprovadas;
    const examinadas = Number(estudo.quantidade_combinacoes_examinadas);
    const retido = examinadas > 0
      ? `${(Number(estudo.quantidade_combinacoes_excluidas) * 100 / examinadas).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`
      : "—";
    if (aprovada >= 80 && aprovada <= 120) linha.classList.add("estudo-recomendado");
    if (estudo.registro_ativo) linha.classList.add("estudo-ativo");
    const escolha = document.createElement("input");
    escolha.type = "radio";
    escolha.name = "estudo-registro-ativo";
    escolha.value = estudo.chave_escolha;
    escolha.checked = Boolean(estudo.registro_ativo);
    escolha.setAttribute("aria-label", `Escolher ${estudo.nome_configuracao}`);
    escolha.addEventListener("change", () => { e.botao_escolher_estudo_ativo.disabled = false; });
    const celulaEscolha = document.createElement("td");
    celulaEscolha.append(escolha);
    linha.append(
      celulaEscolha,
      celulaEstudo(estudo.registro_ativo ? "Registro ativo" : "Estudo"),
      celulaEstudo(`k=${Number(estudo.fator_k).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}; j=${Number(estudo.fator_j).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`),
      celulaEstudo(numeroEstudo(estudo.quantidade_dezenas)),
      celulaEstudo(numeroEstudo(estudo.quantidade_combinacoes_brutas)),
      celulaEstudo(estudo.quantidade_maxima_jogos == null ? "—" : numeroEstudo(estudo.quantidade_maxima_jogos)),
      celulaEstudo(aprovada == null ? "Screener não executado" : numeroEstudo(aprovada)),
      celulaEstudo(retido),
    );
    e.corpo_comparar_estudos.append(linha);
  });
  e.titulo_comparar_estudos.textContent = `Comparar configurações do concurso ${concurso}`;
  e.resumo_comparar_estudos.textContent = estudos.length
    ? `${estudos.length} configuração(ões) testada(s), ordenada(s) pela quantidade de dezenas.`
    : "Nenhuma configuração foi testada para este concurso.";
  e.dialogo_comparar_estudos.showModal();
}

function abrirConfirmacaoCalculoConfiguracoes() {
  const novos = pendenciasCalculoConfiguracoes.semEstudo.length;
  const screeners = pendenciasCalculoConfiguracoes.semScreener.length;
  const total = novos + screeners;
  e.resumo_calculo_configuracoes.textContent = `Serão processadas ${total} configuração(ões): ${novos} sem estudo e ${screeners} sem resultado do Screener.`;
  e.dialogo_confirmar_calculo_configuracoes.showModal();
}

async function calcularEstudosFaltantes() {
  const pendentes = [...pendenciasCalculoConfiguracoes.semEstudo];
  const estudosParaScreener = [...pendenciasCalculoConfiguracoes.semScreener];
  const totalOperacoes = (pendentes.length * 2) + estudosParaScreener.length;
  const falhas = [];
  let operacaoAtual = 0;
  let concluidas = 0;
  e.dialogo_confirmar_calculo_configuracoes.close("confirmado");
  e.dialogo_comparar_estudos.close("calculo-em-lote");
  e.botao_confirmar_calculo_configuracoes.disabled = true;
  interromperCalculoConfiguracoes = false;
  e.botao_interromper_calculo_configuracoes.disabled = false;
  e.botao_interromper_calculo_configuracoes.textContent = "Encerrar processamento";
  const inicioCalculo = performance.now();
  e.duracao_progresso_calculo_configuracoes.textContent = "0,0 s";
  relogioCalculoConfiguracoes = window.setInterval(() => {
    const segundos = (performance.now() - inicioCalculo) / 1000;
    e.duracao_progresso_calculo_configuracoes.textContent = `${segundos.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} s`;
  }, 200);
  e.dialogo_progresso_calculo_configuracoes.showModal();
  try {
    for (const item of pendentes) {
      if (interromperCalculoConfiguracoes) break;
      operacaoAtual += 1;
      e.etapa_progresso_calculo_configuracoes.textContent = `Operação ${operacaoAtual} de ${totalOperacoes} — calculando estudo: ${item.configuracao.nome}.`;
      try {
        const configuracaoCalculo = {
          nome: item.configuracao.nome,
          fator_k: item.configuracao.fator_k,
          fator_j: item.configuracao.fator_j,
          observacao: item.configuracao.observacao || "",
        };
        const dados = await respostaJson(await fetch("/api/selecao-dezenas/previa", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ configuracao: configuracaoCalculo }),
      }));
      const analise = dados.analise_configuracao;
      if (!analise) throw new Error(`Não foi possível calcular o estudo ${item.configuracao.nome}.`);
      const estudoRegistrado = await respostaJson(await fetch("/api/selecao-dezenas/estudos", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id_configuracao_selecao: item.id_configuracao_selecao,
          numero_concurso_alvo: analise.concurso_alvo,
          numero_concurso_corte: analise.concurso_corte,
          dezenas: analise.dezenas_retornadas,
        }),
      }));
        estudosParaScreener.push({
          ...estudoRegistrado, nome_configuracao: item.configuracao.nome,
        });
        concluidas += 1;
      } catch (erro) {
        falhas.push(`${item.configuracao.nome}: ${erro.message}`);
      }
    }
    for (const estudo of estudosParaScreener) {
      if (interromperCalculoConfiguracoes) break;
      operacaoAtual += 1;
      const nome = estudo.nome_configuracao || "configuração calculada";
      e.etapa_progresso_calculo_configuracoes.textContent = `Operação ${operacaoAtual} de ${totalOperacoes} — aplicando Screener: ${nome}.`;
      try {
      const resultado = await respostaJson(await fetch("/api/selecao-dezenas/estudos/screener", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          dezenas: estudo.dezenas_selecionadas,
          quantidade_maxima_jogos: 120,
          valor_unitario_centavos: 1,
        }),
      }));
      await respostaJson(await fetch(
        `/api/selecao-dezenas/estudos/${estudo.id_estudo_configuracao}/screener`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            quantidade_maxima_jogos: 120,
            quantidade_combinacoes_aprovadas: Number(resultado.total_aprovado),
              quantidade_combinacoes_examinadas: Number(resultado.total_recebido),
              quantidade_combinacoes_excluidas: Number(resultado.total_excluido),
              screener_interrompido_limite: Boolean(resultado.interrompido_por_limite),
          }),
        },
      ));
        concluidas += 1;
      } catch (erro) {
        falhas.push(`${nome}: ${erro.message}`);
      }
    }
    if (interromperCalculoConfiguracoes) {
      mensagem(`Processamento encerrado com ${concluidas} operação(ões) concluída(s). Os resultados foram preservados.`, "sucesso");
    } else if (falhas.length) {
      mensagem(`Processamento concluído com ${falhas.length} falha(s). As pendências podem ser retomadas: ${falhas.join(" | ")}`, "erro");
    } else {
      mensagem("Configurações faltantes e Screeners pendentes calculados.", "sucesso");
    }
  } finally {
    if (relogioCalculoConfiguracoes !== null) window.clearInterval(relogioCalculoConfiguracoes);
    relogioCalculoConfiguracoes = null;
    e.botao_confirmar_calculo_configuracoes.disabled = false;
    if (e.dialogo_progresso_calculo_configuracoes.open) {
      e.dialogo_progresso_calculo_configuracoes.close();
    }
  }
  await abrirComparacaoEstudos();
}

function solicitarInterrupcaoCalculoConfiguracoes() {
  interromperCalculoConfiguracoes = true;
  e.botao_interromper_calculo_configuracoes.disabled = true;
  e.botao_interromper_calculo_configuracoes.textContent = "Encerramento solicitado";
}

function continuarEscolhaEstudoAtivo() {
  const selecionado = e.corpo_comparar_estudos.querySelector(
    'input[name="estudo-registro-ativo"]:checked',
  );
  const estudo = estudosComparados.find(
    (item) => item.chave_escolha === selecionado?.value,
  );
  if (!estudo) return;
  const configuracao = {
    nome: estudo.nome_configuracao,
    fator_k: estudo.fator_k,
    fator_j: estudo.fator_j,
  };
  solicitacaoRegistro = {
    idConfiguracao: estudo.id_configuracao_selecao,
    configuracao,
    idEstudo: estudo.id_estudo_configuracao,
    manterAtivo: Boolean(estudo.registro_ativo),
  };
  const ativa = estudosComparados.find((item) => item.registro_ativo);
  const parametrosNovos = descricaoParametrosConfirmacao(configuracao);
  e.registro_confirmacao.textContent = ativa && ativa.id_estudo_configuracao !== estudo.id_estudo_configuracao
    ? `Deseja substituir a seleção de dezenas relativa à configuração ${descricaoParametrosConfirmacao(ativa)} pela seleção de dezenas relativa à configuração ${parametrosNovos}?`
    : (ativa
      ? `Confirma manter a configuração ${parametrosNovos} como registro ativo?`
      : `Confirma tornar a configuração ${parametrosNovos} o registro ativo?`);
  e.registro_configuracao.textContent = estudo.nome_configuracao;
  e.registro_concurso.textContent = estudo.numero_concurso_alvo;
  e.registro_corte.textContent = estudo.numero_concurso_corte;
  e.registro_quantidade.textContent = numeroEstudo(estudo.quantidade_dezenas);
  e.registro_dezenas.textContent = formatarDezenas(estudo.dezenas_selecionadas) || "Nenhuma dezena";
  e.registro_combinacoes.textContent = numeroEstudo(estudo.quantidade_combinacoes_brutas);
  e.dialogo_comparar_estudos.close("continuar");
  e.dialogo_confirmar_registro.showModal();
}

async function confirmarRegistro() {
  if (!solicitacaoRegistro) return;
  const { idConfiguracao, configuracao, idEstudo, manterAtivo } = solicitacaoRegistro;
  solicitacaoRegistro = null;
  e.dialogo_confirmar_registro.close("confirmado");
  if (manterAtivo) {
    mensagem("O registro ativo foi mantido. Nenhum dado foi alterado.", "sucesso");
    return;
  }
  const dados = idEstudo
    ? await respostaJson(await fetch(
      `/api/selecao-dezenas/estudos/${idEstudo}/ativacao`, { method: "POST" },
    ))
    : await respostaJson(await fetch("/api/selecao-dezenas/previsoes", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id_configuracao_selecao: idConfiguracao }),
    }));
  const nova = dados.nova_previsao;
  const detalhes = await respostaJson(await fetch(`/api/selecao-dezenas/previsoes/${nova.id_execucao_selecao}/detalhes`));
  const substituiu = Number(dados.id_alvo_substituido) > 0;
  const registro = substituiu
    ? `A seleção ativa do concurso ${nova.concurso_alvo_inicial} foi substituída por este estudo.`
    : `Seleção registrada como ativa para o concurso ${nova.concurso_alvo_inicial}, usando somente resultados até o concurso ${nova.concurso_corte}.`;
  const conferencia = dados.conferencia.previsoes_conferidas > 0
    ? ` ${dados.conferencia.previsoes_conferidas} seleção(ões) anterior(es) também foi(foram) conferida(s).`
    : "";
  estudoAtual = null;
  limparFluxoPosterior();
  const itemConfiguracao = configuracoes.find(
    (item) => item.id_configuracao_selecao === Number(idConfiguracao),
  );
  if (itemConfiguracao) {
    e.configuracao_gravada_selecao.value = String(itemConfiguracao.id_configuracao_selecao);
    preencherConfiguracao(itemConfiguracao.configuracao);
  }
  atualizarConcursoAlvoRegistro(nova.concurso_alvo_inicial);
  renderizarPrevisoesRegistradas(detalhes.detalhes);
  e.resumo_previsao.textContent = `${registro}${conferencia}`;
  mensagem(`Seleção ativa do concurso ${nova.concurso_alvo_inicial} registrada com ${detalhes.detalhes[0]?.quantidade_retornada ?? 0} dezenas. Nenhuma combinação foi gravada.`, "sucesso");
}

function configuracaoEstudoSelecionada() {
  const identificador = Number(e.backtest_configuracao.value);
  const item = configuracoes.find(
    (configuracao) => configuracao.id_configuracao_selecao === identificador,
  );
  if (!item) throw new Error("Selecione uma configuração salva no bloco Backtest.");
  return item;
}

function descricaoConfiguracaoEstudo(item) {
  const config = item.configuracao;
  return `${config.nome}; k=${config.fator_k}; j=${config.fator_j}`;
}

function corpoBacktest() {
  const item = configuracaoEstudoSelecionada();
  const inicio = Number(e.backtest_inicial.value);
  if (!Number.isInteger(inicio) || inicio < 500) {
    throw new Error("Informe um concurso inicial igual ou superior a 500.");
  }
  return {
    id_configuracao_selecao: item.id_configuracao_selecao,
    concurso_inicial: inicio,
    itemConfiguracao: item,
  };
}

async function abrirPreviaBacktest() {
  if (modalBacktest.estaExecutando()) {
    throw new Error("Já existe um relatório gráfico em andamento.");
  }
  e.estado_backtest.textContent = "Consultando o período disponível…";
  const estudo = corpoBacktest();
  solicitacaoBacktest = {
    id_configuracao_selecao: estudo.id_configuracao_selecao,
    concurso_inicial: estudo.concurso_inicial,
  };
  const previa = await respostaJson(await fetch(
    "/api/selecao-dezenas/backtests/previa",
    {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(solicitacaoBacktest),
    },
  ));
  contextoBacktest = {
    item: estudo.itemConfiguracao,
    periodo: previa.periodo,
  };
  e.previa_backtest_configuracao.textContent = previa.configuracao.nome;
  e.previa_backtest_resultados.textContent = `${previa.resultados.quantidade.toLocaleString("pt-BR")} concursos — ${previa.resultados.primeiro} a ${previa.resultados.ultimo}`;
  e.previa_backtest_periodo.textContent = `${previa.periodo.concurso_inicial} a ${previa.periodo.concurso_final}`;
  e.previa_backtest_quantidade.textContent = previa.periodo.quantidade_concursos.toLocaleString("pt-BR");
  e.dialogo_previa_backtest.showModal();
  e.estado_backtest.textContent = `Conferência pronta: concursos ${previa.periodo.concurso_inicial} a ${previa.periodo.concurso_final}. Confirme para calcular.`;
  mensagem("Dados do Backtest prontos para conferência.");
}

function metricaResumo(rotulo, valor) {
  const item = document.createElement("div");
  item.className = "backtest-relatorio__metrica";
  const titulo = document.createElement("span"); titulo.textContent = rotulo;
  const numeroMetrica = document.createElement("strong"); numeroMetrica.textContent = valor;
  item.append(titulo, numeroMetrica);
  return item;
}

function renderizarRelatorioBacktest(relatorio) {
  const resumo = relatorio.resumo;
  const identificacao = descricaoConfiguracaoEstudo(contextoBacktest.item);
  e.relatorio_backtest.hidden = false;
  e.periodo_backtest.textContent = `${identificacao}; concursos ${relatorio.concurso_inicial} a ${relatorio.concurso_final}; cálculo concluído em ${Number(relatorio.duracao_segundos).toLocaleString("pt-BR", { maximumFractionDigits: 2 })} s.`;
  e.resumo_backtest.replaceChildren(
    metricaResumo("Testes efetuados", resumo.testes_efetuados.toLocaleString("pt-BR")),
    metricaResumo("Mínimo de dezenas", resumo.minimo_dezenas.toLocaleString("pt-BR")),
    metricaResumo("Máximo de dezenas", resumo.maximo_dezenas.toLocaleString("pt-BR")),
    metricaResumo("Média de dezenas", Number(resumo.media_dezenas).toLocaleString("pt-BR", { maximumFractionDigits: 2 })),
    metricaResumo("Média de acertos", Number(resumo.media_acertos).toLocaleString("pt-BR", { maximumFractionDigits: 2 })),
    metricaResumo("Concursos com 4 a 6", `${resumo.concursos_premiados.toLocaleString("pt-BR")} (${Number(resumo.percentual_premiados).toLocaleString("pt-BR", { maximumFractionDigits: 2 })}%)`),
  );
  e.classes_backtest.replaceChildren();
  for (const item of resumo.classes) {
    const quadro = document.createElement("div");
    quadro.className = `selecao-classe ${item.classe >= 4 ? "selecao-classe--premiada" : "selecao-classe--sem-premio"}`;
    const rotulo = document.createElement("span"); rotulo.textContent = `${item.classe} acerto(s)`;
    const quantidade = document.createElement("strong"); quantidade.textContent = item.quantidade.toLocaleString("pt-BR");
    const percentual = document.createElement("span"); percentual.textContent = `${Number(item.percentual).toLocaleString("pt-BR", { maximumFractionDigits: 2 })}%`;
    quadro.append(rotulo, quantidade, percentual);
    e.classes_backtest.append(quadro);
  }
  renderizarGraficosBacktest(
    e.grafico_backtest_quantidade, e.grafico_backtest_acertos, relatorio.pontos,
  );
  e.relatorio_backtest.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function confirmarBacktest() {
  if (!solicitacaoBacktest || modalBacktest.estaExecutando()) return;
  e.dialogo_previa_backtest.close("confirmado");
  e.estado_backtest.textContent = "Calculando o Backtest…";
  const final = await modalBacktest.abrir();
  if (!final || typeof final !== "object") return;
  if (final.estado === "CONCLUIDA" && final.resultado) {
    idBacktest = final.id;
    renderizarRelatorioBacktest(final.resultado);
    e.estado_backtest.textContent = "Relatório concluído e exibido abaixo.";
    mensagem("Relatório gráfico concluído.", "sucesso");
  } else if (final.estado === "CANCELADA") {
    e.estado_backtest.textContent = "Cálculo cancelado.";
    mensagem("Cálculo do Backtest cancelado.", "erro");
  }
}

async function descartarBacktest() {
  if (idBacktest) {
    await respostaJson(await fetch(
      `/api/selecao-dezenas/backtests/${idBacktest}`,
      { method: "DELETE" },
    ));
  }
  idBacktest = null;
  contextoBacktest = null;
  e.relatorio_backtest.hidden = true;
  e.resumo_backtest.replaceChildren();
  e.classes_backtest.replaceChildren();
  e.grafico_backtest_quantidade.replaceChildren();
  e.grafico_backtest_acertos.replaceChildren();
  e.estado_backtest.textContent = "Escolha uma configuração salva e o concurso inicial. O estudo seguirá automaticamente até o último concurso cadastrado.";
  mensagem("Relatório fechado. Nenhum dado foi apagado do banco.");
}

async function selecionarAlvoJogos(item) {
  const estudo = item.tipo_origem === "ESTUDO";
  alvoJogos = estudo ? null : item.id_alvo_selecao;
  previaJogos = estudo
    ? {
      dezenas: [...item.dezenas_retornadas],
      quantidade_dezenas: item.quantidade_retornada,
      quantidade_combinacoes: item.quantidade_combinacoes_brutas,
      tipo_origem: "ESTUDO",
      id_estudo_configuracao: item.id_estudo_configuracao,
    }
    : await respostaJson(await fetch(`/api/selecao-dezenas/alvos/${alvoJogos}/jogos/previa`));
  previaJogos.dezenas = [...previaJogos.dezenas].sort((a, b) => Number(a) - Number(b));
  e.painel_jogos.hidden = false;
  previaJogos.tipo_origem = estudo ? "ESTUDO" : "REGISTRO";
  previaJogos.id_configuracao_selecao = item.id_configuracao_selecao
    || Number(e.configuracao_gravada_selecao.value);
  previaJogos.encerrado = Boolean(item.encerrado);
  previaJogos.configuracao = item.configuracao || configuracaoFormulario();
  previaJogos.configuracao_nome = item.configuracao_nome || configuracaoFormulario().nome;
  previaJogos.concurso = item.numero_concurso_alvo;
  previaJogos.numero_concurso_corte = item.numero_concurso_corte;
  e.jogos_origem_concurso.textContent = item.numero_concurso_alvo;
  e.jogos_origem_configuracao.textContent = `${previaJogos.configuracao_nome} — ${
    estudo ? "estudo não registrado" : "seleção ativa"
  }`;
  e.jogos_origem_dezenas.textContent = formatarDezenas(previaJogos.dezenas);
  e.jogos_origem_combinacoes.textContent = Number(previaJogos.quantidade_combinacoes).toLocaleString("pt-BR");
  e.jogos_quantidade_solicitada.value = "";
  e.jogos_valor_unitario.value = "";
  e.jogos_valor_previsto.textContent = "—";
  e.estado_configuracao_jogos.textContent = "Informe a quantidade máxima e o valor unitário. Nenhuma combinação será processada ou gravada.";
  e.botao_iniciar_screener_jogos.disabled = true;
  e.resultado_screener_jogos.hidden = true;
  e.screener_corpo_aprovadas.replaceChildren();
  combinacoesAprovadasScreener = [];
  e.botao_registrar_selecao.disabled = true;
  e.botao_registrar_selecao.textContent = "Registrar combinações CEF";
  e.botao_exportar_selecao.disabled = true;
  e.painel_jogos.scrollIntoView({ behavior: "smooth", block: "center" });
}

function centavosValorJogo(texto) {
  const normalizado = texto.trim();
  if (!/^\d+(?:[.,]\d{1,2})?$/.test(normalizado)) {
    throw new Error("Informe o valor de um jogo com até duas casas decimais, por exemplo 5,00.");
  }
  const [inteiros, decimais = ""] = normalizado.replace(",", ".").split(".");
  const centavos = BigInt(inteiros) * 100n + BigInt(decimais.padEnd(2, "0"));
  if (centavos <= 0n) throw new Error("O valor de um jogo deve ser maior que zero.");
  return centavos;
}

function formatarMoeda(centavos) {
  const reais = centavos / 100n;
  const fracao = String(centavos % 100n).padStart(2, "0");
  return `R$ ${reais.toLocaleString("pt-BR")},${fracao}`;
}

function configuracaoFormacaoJogos() {
  if (!previaJogos) throw new Error("Escolha primeiro uma seleção de dezenas em Formar jogos.");
  const quantidade = Number(e.jogos_quantidade_solicitada.value);
  if (!Number.isSafeInteger(quantidade) || quantidade < 1 || quantidade > 50_063_860) {
    throw new Error("Informe um número máximo de jogos entre 1 e 50.063.860.");
  }
  const valorUnitarioCentavos = centavosValorJogo(e.jogos_valor_unitario.value);
  return {
    quantidade,
    valorUnitarioCentavos,
    valorPrevistoCentavos: BigInt(quantidade) * valorUnitarioCentavos,
  };
}

function atualizarValorPrevisto() {
  try {
    const configuracao = configuracaoFormacaoJogos();
    e.jogos_valor_previsto.textContent = formatarMoeda(configuracao.valorPrevistoCentavos);
    e.estado_configuracao_jogos.textContent = "Valores preenchidos. Use Combinações aprovadas para conferir os dados e prosseguir para o Screener; nenhum processamento será iniciado antes da confirmação.";
  } catch (_erro) {
    e.jogos_valor_previsto.textContent = "—";
  }
}

function pendenciasFormacaoJogos() {
  const pendencias = [];
  if (!previaJogos) {
    pendencias.push("Escolha uma seleção na tabela e clique em Formar jogos para enviar as dezenas a este bloco.");
  }
  const quantidade = Number(e.jogos_quantidade_solicitada.value);
  if (!e.jogos_quantidade_solicitada.value.trim()) {
    pendencias.push("Informe o número máximo de jogos.");
  } else if (!Number.isSafeInteger(quantidade) || quantidade < 1 || quantidade > 50_063_860) {
    pendencias.push("O número máximo de jogos deve ser um inteiro entre 1 e 50.063.860.");
  }
  if (!e.jogos_valor_unitario.value.trim()) {
    pendencias.push("Informe o valor de um jogo.");
  } else {
    try {
      centavosValorJogo(e.jogos_valor_unitario.value);
    } catch (erro) {
      pendencias.push(erro.message);
    }
  }
  return pendencias;
}

function abrirPendenciasFormacaoJogos(pendencias) {
  e.pendencias_jogos_lista.replaceChildren(...pendencias.map((texto) => {
    const item = document.createElement("li");
    item.textContent = texto;
    return item;
  }));
  e.dialogo_pendencias_jogos.showModal();
  mensagem("Existem dados pendentes para solicitar as combinações aprovadas.", "erro");
}

function conferirFormacaoJogos() {
  const pendencias = pendenciasFormacaoJogos();
  if (pendencias.length) {
    abrirPendenciasFormacaoJogos(pendencias);
    return;
  }
  const configuracao = configuracaoFormacaoJogos();
  e.jogos_valor_previsto.textContent = formatarMoeda(configuracao.valorPrevistoCentavos);
  e.previa_jogos_concurso.textContent = previaJogos.concurso;
  e.previa_jogos_configuracao.textContent = `${previaJogos.configuracao_nome} — ${
    previaJogos.tipo_origem === "ESTUDO" ? "estudo não registrado" : "seleção ativa"
  }`;
  e.previa_jogos_dezenas.textContent = formatarDezenas(previaJogos.dezenas);
  e.previa_jogos_combinacoes.textContent = Number(previaJogos.quantidade_combinacoes).toLocaleString("pt-BR");
  e.previa_jogos_quantidade.textContent = configuracao.quantidade.toLocaleString("pt-BR");
  e.previa_jogos_valor_unitario.textContent = formatarMoeda(configuracao.valorUnitarioCentavos);
  e.previa_jogos_valor_previsto.textContent = formatarMoeda(configuracao.valorPrevistoCentavos);
  e.dialogo_previa_jogos.showModal();
  e.botao_iniciar_screener_jogos.disabled = false;
  e.estado_configuracao_jogos.textContent = "Configuração conferida. Confirme para iniciar o Screener.";
  mensagem("Configuração dos jogos conferida sem processar combinações nem gravar dados.", "sucesso");
}

function renderizarResultadoScreener(resultado) {
  const aprovadas = Array.isArray(resultado.combinacoes_aprovadas)
    ? resultado.combinacoes_aprovadas : [];
  detalhamentoScreener = Array.isArray(resultado.detalhamento) ? resultado.detalhamento : [];
  combinacoesAprovadasScreener = aprovadas.map((jogo) => [...jogo]);
  e.resultado_screener_jogos.hidden = false;
  e.screener_total_universo.textContent = Number(resultado.total_universo ?? resultado.total_recebido).toLocaleString("pt-BR");
  e.screener_total_examinado.textContent = Number(resultado.total_recebido).toLocaleString("pt-BR");
  e.screener_excluidos_estatisticos.textContent = Number(resultado.excluidos_estatisticos ?? 0).toLocaleString("pt-BR");
  e.screener_excluidos_geometricos.textContent = Number(resultado.excluidos_geometricos ?? 0).toLocaleString("pt-BR");
  e.screener_excluidos_padroes.textContent = Number(resultado.excluidos_padroes ?? 0).toLocaleString("pt-BR");
  e.screener_total_excluido.textContent = Number(resultado.total_excluido).toLocaleString("pt-BR");
  const totalRecebido = Number(resultado.total_recebido);
  const totalAprovado = Number(resultado.total_aprovado);
  const percentualAprovado = totalRecebido > 0 ? totalAprovado * 100 / totalRecebido : 0;
  e.screener_total_aprovado.textContent = `(${percentualAprovado.toLocaleString("pt-BR", {
    minimumFractionDigits: 2, maximumFractionDigits: 2,
  })}%) ${totalAprovado.toLocaleString("pt-BR")}`;
  e.screener_corpo_aprovadas.replaceChildren();
  aprovadas.forEach((combinacao, indice) => {
    const item = document.createElement("div");
    item.className = "selecao-aprovadas-grade__item";
    item.textContent = `${indice + 1}- ${formatarDezenas(combinacao)}`;
    e.screener_corpo_aprovadas.append(item);
  });
  e.botao_registrar_selecao.disabled = aprovadas.length === 0 || Boolean(previaJogos?.encerrado);
  e.botao_exportar_selecao.disabled = true;
  if (previaJogos?.tipo_origem === "ESTUDO") {
    e.botao_registrar_selecao.disabled = true;
    e.botao_exportar_selecao.disabled = true;
  }
  e.screener_tabela_aprovadas.hidden = aprovadas.length === 0;
  if (aprovadas.length === 0) {
    e.screener_estado_lista.textContent = "Nenhuma combinação foi aprovada pelo Screener.";
  } else if (resultado.interrompido_por_limite) {
    e.screener_estado_lista.textContent = "A quantidade máxima solicitada foi atingida; a lista apresenta todas as aprovadas desta execução.";
  } else {
    e.screener_estado_lista.textContent = "Todas as combinações aprovadas estão relacionadas abaixo.";
  }
  if (previaJogos?.tipo_origem === "ESTUDO" && aprovadas.length > 0) {
    e.screener_estado_lista.textContent = "Resultado de estudo. Para salvar ou exportar estas combinações, registre primeiro as dezenas como seleção ativa e execute novamente o Screener.";
  } else if (previaJogos?.encerrado && aprovadas.length > 0) {
    e.screener_estado_lista.textContent = "Esta seleção está encerrada e não permite registrar novas combinações.";
  }
  e.resultado_screener_jogos.scrollIntoView({ behavior: "smooth", block: "center" });
}

async function registrarSelecaoAprovada() {
  if (!combinacoesAprovadasScreener.length) throw new Error("Não existem combinações aprovadas para registrar.");
  e.botao_registrar_selecao.disabled = true;
  const resultado = await respostaJson(await fetch(
    `/api/selecao-dezenas/alvos/${alvoJogos}/selecao-aprovada`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ combinacoes: combinacoesAprovadasScreener }),
    },
  ));
  e.botao_registrar_selecao.textContent = "Combinações registradas";
  e.botao_exportar_selecao.disabled = false;
  if (previaJogos) previaJogos.encerrado = true;
  try {
    await exportarSelecaoAprovada({ automatica: true });
    mensagem(`${Number(resultado.quantidade_combinacoes).toLocaleString("pt-BR")} combinações registradas. A seleção foi encerrada e o arquivo Excel foi gerado.`, "sucesso");
  } catch (erro) {
    mensagem(`${Number(resultado.quantidade_combinacoes).toLocaleString("pt-BR")} combinações registradas e seleção encerrada. O download do Excel falhou: ${erro.message}. Use Gerar arquivo Excel para tentar novamente.`, "erro");
  }
}

async function abrirConfirmacaoCombinacoes() {
  if (!combinacoesAprovadasScreener.length) {
    throw new Error("Não existem combinações aprovadas para registrar.");
  }
  if (previaJogos?.tipo_origem !== "REGISTRO" || !alvoJogos) {
    throw new Error("Somente combinações do registro ativo podem ser registradas.");
  }
  e.botao_registrar_selecao.disabled = true;
  try {
    const resposta = await fetch("/api/resultados/atualizacao");
    const dados = await resposta.json().catch(() => ({}));
    if (!dados.diagnostico) {
      throw new Error(dados.erro?.mensagem || "Não foi possível verificar os resultados oficiais da Caixa.");
    }
    if (dados.diagnostico.estado !== "ATUALIZADO") {
      apresentarDiagnosticoAtualizacao(dados.diagnostico);
      e.dialogo_atualizacao_resultados.showModal();
      return;
    }
  } catch (erro) {
    apresentarDiagnosticoAtualizacao({ estado: "ERRO", mensagem: erro.message });
    e.dialogo_atualizacao_resultados.showModal();
    return;
  } finally {
    e.botao_registrar_selecao.disabled = combinacoesAprovadasScreener.length === 0
      || previaJogos?.tipo_origem !== "REGISTRO" || Boolean(previaJogos?.encerrado);
  }
  e.encerramento_configuracao.textContent = descricaoParametrosConfirmacao(
    previaJogos.configuracao || configuracaoFormulario(),
  );
  e.encerramento_concurso.textContent = previaJogos.concurso;
  e.encerramento_quantidade.textContent = combinacoesAprovadasScreener.length.toLocaleString("pt-BR");
  e.dialogo_confirmar_combinacoes.showModal();
}

async function confirmarCombinacoes() {
  e.dialogo_confirmar_combinacoes.close("confirmado");
  await registrarSelecaoAprovada();
}

async function exportarSelecaoAprovada({ automatica = false } = {}) {
  if (!combinacoesAprovadasScreener.length) throw new Error("Não existem combinações aprovadas para exportar.");
  const resposta = await fetch(
    `/api/selecao-dezenas/alvos/${alvoJogos}/selecao-aprovada/excel`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ combinacoes: combinacoesAprovadasScreener }),
    },
  );
  if (!resposta.ok) await respostaJson(resposta);
  const endereco = URL.createObjectURL(await resposta.blob());
  const link = document.createElement("a");
  link.href = endereco;
  link.download = `selecao_concurso_${previaJogos.concurso}.xlsx`;
  link.click();
  URL.revokeObjectURL(endereco);
  if (!automatica) mensagem("Arquivo Excel gerado e enviado para a pasta de downloads.", "sucesso");
}

function abrirRelatorioDetalhadoScreener() {
  const linhas = [];
  detalhamentoScreener.forEach((grupo) => {
    const linhaGrupo = document.createElement("tr");
    linhaGrupo.className = "selecao-relatorio-detalhado__grupo";
    [grupo.grupo, grupo.entrada, grupo.exclusoes, grupo.saldo].forEach((valor) => {
      const celula = document.createElement("td");
      celula.textContent = typeof valor === "number" ? valor.toLocaleString("pt-BR") : valor;
      linhaGrupo.append(celula);
    });
    linhas.push(linhaGrupo);
    (grupo.filtros ?? []).forEach((filtro) => {
      const linhaFiltro = document.createElement("tr");
      [filtro.filtro, filtro.entrada, filtro.exclusoes, filtro.saldo].forEach((valor, indice) => {
        const celula = document.createElement("td");
        celula.textContent = typeof valor === "number" ? valor.toLocaleString("pt-BR") : valor;
        if (indice === 0) celula.className = "selecao-relatorio-detalhado__filtro";
        linhaFiltro.append(celula);
      });
      linhas.push(linhaFiltro);
    });
  });
  e.corpo_relatorio_detalhado_screener.replaceChildren(...linhas);
  e.dialogo_relatorio_detalhado_screener.showModal();
}

async function iniciarScreenerJogos() {
  const configuracao = configuracaoFormacaoJogos();
  e.botao_iniciar_screener_jogos.disabled = true;
  e.estado_configuracao_jogos.textContent = "Screener em processamento. Aguarde a conclusão.";
  mensagem("Aplicando o Screener às combinações selecionadas.");
  e.dialogo_previa_jogos.close("screener-iniciado");
  const inicio = performance.now();
  e.progresso_screener_jogos_total.textContent = `Analisando até ${Number(previaJogos.quantidade_combinacoes).toLocaleString("pt-BR")} combinações`;
  e.progresso_screener_jogos_duracao.textContent = "0,0 s";
  e.dialogo_progresso_screener_jogos.showModal();
  relogioProgressoScreener = window.setInterval(() => {
    const segundos = (performance.now() - inicio) / 1000;
    e.progresso_screener_jogos_duracao.textContent = `${segundos.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} s`;
  }, 100);
  try {
    const estudo = previaJogos.tipo_origem === "ESTUDO";
    const resultado = await respostaJson(await fetch(
      estudo
        ? "/api/selecao-dezenas/estudos/screener"
        : `/api/selecao-dezenas/alvos/${alvoJogos}/screener`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          quantidade_maxima_jogos: configuracao.quantidade,
          valor_unitario_centavos: Number(configuracao.valorUnitarioCentavos),
          ...(estudo ? { dezenas: previaJogos.dezenas } : {}),
        }),
      },
    ));
    let idEstudo = previaJogos.id_estudo_configuracao;
    if (!idEstudo) {
      const estudoRegistrado = await respostaJson(await fetch(
        "/api/selecao-dezenas/estudos", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            id_configuracao_selecao: previaJogos.id_configuracao_selecao,
            numero_concurso_alvo: previaJogos.concurso,
            numero_concurso_corte: previaJogos.numero_concurso_corte,
            dezenas: previaJogos.dezenas,
          }),
        },
      ));
      idEstudo = estudoRegistrado.id_estudo_configuracao;
      previaJogos.id_estudo_configuracao = idEstudo;
    }
    if (idEstudo) {
      await respostaJson(await fetch(
        `/api/selecao-dezenas/estudos/${idEstudo}/screener`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            quantidade_maxima_jogos: configuracao.quantidade,
            quantidade_combinacoes_aprovadas: Number(resultado.total_aprovado),
            quantidade_combinacoes_examinadas: Number(resultado.total_recebido),
            quantidade_combinacoes_excluidas: Number(resultado.total_excluido),
            screener_interrompido_limite: Boolean(resultado.interrompido_por_limite),
          }),
        },
      ));
    }
    renderizarResultadoScreener(resultado);
    e.estado_configuracao_jogos.textContent = `Screener concluído: ${Number(resultado.total_aprovado).toLocaleString("pt-BR")} combinações aprovadas.`;
    mensagem("Screener concluído. O detalhamento será apresentado nesta página.", "sucesso");
  } catch (erro) {
    e.estado_configuracao_jogos.textContent = `Screener não iniciado: ${erro.message}`;
    throw erro;
  } finally {
    window.clearInterval(relogioProgressoScreener);
    relogioProgressoScreener = null;
    if (e.dialogo_progresso_screener_jogos.open) e.dialogo_progresso_screener_jogos.close();
    e.botao_iniciar_screener_jogos.disabled = false;
  }
}

async function proteger(acao) { try { await acao(); } catch (erro) { mensagem(erro.message, "erro"); } }

e.botao_relatorio_detalhado_screener.addEventListener("click", abrirRelatorioDetalhadoScreener);
e.botao_registrar_selecao.addEventListener("click", () => proteger(abrirConfirmacaoCombinacoes));
e.botao_confirmar_combinacoes.addEventListener("click", () => proteger(confirmarCombinacoes));
e.botao_exportar_selecao.addEventListener("click", () => proteger(exportarSelecaoAprovada));
e.form_configuracao_selecao.addEventListener("input", (evento) => {
  if ([e.selecao_fator_k, e.selecao_fator_j].includes(evento.target)) {
    atualizarNomeAutomatico();
  }
  registrarAlteracaoConfiguracao();
});
e.form_configuracao_selecao.addEventListener("change", registrarAlteracaoConfiguracao);
e.botao_nova_configuracao.addEventListener("click", novaConfiguracao);
e.botao_editar_configuracao.addEventListener("click", () => proteger(editarConfiguracao));
e.botao_excluir_configuracao.addEventListener("click", () => proteger(excluirConfiguracao));
e.configuracao_gravada_selecao.addEventListener("change", () => proteger(async () => {
  if (!confirmarDescarteConfiguracao()) {
    e.configuracao_gravada_selecao.value = configuracaoSelecionadaAnterior;
    return;
  }
  const item = configuracoes.find((config) => String(config.id_configuracao_selecao) === e.configuracao_gravada_selecao.value);
  if (item) {
    removerOpcaoNovaTemporaria();
    preencherConfiguracao(item.configuracao);
    mensagem("Configuração carregada. Pressione Selecionar dezenas para executar uma nova seleção.");
  } else {
    iniciarNovaConfiguracao();
    mensagem("Nova configuração iniciada. Nenhum dado foi gravado.");
  }
}));

document.querySelectorAll("a[href]").forEach((link) => {
  link.addEventListener("click", (evento) => {
    if (evento.defaultPrevented || confirmarDescarteConfiguracao()) return;
    evento.preventDefault();
  });
});

window.addEventListener("beforeunload", (evento) => {
  if (!configuracaoPendente) return;
  evento.preventDefault();
  evento.returnValue = "";
});
e.botao_previa_selecao.addEventListener("click", () => proteger(calcularPrevia));
e.botao_salvar_configuracao.addEventListener("click", () => proteger(abrirConfirmacaoConfiguracao));
e.botao_confirmar_configuracao.addEventListener("click", () => proteger(confirmarSalvarConfiguracao));
e.dialogo_confirmar_configuracao.addEventListener("close", () => {
  if (e.dialogo_confirmar_configuracao.returnValue === "confirmado") return;
  fluxoConfiguracao.cancelar();
  mensagem("Salvamento cancelado. Nenhuma configuração foi criada.");
});
e.botao_atualizar_previsao.addEventListener("click", () => proteger(abrirComparacaoEstudos));
e.botao_escolher_estudo_ativo.addEventListener("click", () => proteger(continuarEscolhaEstudoAtivo));
e.botao_calcular_configuracoes_faltantes.addEventListener("click", abrirConfirmacaoCalculoConfiguracoes);
e.botao_confirmar_calculo_configuracoes.addEventListener("click", () => proteger(calcularEstudosFaltantes));
e.botao_interromper_calculo_configuracoes.addEventListener("click", solicitarInterrupcaoCalculoConfiguracoes);
e.dialogo_progresso_calculo_configuracoes.addEventListener("cancel", (evento) => {
  evento.preventDefault();
  solicitarInterrupcaoCalculoConfiguracoes();
});
e.botao_recarregar_previsoes.addEventListener("click", () => proteger(recarregarRegistroAtivo));
e.botao_expandir_previsoes.addEventListener("click", alternarTabelaPrevisoes);
e.cabecalho_registros_screener.addEventListener("dblclick", (evento) => {
  if (evento.target.closest("button")) return;
  alternarTabelaPrevisoes();
});
e.botao_confirmar_registro.addEventListener("click", () => proteger(confirmarRegistro));
e.dialogo_confirmar_registro.addEventListener("close", () => {
  if (e.dialogo_confirmar_registro.returnValue === "confirmado") return;
  solicitacaoRegistro = null;
  mensagem("Operação cancelada. Nenhum dado foi gravado.");
});
e.botao_gerar_backtest.addEventListener("click", async () => {
  try {
    await abrirPreviaBacktest();
  } catch (erro) {
    e.estado_backtest.textContent = `Não foi possível preparar o relatório: ${erro.message}`;
    mensagem(erro.message, "erro");
  }
});
e.botao_confirmar_backtest.addEventListener("click", () => proteger(confirmarBacktest));
e.botao_fechar_backtest.addEventListener("click", () => proteger(descartarBacktest));
e.jogos_quantidade_solicitada.addEventListener("input", atualizarValorPrevisto);
e.jogos_valor_unitario.addEventListener("input", atualizarValorPrevisto);
e.botao_conferir_jogos.addEventListener("click", () => proteger(conferirFormacaoJogos));
e.botao_iniciar_screener_jogos.addEventListener("click", () => proteger(iniciarScreenerJogos));
e.dialogo_progresso_screener_jogos.addEventListener("cancel", (evento) => evento.preventDefault());
e.botao_atualizar_resultados.addEventListener("click", consultarDiagnosticoAtualizacao);
e.botao_confirmar_atualizacao_resultados.addEventListener("click", confirmarAtualizacaoResultados);
e.dialogo_progresso_atualizacao_resultados.addEventListener("cancel", (evento) => evento.preventDefault());
e.dialogo_progresso_registro_ativo.addEventListener("cancel", (evento) => evento.preventDefault());

modalBacktest = criarModalAndamento({
  titulo: "Cálculo do Backtest",
  descricao: () => {
    if (!contextoBacktest) return "Preparando o cálculo do Backtest.";
    const periodo = contextoBacktest.periodo;
    return `${descricaoConfiguracaoEstudo(contextoBacktest.item)}; concursos ${periodo.concurso_inicial} a ${periodo.concurso_final}; ${periodo.quantidade_concursos.toLocaleString("pt-BR")} concursos.`;
  },
  iniciar: async () => respostaJson(await fetch(
    "/api/selecao-dezenas/backtests",
    {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(solicitacaoBacktest),
    },
  )),
  consultar: async (id) => respostaJson(await fetch(
    `/api/selecao-dezenas/backtests/${id}`,
  )),
  cancelar: async (id) => respostaJson(await fetch(
    `/api/selecao-dezenas/backtests/${id}/cancelamento`,
    { method: "POST" },
  )),
  apresentarResultado: (resultado) => ({
    aprovado: true,
        mensagem: `${resultado.resumo.testes_efetuados.toLocaleString("pt-BR")} concursos calculados. Relatório pronto.`,
  }),
});

window.addEventListener("pagehide", () => {
  if (!idBacktest) return;
  fetch(`/api/selecao-dezenas/backtests/${idBacktest}`, {
    method: "DELETE", keepalive: true,
  }).catch(() => {});
});

proteger(async () => {
  try {
    await carregarConfiguracoes();
  } finally {
    e.botao_recarregar_previsoes.disabled = false;
    e.botao_recarregar_previsoes.title = "Recarregar o registro ativo do concurso-alvo atual";
  }
});

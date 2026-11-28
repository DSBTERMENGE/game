const ids = [
  "estado-parametros-cef", "form-parametros-cef", "cef-url-portal",
  "cef-valor-minimo", "cef-limite-operacao", "cef-limite-diario",
  "cef-maximo-jogos", "cef-espera", "cef-tentativas", "cef-fonte",
  "cef-conferida-em", "cef-preco-seis",
  "estado-custo-concurso-cef", "resumo-custo-concurso-cef",
  "tabela-custo-concurso-cef", "corpo-custo-concurso-cef",
  "estado-envio-apostas-cef", "cef-lote-jogos", "botao-enviar-apostas-cef",
  "modal-validacao-envio-cef", "titulo-modal-validacao-envio-cef",
  "mensagem-validacao-envio-cef", "itens-validacao-envio-cef",
  "modal-confirmacao-envio-cef", "mensagem-confirmacao-envio-cef",
  "confirmacao-concurso-cef", "confirmacao-grupos-completos-cef",
  "confirmacao-grupo-parcial-cef", "confirmacao-total-apostas-cef",
  "confirmacao-custo-cef", "avisos-confirmacao-envio-cef",
  "confirmar-envio-apostas-cef",
  "modal-progresso-envio-cef", "etapa-progresso-envio-cef",
  "barra-progresso-envio-cef", "numeros-progresso-envio-cef",
  "erro-progresso-envio-cef", "fechar-progresso-envio-cef",
  "confirmacao-comprovante-cef", "arquivo-comprovante-cef",
  "importar-comprovante-cef", "estado-comprovante-cef",
  "estado-conferencia-cef", "botao-conferir-cef", "cef-filtro-relatorio",
  "botao-relatorio-cef", "botao-pdf-cef", "resumo-conferencia-cef",
  "tabela-conferencia-cef", "corpo-conferencia-cef",
];
const e = Object.fromEntries(ids.map((id) => [id, document.getElementById(id)]));

function estado(mensagem, tipo = "") {
  e["estado-parametros-cef"].textContent = mensagem;
  e["estado-parametros-cef"].className = tipo ? `estado-${tipo}` : "";
}

function decimalOuNulo(valor) {
  return valor === "" ? null : valor;
}

const numero = new Intl.NumberFormat("pt-BR");
const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
let validacaoProntaParaEnvio = null;
let execucaoEnvioAtual = null;

function preencherListaValidacao(itens, tipo) {
  for (const item of itens) {
    const linha = document.createElement("li");
    linha.className = `integracao-cef-validacao--${tipo}`;
    linha.textContent = item.mensagem ?? String(item);
    e["itens-validacao-envio-cef"].append(linha);
  }
}

function abrirValidacaoEmAndamento() {
  validacaoProntaParaEnvio = null;
  e["titulo-modal-validacao-envio-cef"].textContent = "Validando envio de apostas";
  e["mensagem-validacao-envio-cef"].textContent =
    "Aguarde enquanto os dados e a conexão com o portal oficial são verificados.";
  e["itens-validacao-envio-cef"].replaceChildren();
  e["itens-validacao-envio-cef"].hidden = true;
  if (!e["modal-validacao-envio-cef"].open) {
    e["modal-validacao-envio-cef"].showModal();
  }
}

function abrirResultadoValidacao(validacao) {
  const erros = validacao.erros ?? [];
  const avisos = validacao.avisos ?? [];
  e["itens-validacao-envio-cef"].replaceChildren();
  preencherListaValidacao(erros, "erro");
  preencherListaValidacao(avisos, "aviso");
  e["itens-validacao-envio-cef"].hidden = erros.length + avisos.length === 0;
  e["titulo-modal-validacao-envio-cef"].textContent = validacao.pronto
    ? "Verificação concluída"
    : "Não foi possível iniciar o envio";
  e["mensagem-validacao-envio-cef"].textContent = validacao.pronto
    ? "Os dados estão prontos. A confirmação e o envio serão habilitados na próxima etapa."
    : "Corrija os itens informados antes de tentar novamente.";
  e["estado-envio-apostas-cef"].textContent = validacao.pronto
    ? "Verificação concluída sem impedimentos."
    : "O envio não foi iniciado porque existem pendências.";
  e["estado-envio-apostas-cef"].className = validacao.pronto
    ? "estado-sucesso"
    : "estado-erro";
  if (validacao.pronto) {
    validacaoProntaParaEnvio = validacao;
    e["modal-validacao-envio-cef"].close();
    abrirConfirmacaoEnvio(validacao);
    return;
  }
  if (!e["modal-validacao-envio-cef"].open) {
    e["modal-validacao-envio-cef"].showModal();
  }
}

function abrirConfirmacaoEnvio(validacao) {
  const resumo = validacao.resumo;
  const completos = Number(resumo.quantidade_envios_completos);
  const maximo = Number(resumo.maximo_jogos_remessa);
  const avulsas = Number(resumo.combinacoes_avulsas);
  e["confirmacao-concurso-cef"].textContent = numero.format(validacao.concurso_alvo);
  e["confirmacao-grupos-completos-cef"].textContent = completos
    ? `${numero.format(completos)} grupo(s) de ${numero.format(maximo)} apostas`
    : "Nenhum";
  e["confirmacao-grupo-parcial-cef"].textContent = avulsas
    ? `1 grupo de ${numero.format(avulsas)} apostas`
    : "Nenhum";
  e["confirmacao-total-apostas-cef"].textContent = numero.format(
    resumo.quantidade_combinacoes
  );
  e["confirmacao-custo-cef"].textContent = moeda.format(
    Number(resumo.custo_total_concurso)
  );
  e["mensagem-confirmacao-envio-cef"].textContent = avulsas
    ? `Serão enviados ${numero.format(completos)} grupo(s) completo(s) e 1 grupo parcial.`
    : `Serão enviados ${numero.format(completos)} grupo(s) completo(s).`;
  e["avisos-confirmacao-envio-cef"].replaceChildren();
  preencherListaConfirmacao(validacao.avisos ?? []);
  e["avisos-confirmacao-envio-cef"].hidden = !(validacao.avisos ?? []).length;
  e["modal-confirmacao-envio-cef"].showModal();
}

function preencherListaConfirmacao(avisos) {
  for (const aviso of avisos) {
    const linha = document.createElement("li");
    linha.className = "integracao-cef-validacao--aviso";
    linha.textContent = aviso.mensagem ?? String(aviso);
    e["avisos-confirmacao-envio-cef"].append(linha);
  }
}

function renderizarProgressoEnvio(execucao) {
  const concluidos = Number(execucao.grupos_concluidos ?? 0);
  const total = Number(execucao.total_grupos ?? 0);
  e["etapa-progresso-envio-cef"].textContent = execucao.etapa;
  e["barra-progresso-envio-cef"].max = Math.max(total, 1);
  e["barra-progresso-envio-cef"].value = concluidos;
  e["numeros-progresso-envio-cef"].textContent =
    `${numero.format(concluidos)} de ${numero.format(total)} grupos confirmados`;
  const terminou = ["CONCLUIDA", "FALHOU", "AGUARDANDO_CONFIRMACAO_CEF"].includes(
    execucao.estado
  );
  e["erro-progresso-envio-cef"].hidden = execucao.estado !== "FALHOU";
  e["erro-progresso-envio-cef"].textContent = execucao.erro ?? "";
  e["fechar-progresso-envio-cef"].disabled = !terminou;
  const aguardaComprovante = execucao.estado === "AGUARDANDO_CONFIRMACAO_CEF";
  e["confirmacao-comprovante-cef"].hidden = !aguardaComprovante;
  if (aguardaComprovante) execucaoEnvioAtual = execucao.id_execucao;
  return terminou;
}

async function importarComprovanteCef() {
  const arquivo = e["arquivo-comprovante-cef"].files[0];
  if (!arquivo || !execucaoEnvioAtual) {
    e["estado-comprovante-cef"].textContent = "Selecione o comprovante PDF da CEF.";
    return;
  }
  const formulario = new FormData();
  formulario.append("comprovante", arquivo);
  e["importar-comprovante-cef"].disabled = true;
  e["estado-comprovante-cef"].textContent = "Validando o comprovante…";
  try {
    const dados = await respostaJson(await fetch(
      `/api/integracao-cef/envio/execucoes/${execucaoEnvioAtual}/comprovante`,
      { method: "POST", body: formulario }
    ));
    e["estado-comprovante-cef"].textContent =
      `Operação ${dados.comprovante.codigo_operacao} confirmada.`;
    e["arquivo-comprovante-cef"].value = "";
    renderizarProgressoEnvio(dados.execucao);
    await acompanharEnvioApostas(execucaoEnvioAtual);
  } catch (erro) {
    e["estado-comprovante-cef"].textContent = erro.message;
  } finally {
    e["importar-comprovante-cef"].disabled = false;
  }
}

async function acompanharEnvioApostas(identificador) {
  while (true) {
    const dados = await respostaJson(await fetch(
      `/api/integracao-cef/envio/execucoes/${identificador}`
    ));
    if (renderizarProgressoEnvio(dados.execucao)) {
      e["estado-envio-apostas-cef"].textContent = dados.execucao.etapa;
      e["estado-envio-apostas-cef"].className =
        dados.execucao.estado === "FALHOU" ? "estado-erro" : "estado-sucesso";
      return;
    }
    await new Promise((resolver) => setTimeout(resolver, 1000));
  }
}

async function iniciarProcessamentoEnvio() {
  const lote = e["cef-lote-jogos"].value;
  e["modal-confirmacao-envio-cef"].close();
  e["etapa-progresso-envio-cef"].textContent = "Preparando o primeiro grupo…";
  e["barra-progresso-envio-cef"].max = 1;
  e["barra-progresso-envio-cef"].value = 0;
  e["numeros-progresso-envio-cef"].textContent = "0 de 0 grupos confirmados";
  e["erro-progresso-envio-cef"].hidden = true;
  e["confirmacao-comprovante-cef"].hidden = true;
  e["estado-comprovante-cef"].textContent = "";
  e["fechar-progresso-envio-cef"].disabled = true;
  e["modal-progresso-envio-cef"].showModal();
  try {
    const dados = await respostaJson(await fetch(
      `/api/integracao-cef/lotes/${lote}/envio/execucoes`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ confirmacao: "CONFIRMAR_ENVIO_APOSTAS" }),
      }
    ));
    renderizarProgressoEnvio(dados.execucao);
    await acompanharEnvioApostas(dados.execucao.id_execucao);
  } catch (erro) {
    renderizarProgressoEnvio({
      estado: "FALHOU", etapa: "Processamento interrompido com segurança",
      grupos_concluidos: 0, total_grupos: 0, erro: erro.message,
    });
  }
}

function renderizarCustoConcurso(custo) {
  const avisos = [];
  if (!custo.envio_parcial_atinge_valor_minimo) avisos.push("envio parcial abaixo do valor mínimo");
  if (custo.envio_completo_supera_limite_operacao) avisos.push("envio completo supera o limite por operação");
  if (custo.envio_parcial_supera_limite_operacao) avisos.push("envio parcial supera o limite por operação");
  if (custo.supera_limite_diario) avisos.push("custo total supera o limite diário");
  e["resumo-custo-concurso-cef"].innerHTML = `
    <div>Concurso-alvo<strong>${numero.format(custo.numero_concurso_alvo)}</strong></div>
    <div>Preço por jogo<strong>${moeda.format(Number(custo.preco_jogo_seis_dezenas))}</strong></div>
    <div>Máximo por envio<strong>${numero.format(custo.maximo_jogos_remessa)}</strong></div>
    <div>Verificação dos limites<strong>${avisos.length ? avisos.join("; ") : "sem alerta"}</strong></div>`;
  const linhas = [
    ["Envios completos", custo.quantidade_envios_completos, custo.combinacoes_envios_completos, custo.custo_envios_completos],
    ["Combinações avulsas", custo.quantidade_envios_parciais, custo.combinacoes_avulsas, custo.custo_combinacoes_avulsas],
    ["Total do concurso", custo.quantidade_total_envios, custo.quantidade_combinacoes, custo.custo_total_concurso],
  ];
  e["corpo-custo-concurso-cef"].replaceChildren();
  for (const [descricao, envios, combinacoes, valor] of linhas) {
    const linha = document.createElement("tr");
    linha.innerHTML = `<td>${descricao}</td><td>${numero.format(envios)}</td>
      <td>${numero.format(combinacoes)}</td><td>${moeda.format(Number(valor))}</td>`;
    e["corpo-custo-concurso-cef"].append(linha);
  }
  e["resumo-custo-concurso-cef"].hidden = false;
  e["tabela-custo-concurso-cef"].hidden = false;
}

async function carregarCustoConcurso() {
  const lote = e["cef-lote-jogos"].value;
  if (!lote) {
    e["resumo-custo-concurso-cef"].hidden = true;
    e["tabela-custo-concurso-cef"].hidden = true;
    e["estado-custo-concurso-cef"].textContent = "Selecione abaixo as combinações registradas.";
    e["estado-custo-concurso-cef"].className = "";
    return;
  }
  e["estado-custo-concurso-cef"].textContent = "Calculando custo do concurso…";
  try {
    const dados = await respostaJson(await fetch(`/api/integracao-cef/lotes/${lote}/custo`));
    renderizarCustoConcurso(dados.custo);
    e["estado-custo-concurso-cef"].textContent = "Custo calculado com as combinações registradas.";
    e["estado-custo-concurso-cef"].className = "estado-sucesso";
  } catch (erro) {
    e["resumo-custo-concurso-cef"].hidden = true;
    e["tabela-custo-concurso-cef"].hidden = true;
    e["estado-custo-concurso-cef"].textContent = erro.message;
    e["estado-custo-concurso-cef"].className = "estado-erro";
  }
}

function limparRelatorio() {
  e["resumo-conferencia-cef"].hidden = true;
  e["tabela-conferencia-cef"].hidden = true;
  e["corpo-conferencia-cef"].replaceChildren();
}

function renderizarRelatorio(relatorio) {
  e["resumo-conferencia-cef"].innerHTML = Array.from({ length: 7 }, (_, acertos) =>
    `<div>${acertos} acerto${acertos === 1 ? "" : "s"}<strong>${numero.format(relatorio.totais_acertos[String(acertos)] ?? 0)}</strong></div>`
  ).join("");
  e["corpo-conferencia-cef"].replaceChildren();
  for (const item of relatorio.combinacoes) {
    const linha = document.createElement("tr");
    const valores = [
      item.id_remessa,
      item.ordem_remessa,
      item.dezenas.map((dezena) => String(dezena).padStart(2, "0")).join(" · "),
      item.acertos,
      item.identificacao_externa ?? "—",
    ];
    for (const valor of valores) {
      const celula = document.createElement("td");
      celula.textContent = String(valor);
      linha.append(celula);
    }
    e["corpo-conferencia-cef"].append(linha);
  }
  e["resumo-conferencia-cef"].hidden = false;
  e["tabela-conferencia-cef"].hidden = relatorio.combinacoes.length === 0;
}

async function carregarLotes() {
  try {
    const dados = await respostaJson(await fetch("/api/integracao-cef/lotes-elegiveis"));
    for (const lote of dados.lotes) {
      const opcao = document.createElement("option");
      opcao.value = lote.id_lote_jogos;
      opcao.textContent = `Concurso ${lote.numero_concurso_alvo} — ${numero.format(lote.quantidade_combinacoes)} jogos`;
      e["cef-lote-jogos"].append(opcao);
    }
    e["estado-envio-apostas-cef"].textContent = dados.lotes.length
      ? "Selecione as combinações encerradas."
      : "Nenhuma seleção encerrada com combinações registradas foi encontrada.";
  } catch (erro) {
    e["estado-envio-apostas-cef"].textContent = erro.message;
    e["estado-envio-apostas-cef"].className = "estado-erro";
  }
}

function paraDataLocal(valor) {
  if (!valor) return "";
  const data = new Date(valor);
  const deslocamento = data.getTimezoneOffset() * 60000;
  return new Date(data.getTime() - deslocamento).toISOString().slice(0, 16);
}

function preencher(dados) {
  e["cef-url-portal"].value = dados?.url_portal ?? "";
  e["cef-valor-minimo"].value = dados?.valor_minimo_compra ?? "";
  e["cef-limite-operacao"].value = dados?.limite_valor_operacao ?? "";
  e["cef-limite-diario"].value = dados?.limite_valor_diario ?? "";
  e["cef-maximo-jogos"].value = dados?.maximo_jogos_remessa ?? 50;
  e["cef-espera"].value = dados?.tempo_espera_segundos ?? 30;
  e["cef-tentativas"].value = dados?.maximo_tentativas ?? 3;
  e["cef-fonte"].value = dados?.fonte ?? "";
  e["cef-conferida-em"].value = paraDataLocal(dados?.conferida_em);
  const precoSeis = dados?.precos?.find((item) => Number(item.quantidade_dezenas) === 6);
  e["cef-preco-seis"].value = precoSeis?.valor_aposta ?? "";
}

async function respostaJson(resposta) {
  const dados = await resposta.json().catch(() => ({}));
  if (!resposta.ok) throw new Error(dados.erro?.mensagem ?? "Não foi possível concluir a operação.");
  return dados;
}

async function carregar() {
  try {
    const dados = await respostaJson(await fetch("/api/integracao-cef/parametros"));
    preencher(dados.parametros);
    estado(dados.parametros ? "Parâmetros atuais carregados." : "Informe os parâmetros operacionais atuais.");
  } catch (erro) {
    preencher(null);
    estado(erro.message, "erro");
  }
}

function montarPayload() {
  const conferencia = e["cef-conferida-em"].value;
  return {
    url_portal: e["cef-url-portal"].value.trim(),
    valor_minimo_compra: decimalOuNulo(e["cef-valor-minimo"].value),
    limite_valor_operacao: decimalOuNulo(e["cef-limite-operacao"].value),
    limite_valor_diario: decimalOuNulo(e["cef-limite-diario"].value),
    maximo_jogos_remessa: Number(e["cef-maximo-jogos"].value),
    tempo_espera_segundos: Number(e["cef-espera"].value),
    maximo_tentativas: Number(e["cef-tentativas"].value),
    fonte: e["cef-fonte"].value.trim() || null,
    conferida_em: conferencia ? new Date(conferencia).toISOString() : null,
    modo_real_habilitado: false,
    precos: [{ quantidade_dezenas: 6, valor_aposta: e["cef-preco-seis"].value }],
  };
}

e["form-parametros-cef"].addEventListener("submit", async (evento) => {
  evento.preventDefault();
  estado("Salvando parâmetros…");
  try {
    const resposta = await fetch("/api/integracao-cef/parametros", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(montarPayload()),
    });
    const dados = await respostaJson(resposta);
    preencher(dados.parametros);
    estado("Parâmetros atualizados com sucesso.", "sucesso");
  } catch (erro) {
    estado(erro.message, "erro");
  }
});

e["cef-lote-jogos"].addEventListener("change", () => {
  validacaoProntaParaEnvio = null;
  validacaoProntaParaEnvio = null;
  limparRelatorio();
  e["estado-conferencia-cef"].textContent = "Execute ou consulte a conferência deste lote.";
  carregarCustoConcurso();
});

e["botao-conferir-cef"].addEventListener("click", async () => {
  const lote = e["cef-lote-jogos"].value;
  if (!lote) {
    e["estado-conferencia-cef"].textContent = "Selecione primeiro um lote.";
    return;
  }
  if (!window.confirm("Conferir as combinações confirmadas usando o resultado oficial cadastrado?")) return;
  try {
    const dados = await respostaJson(await fetch(`/api/integracao-cef/lotes/${lote}/conferencia`, { method: "POST" }));
    e["estado-conferencia-cef"].textContent = `Concurso ${dados.conferencia.numero_concurso} conferido. A seleção teve ${dados.conferencia.acertos_selecao} acerto(s).`;
    e["estado-conferencia-cef"].className = "estado-sucesso";
  } catch (erro) {
    e["estado-conferencia-cef"].textContent = erro.message;
    e["estado-conferencia-cef"].className = "estado-erro";
  }
});

e["botao-relatorio-cef"].addEventListener("click", async () => {
  const lote = e["cef-lote-jogos"].value;
  if (!lote) {
    e["estado-conferencia-cef"].textContent = "Selecione primeiro um lote.";
    return;
  }
  if (!window.confirm("Gerar o relatório da conferência selecionada?")) return;
  try {
    const filtro = e["cef-filtro-relatorio"].value;
    const dados = await respostaJson(await fetch(`/api/integracao-cef/lotes/${lote}/relatorio?filtro=${filtro}`));
    renderizarRelatorio(dados.relatorio);
    e["estado-conferencia-cef"].textContent = dados.relatorio.combinacoes.length
      ? "Relatório gerado."
      : "Não houve combinações no recorte solicitado.";
  } catch (erro) {
    limparRelatorio();
    e["estado-conferencia-cef"].textContent = erro.message;
    e["estado-conferencia-cef"].className = "estado-erro";
  }
});

e["botao-pdf-cef"].addEventListener("click", async () => {
  const lote = e["cef-lote-jogos"].value;
  if (!lote) {
    e["estado-conferencia-cef"].textContent = "Selecione primeiro um lote.";
    return;
  }
  try {
    const filtro = e["cef-filtro-relatorio"].value;
    const resposta = await fetch(`/api/integracao-cef/lotes/${lote}/relatorio.pdf?filtro=${filtro}`);
    if (!resposta.ok) await respostaJson(resposta);
    const url = URL.createObjectURL(await resposta.blob());
    const link = document.createElement("a");
    link.href = url;
    link.download = `conferencia-${lote}-${filtro}.pdf`;
    link.click();
    URL.revokeObjectURL(url);
    e["estado-conferencia-cef"].textContent = "PDF gerado.";
  } catch (erro) {
    e["estado-conferencia-cef"].textContent = erro.message;
    e["estado-conferencia-cef"].className = "estado-erro";
  }
});

e["botao-enviar-apostas-cef"].addEventListener("click", async () => {
  const lote = e["cef-lote-jogos"].value;
  if (!lote) {
    abrirResultadoValidacao({
      pronto: false,
      erros: [{ mensagem: "Selecione as combinações registradas que deseja enviar." }],
      avisos: [],
    });
    return;
  }
  abrirValidacaoEmAndamento();
  try {
    const dados = await respostaJson(await fetch(
      `/api/integracao-cef/lotes/${lote}/envio/validacao`, { method: "POST" }
    ));
    abrirResultadoValidacao(dados.validacao);
  } catch (erro) {
    abrirResultadoValidacao({
      pronto: false,
      erros: [{ mensagem: erro.message }],
      avisos: [],
    });
  }
});

e["confirmar-envio-apostas-cef"].addEventListener("click", async () => {
  if (!validacaoProntaParaEnvio) return;
  await iniciarProcessamentoEnvio();
});

e["importar-comprovante-cef"].addEventListener("click", importarComprovanteCef);

carregar();
carregarLotes();

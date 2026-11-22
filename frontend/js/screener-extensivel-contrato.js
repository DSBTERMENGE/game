export const CODIGOS_FAMILIAS = Object.freeze(["ESTATISTICA", "GEOMETRIA", "PADROES"]);

export function validarDetalhesPadroes(detalhes, familia) {
  if (!detalhes || !Array.isArray(detalhes.grupos)) return false;
  let saldo = familia.entrada;
  let exclusoes = 0;
  const ids = new Set();
  for (const grupo of detalhes.grupos) {
    if (grupo.entrada !== saldo || grupo.entrada !== grupo.exclusoes + grupo.saldo) return false;
    if (!Array.isArray(grupo.padroes)) return false;
    for (const padrao of grupo.padroes) {
      if (!Number.isInteger(padrao.id_padrao) || ids.has(padrao.id_padrao)) return false;
      ids.add(padrao.id_padrao);
    }
    exclusoes += grupo.exclusoes;
    saldo = grupo.saldo;
  }
  const filtrosDetalhados = new Set();
  for (const filtro of familia.filtros) {
    const correspondencia = /^PADRAO_ID_(\d+)$/.exec(filtro.codigo);
    if (!correspondencia) return false;
    const idPadrao = Number(correspondencia[1]);
    if (!ids.has(idPadrao) || filtrosDetalhados.has(idPadrao)) return false;
    filtrosDetalhados.add(idPadrao);
  }
  if (filtrosDetalhados.size !== ids.size) return false;
  return exclusoes === familia.exclusoes && saldo === familia.saldo;
}

export function validarQuadroExtensivel(dados) {
  if (!dados || !dados.escopo || !dados.resumo || !dados.fechamento) return false;
  if (!Array.isArray(dados.familias) || dados.familias.length !== 3) return false;
  if (dados.familias.some((familia, indice) => familia.codigo !== CODIGOS_FAMILIAS[indice])) return false;
  let saldo = dados.resumo.total_analisado;
  for (const familia of dados.familias) {
    if (familia.entrada !== saldo || familia.entrada - familia.exclusoes !== familia.saldo) return false;
    let saldoFiltro = familia.entrada;
    let somaExclusoes = 0;
    for (const filtro of familia.filtros) {
      if (filtro.entrada !== saldoFiltro || filtro.avaliacoes !== saldoFiltro) return false;
      if (filtro.entrada - filtro.exclusoes !== filtro.saldo) return false;
      somaExclusoes += filtro.exclusoes;
      saldoFiltro = filtro.saldo;
    }
    if (saldoFiltro !== familia.saldo || somaExclusoes !== familia.exclusoes) return false;
    saldo = familia.saldo;
  }
  const familiaPadroes = dados.familias[2];
  return validarDetalhesPadroes(dados.detalhes_padroes, familiaPadroes)
    && dados.fechamento.valido === true
    && dados.fechamento.lado_esquerdo === dados.fechamento.lado_direito
    && saldo === dados.resumo.total_aprovado
    && dados.resumo.total_analisado === dados.resumo.total_excluido + dados.resumo.total_aprovado;
}

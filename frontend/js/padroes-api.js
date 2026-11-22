const API_PADROES = "/api/padroes";
const API_GRUPOS = "/api/grupos-padroes";

async function requisitar(url, opcoes = {}, fetchImpl = fetch) {
  const resposta = await fetchImpl(url, {
    headers: { Accept: "application/json", ...(opcoes.body ? { "Content-Type": "application/json" } : {}), ...(opcoes.headers ?? {}) },
    ...opcoes,
  });
  const corpo = await resposta.json().catch(() => ({}));
  if (!resposta.ok) throw new Error(corpo.erro?.mensagem ?? "Não foi possível concluir a operação com o Padrão.");
  return corpo;
}

function normalizar(padrao) {
  return {
    ...padrao,
    id: padrao.id_padrao,
    titulo: padrao.padrao_nome,
    descricao: padrao.padrao_descr,
    funcaoDetectora: padrao.funcao_detectora ?? "",
  };
}

export async function listarGruposParaFiltro(fetchImpl = fetch) {
  const corpo = await requisitar(API_GRUPOS, {}, fetchImpl);
  return [...(corpo.grupos ?? [])].sort((a, b) => a.grupo_nome.localeCompare(
    b.grupo_nome, "pt-BR", { sensitivity: "base", numeric: true }
  ));
}

export function criarApiPadroes(fetchImpl = fetch) {
  let grupoAtual = null;
  return {
    async listar(consulta) {
      grupoAtual = Number(consulta.id_grupo) || null;
      if (!grupoAtual) return { registros: [], total: 0 };
      const corpo = await requisitar(`${API_PADROES}?id_grupo=${encodeURIComponent(grupoAtual)}`, {}, fetchImpl);
      const trecho = String(consulta.busca ?? "").trim().toLocaleLowerCase("pt-BR");
      const registros = (corpo.padroes ?? []).map(normalizar).filter((padrao) =>
        !trecho || padrao.titulo.toLocaleLowerCase("pt-BR").includes(trecho)
      );
      return { registros, total: registros.length };
    },
    async criar(dados) {
      const corpo = await requisitar(API_PADROES, {
        method: "POST",
        body: JSON.stringify({ id_grupo: grupoAtual, padrao_nome: dados.titulo, padrao_descr: dados.descricao }),
      }, fetchImpl);
      return { registro: normalizar(corpo.padrao) };
    },
    async atualizar(idPadrao, dados) {
      const corpoTexto = await requisitar(`${API_PADROES}/${encodeURIComponent(idPadrao)}`, {
        method: "PUT",
        body: JSON.stringify({ id_grupo: grupoAtual, padrao_nome: dados.titulo, padrao_descr: dados.descricao }),
      }, fetchImpl);
      const idConfirmado = corpoTexto.padrao?.id_padrao;
      if (!Number.isInteger(idConfirmado) || idConfirmado <= 0) {
        throw new Error("A API não devolveu o identificador interno do Padrão.");
      }
      const funcao = String(dados.funcaoDetectora ?? "").trim() || null;
      const corpoFuncao = await requisitar(`${API_PADROES}/id/${idConfirmado}/funcao-detectora`, {
        method: "PUT",
        body: JSON.stringify({ funcao_detectora: funcao }),
      }, fetchImpl);
      return { registro: normalizar(corpoFuncao.padrao) };
    },
    excluir(idPadrao) {
      return requisitar(`${API_PADROES}/${encodeURIComponent(idPadrao)}`, { method: "DELETE" }, fetchImpl);
    },
  };
}

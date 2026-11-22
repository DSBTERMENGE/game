import assert from "node:assert/strict";
import test from "node:test";

import { criarApiPadroes, listarGruposParaFiltro } from "../js/padroes-api.js";

function resposta(corpo, status = 200) {
  return { ok: status < 400, status, async json() { return corpo; } };
}

test("lista Grupos e filtra Padrões pelo relacionamento", async () => {
  const chamadas = [];
  const fetchImpl = async (url) => {
    chamadas.push(url);
    if (url === "/api/grupos-padroes") return resposta({ grupos: [{ id_grupo: 1, grupo_nome: "Sequenciais" }] });
    return resposta({ padroes: [{ id_padrao: 1, padrao_nome: "Duas sequenciais", padrao_descr: "Texto", id_grupo: 1 }] });
  };
  assert.equal((await listarGruposParaFiltro(fetchImpl))[0].id_grupo, 1);
  const resultado = await criarApiPadroes(fetchImpl).listar({ id_grupo: 1, busca: "duas" });
  assert.equal(resultado.registros[0].titulo, "Duas sequenciais");
  assert.ok(chamadas.includes("/api/padroes?id_grupo=1"));
});

test("ordena alfabeticamente os grupos oferecidos em Padrões", async () => {
  const fetchImpl = async () => resposta({ grupos: [
    { id_grupo: 3, grupo_nome: "Linhas" },
    { id_grupo: 1, grupo_nome: "Áreas" },
    { id_grupo: 2, grupo_nome: "Colunas" },
  ] });

  const grupos = await listarGruposParaFiltro(fetchImpl);

  assert.deepEqual(
    grupos.map((grupo) => grupo.grupo_nome),
    ["Áreas", "Colunas", "Linhas"],
  );
});

test("criação e alteração preservam o Grupo escolhido", async () => {
  const chamadas = [];
  const fetchImpl = async (url, opcoes = {}) => {
    chamadas.push([url, opcoes]);
    if (!opcoes.method) return resposta({ padroes: [] });
    return resposta({ padrao: {
      id_padrao: 10, padrao_nome: "Nome",
      padrao_descr: "Descrição", id_grupo: 2,
      funcao_detectora: url.includes("funcao-detectora")
        ? "msen.padroes.sequenciais.detectar_duas_dezenas_sequenciais" : null,
    } });
  };
  const api = criarApiPadroes(fetchImpl);
  await api.listar({ id_grupo: 2, busca: "" });
  await api.criar({ titulo: "Nome", descricao: "Descrição" });
  const atualizado = await api.atualizar(10, {
    titulo: "Nome", descricao: "Descrição",
    funcaoDetectora: "msen.padroes.sequenciais.detectar_duas_dezenas_sequenciais",
  });
  assert.equal(JSON.parse(chamadas[1][1].body).id_grupo, 2);
  assert.equal(chamadas[2][0], "/api/padroes/10");
  assert.equal(chamadas[3][0], "/api/padroes/id/10/funcao-detectora");
  assert.equal(
    JSON.parse(chamadas[3][1].body).funcao_detectora,
    "msen.padroes.sequenciais.detectar_duas_dezenas_sequenciais",
  );
  assert.equal(
    atualizado.registro.funcaoDetectora,
    "msen.padroes.sequenciais.detectar_duas_dezenas_sequenciais",
  );
});

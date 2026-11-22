import assert from "node:assert/strict";
import test from "node:test";

import { criarApiGrupos } from "../js/grupos-padroes-api.js";

function resposta(corpo, status = 200) {
  return { ok: status < 400, status, async json() { return corpo; } };
}

test("adaptador localiza grupos e entrega todas as opções sem alterar a API existente", async () => {
  const fetchImpl = async () => resposta({ grupos: [
    { id_grupo: 1, grupo_nome: "Linhas", grupo_descr: "A" },
    { id_grupo: 2, grupo_nome: "Colunas", grupo_descr: "B" },
  ] });
  const resultado = await criarApiGrupos(fetchImpl).listar({ busca: "una", pagina: 1, por_pagina: 20 });
  assert.equal(resultado.total, 1);
  assert.equal(resultado.registros[0].id, 2);
  assert.equal(resultado.registros[0].titulo, "Colunas");
  assert.equal(resultado.registros[0].descricao, "B");
});

test("lista os grupos em ordem alfabética pelo nome", async () => {
  const fetchImpl = async () => resposta({ grupos: [
    { id_grupo: 3, grupo_nome: "Zigue-zague", grupo_descr: "C" },
    { id_grupo: 1, grupo_nome: "Áreas", grupo_descr: "A" },
    { id_grupo: 2, grupo_nome: "Colunas", grupo_descr: "B" },
  ] });

  const resultado = await criarApiGrupos(fetchImpl).listar({ busca: "" });

  assert.deepEqual(
    resultado.registros.map((grupo) => grupo.titulo),
    ["Áreas", "Colunas", "Zigue-zague"],
  );
});

test("adaptador traduz criação, edição e exclusão para o contrato de Grupo", async () => {
  const chamadas = [];
  const fetchImpl = async (url, opcoes = {}) => {
    chamadas.push([url, opcoes]);
    if (opcoes.method === "POST") return resposta({ grupo: { id_grupo: 3, grupo_nome: "Novo", grupo_descr: "Texto" } }, 201);
    if (opcoes.method === "PUT") return resposta({ grupo: { id_grupo: 3, grupo_nome: "Revisto", grupo_descr: "Outro" } });
    return resposta({ mensagem: "Grupo excluído." });
  };
  const api = criarApiGrupos(fetchImpl);
  await api.criar({ titulo: "Novo", descricao: "Texto" });
  await api.atualizar(3, { titulo: "Revisto", descricao: "Outro" });
  await api.excluir(3);
  assert.deepEqual(chamadas.map(([url, opcoes]) => [url, opcoes.method, opcoes.body]), [
    ["/api/grupos-padroes", "POST", JSON.stringify({ grupo_nome: "Novo", grupo_descr: "Texto" })],
    ["/api/grupos-padroes/3", "PUT", JSON.stringify({ grupo_nome: "Revisto", grupo_descr: "Outro" })],
    ["/api/grupos-padroes/3", "DELETE", undefined],
  ]);
});

test("adaptador preserva a mensagem operacional devolvida pela API", async () => {
  const api = criarApiGrupos(async () => resposta({ erro: { mensagem: "O grupo possui Subgrupos e não pode ser excluído." } }, 409));
  await assert.rejects(() => api.excluir(1), /possui Subgrupos/);
});

import test from "node:test";
import assert from "node:assert/strict";

import { formatarDezenas, montarConfiguracao } from "../js/selecao-dezenas-controles.js";

test("monta configuração somente com os parâmetros atuais", () => {
  const config = montarConfiguracao({
    nome: " Estudo ", fator_k: "1", fator_j: "0", observacao: " Teste ",
  });
  assert.equal(config.nome, "Estudo");
  assert.equal(config.observacao, "Teste");
  assert.equal("modo_quantidade" in config, false);
  assert.equal("quantidade_dezenas" in config, false);
  assert.equal("versao_calculo" in config, false);
  assert.equal("horizonte_concursos" in config, false);
});

test("valida os limites de j", () => {
  assert.equal(montarConfiguracao({
    nome: "Limite", fator_k: ".5", fator_j: "-.5",
  }).fator_j, -0.5);
  assert.throws(() => montarConfiguracao({
    nome: "Inválida", fator_k: ".5", fator_j: ".6",
  }), /entre -k e \+k/);
});

test("formata dezenas", () => {
  assert.equal(formatarDezenas([1, 9, 10]), "01 · 09 · 10");
});

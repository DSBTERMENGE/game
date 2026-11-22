export function montarConfiguracao(valores) {
  const configuracao = {
    nome: String(valores.nome || "").trim(),
    fator_k: Number(valores.fator_k),
    fator_j: Number(valores.fator_j),
    observacao: String(valores.observacao || "").trim(),
  };
  if (!(configuracao.fator_k > 0 && configuracao.fator_k <= 1)) throw new Error("O fator k deve estar entre zero e um.");
  if (configuracao.fator_j < -configuracao.fator_k || configuracao.fator_j > configuracao.fator_k) throw new Error("O fator j deve permanecer entre -k e +k.");
  if (configuracao.observacao.length > 1000) throw new Error("A observação deve possuir no máximo 1.000 caracteres.");
  return configuracao;
}

export function formatarDezenas(dezenas = []) {
  return dezenas.map((dezena) => String(dezena).padStart(2, "0")).join(" · ");
}

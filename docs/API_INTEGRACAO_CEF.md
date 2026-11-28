# API — parâmetros da Integração CEF

Base: `/api/integracao-cef/parametros`.

## Operações

- `GET /api/integracao-cef/parametros`: consulta o registro atual;
- `PUT /api/integracao-cef/parametros`: cria ou substitui o registro atual.
- `GET /api/integracao-cef/lotes/{id}/custo`: calcula o custo e a divisão em
  remessas usando a quantidade real de combinações registradas no lote.
- `GET /api/integracao-cef/lotes-elegiveis`: lista lotes encerrados e ativos;
- `POST /api/integracao-cef/lotes/{id}/remessas/simulacao`: prepara remessas
  idempotentes no simulador;
- `GET /api/integracao-cef/lotes/{id}/remessas`: consulta as remessas do lote;
- `POST /api/integracao-cef/remessas/{id}/simulacao/avanco`: executa uma única
  transição explícita no fluxo simulado.
- `POST /api/integracao-cef/remessas/{id}/simulacao/execucao`: executa o
  preenchimento local e para em `PRONTA_PARA_CONFIRMACAO`;
- `POST /api/integracao-cef/remessas/{id}/simulacao/confirmacao`: registra a
  confirmação simulada em uma operação separada.
- `POST /api/integracao-cef/remessas/{id}/real/fotografia`: cria, de modo
  idempotente, uma fotografia `REAL` e `VALIDADA` de uma simulação confirmada.
  A operação não abre navegador, não preenche o portal e não registra aposta.
- `POST /api/integracao-cef/remessas/{id}/real/execucao`: inicia o preenchimento
  assistido de uma fotografia real validada. Exige no JSON a confirmação exata
  `PREENCHER_ATE_ANTES_DE_SALVAR_CARRINHO` e responde com o identificador da execução.
- `GET /api/integracao-cef/execucoes-reais/{id}`: consulta o andamento da execução
  assistida. O estado seguro final é `PRONTA_PARA_SALVAR_CARRINHO`; a confirmação
  do portal permanece exclusivamente humana.
- `POST /api/integracao-cef/lotes/{id}/conferencia`: confere as combinações
  confirmadas quando o resultado oficial do concurso-alvo estiver cadastrado;
- `GET /api/integracao-cef/lotes/{id}/conferencia`: consulta a fotografia e os
  totais de zero a seis acertos da conferência já realizada.
- `GET /api/integracao-cef/lotes/{id}/relatorio?filtro=todos|maior_3`: apresenta
  o resumo e as combinações do recorte solicitado;
- `GET /api/integracao-cef/lotes/{id}/relatorio.pdf?filtro=todos|maior_3`:
  baixa o mesmo relatório em PDF sob comando do usuário.
- `GET /api/integracao-cef/modo-real/prontidao`: informa as travas do futuro
  adaptador do portal oficial, sem iniciar navegador ou autenticação.

O cadastro recebe URL HTTPS, limites financeiros, tamanho da remessa, tempos,
fonte, data de conferência, habilitação do modo real e o preço atual do jogo
de seis dezenas. A API preserva o formato interno `precos` por compatibilidade.

`modo_real_habilitado=true` exige `conferida_em` com fuso horário. Não há
histórico nem CRUD de versões dos parâmetros operacionais.

O custo do concurso é calculado exclusivamente sobre as combinações de seis
dezenas registradas. O resultado informa remessas completas, combinações da
remessa parcial, quantidade total de envios e os respectivos custos.

O simulador nunca acessa o portal da CAIXA. Cada remessa preserva a fotografia
dos parâmetros usados, referencia diretamente os jogos registrados e mantém
eventos de auditoria. Repetir a preparação do mesmo lote retorna as remessas já
existentes, sem duplicá-las.

O executor local nunca confirma automaticamente, não abre o portal da CEF e
não realiza apostas ou pagamentos.

A conferência é idempotente e preserva o resultado oficial e as dezenas
selecionadas utilizados. Cada combinação confirmada recebe um valor inteiro
de zero a seis acertos. Relatórios e PDF são responsabilidades da etapa seguinte.

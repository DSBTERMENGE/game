# Contrato funcional — Integração CEF

Este documento define o comportamento funcional da futura página
**Integração CEF**. Nesta etapa não são criadas tabelas, API, página nem
automação de navegador.

## 1. Finalidade

A página deverá acompanhar as combinações encerradas na Seleção de dezenas,
estimar seus custos, preparar o envio assistido ao portal oficial das Loterias
CAIXA e, depois do concurso, conferir os acertos.

O sistema não promete prêmio, não modifica combinações já encerradas e não
substitui a confirmação do usuário no ambiente oficial da CAIXA.

## 2. Origem obrigatória

Uma integração somente poderá nascer de uma seleção que reúna simultaneamente:

- concurso-alvo definido;
- seleção de dezenas marcada como registro ativo;
- seleção encerrada;
- combinações registradas para essa mesma seleção;
- configuração, dezenas e fotografia do Screener preservadas.

Estudos temporários e combinações apenas exibidas na tela não podem ser
enviados. A Integração CEF será consumidora desses dados e não poderá editar,
substituir ou reabrir a seleção encerrada.

Cada remessa deverá manter vínculo por identificadores internos, nunca apenas
por nome de configuração ou texto apresentado ao usuário.

## 3. Blocos funcionais da página

### 3.1. Concurso e seleção encerrada

Exibirá concurso-alvo, configuração, dezenas selecionadas, quantidade de
combinações registradas e situação do encerramento. A página deverá impedir a
continuidade quando a origem estiver incompleta ou inconsistente.

### 3.2. Parâmetros operacionais

Regra vigente: haverá um único registro com os valores operacionais atuais.
Sua atualização substituirá os valores anteriores; não existirá CRUD nem
histórico de versões desses parâmetros. A fonte e a data da última conferência
serão mantidas. A fotografia dos valores só será preservada nas remessas que
efetivamente os utilizarem.

Os valores atuais incluirão:

- preço atual do jogo de seis dezenas;
- valor mínimo de compra, quando aplicável;
- limite financeiro por operação e por dia;
- quantidade máxima de jogos por remessa;
- endereço oficial do portal;
- tempos de espera e tentativas da automação;
- chave para ativar o modo real.

Valores monetários não serão fixados diretamente no código.

### 3.3. Custo do concurso

Para um lote registrado e encerrado serão informados:

- quantidade real de combinações de seis dezenas;
- preço unitário vigente;
- custo total;
- quantidade de remessas completas;
- combinações restantes na remessa parcial;
- custo das remessas completas e da parcela restante.

O cálculo é informativo e não cria, altera nem envia combinações.

### 3.4. Remessas

Uma remessa será um lote imutável de combinações, com estados auditáveis:

```text
RASCUNHO -> VALIDADA -> EM_PREENCHIMENTO -> PRONTA_PARA_CONFIRMACAO
          -> CONFIRMADA ou FALHOU ou CANCELADA
```

Repetir uma operação não poderá duplicar silenciosamente apostas. Cada
tentativa registrará data, estado, mensagem e combinações alcançadas.

### 3.5. Automação assistida

A implementação deverá começar por um simulador local. A integração com o
portal real somente será habilitada depois de testes específicos e confirmação
do usuário.

No modo real, Playwright poderá abrir o portal oficial, autenticar com
participação do usuário, preencher os jogos e preparar o carrinho. O sistema
deverá parar antes da confirmação final da compra ou do pagamento.

São responsabilidades exclusivas do usuário:

- conferir o domínio oficial e a sessão autenticada;
- revisar jogos, quantidades e valor final no portal;
- aceitar termos;
- confirmar compra e pagamento;
- resolver CAPTCHA, autenticação adicional ou bloqueio do portal.

Senhas, códigos de autenticação e dados completos de cartão não serão
armazenados pelo sistema. Não será adotada automação destinada a contornar
CAPTCHA, limites, controles de acesso ou regras do portal.

Se a CAIXA mudar a página ou impedir a automação, a remessa deverá falhar de
forma segura, preservando o relatório e permitindo exportação para conferência
manual.

### 3.6. Identificação externa

A captura automática será a primeira opção. Um cadastro manual somente será
considerado como contingência se o estudo do portal demonstrar que a captura
por programa não é possível.

Quando o portal fornecer protocolo, recibo ou outra identificação, ela será
associada à remessa e, quando tecnicamente disponível, às combinações. A
contingência manual terá trilha de auditoria e não alterará a combinação
original.

## 4. Conferência após o resultado

A conferência somente ocorrerá quando o resultado oficial do concurso-alvo
estiver cadastrado.

Primeiro será calculada a interseção entre o resultado e as dezenas da seleção.
Depois, para cada combinação enviada ou confirmada:

```text
acertos = quantidade(resultado ∩ combinação)
```

O valor será inteiro entre zero e seis. A conferência deverá preservar o
resultado usado e ser reprodutível.

## 5. Relatórios

O sistema deverá oferecer:

1. relatório geral com concurso, dezenas selecionadas, resultado oficial e
   totais de combinações com zero a seis acertos;
2. filtro `Todos` ou `Maior que 3`;
3. relatório detalhado das combinações com quatro, cinco ou seis acertos,
   incluindo identificação externa quando existente;
4. geração de PDF do relatório detalhado, sob comando do usuário.

Quando não houver acertos no recorte solicitado, o sistema deverá informar
claramente, em vez de gerar um relatório vazio ou enganoso.

## 6. Segurança e auditoria

- O modo inicial será `SIMULADOR`; o modo `REAL` exigirá ativação explícita.
- Nenhum envio real será iniciado apenas ao abrir a página.
- Toda remessa guardará origem, parâmetros fotografados, combinações, custo,
  tentativas, estado e identificações externas.
- Logs não poderão conter credenciais ou dados sensíveis de pagamento.
- A confirmação humana no portal será sempre posterior ao preenchimento
  automatizado.
- Uma remessa confirmada não poderá ser apagada; correções serão novos eventos.

## 7. Critérios de aceite do contrato

O desenvolvimento posterior deverá demonstrar que:

- estudos não registrados são recusados;
- somente combinações da seleção ativa e encerrada são aceitas;
- preços e limites vêm de parâmetros vigentes e são fotografados na remessa;
- o simulador permite testar todo o fluxo sem acessar a CAIXA;
- falhas parciais não duplicam jogos;
- nenhuma compra ou pagamento é confirmado automaticamente;
- a conferência produz totais coerentes entre zero e seis acertos;
- relatórios distinguem combinações preparadas, confirmadas e não enviadas.

## 8. Fora do escopo desta etapa

- escolha da biblioteca e dos seletores definitivos do portal;
- criação das tabelas e migrações;
- endpoints e serviços;
- construção da página;
- acesso real à conta CAIXA;
- compra ou pagamento de apostas;
- página geral de Resultados além da conferência vinculada às remessas.


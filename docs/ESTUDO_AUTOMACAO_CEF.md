# Estudo técnico do modo real da Integração CEF

Data da verificação: 25/11/2026.

## Constatações oficiais

- O endereço oficial divulgado pela CAIXA é
  `https://www.loteriasonline.caixa.gov.br`.
- A aposta somente deve ser considerada válida depois de efetivada e com
  comprovante; preencher jogos ou carrinho não comprova registro.
- Autenticação, revisão, confirmação e pagamento pertencem ao usuário.
- Não foi identificada, na documentação pública oficial consultada, uma API
  aberta para registrar apostas programaticamente.

Fontes oficiais consultadas:

- https://caixanoticias.caixa.gov.br/Paginas/Not%C3%ADcias/2024/12-DEZEMBRO/Portal-Loterias-Online-e-o-unico-site-oficial-de-apostas-das-Loterias-CAIXA%2C-inclusive-a-Mega-da-Virada.aspx
- https://www.caixa.gov.br/atendimento/aplicativos/app-loterias/Paginas/default.aspx
- https://caixanoticias.caixa.gov.br/Paginas/Not%C3%ADcias/2026/11-NOVEMBRO/Caixa-Loterias-passa-a-pagar-via-Pix-premios-de-apostas-feitas-nos-canais-digitais.aspx

## Decisão técnica

O futuro adaptador usará Playwright de forma assistida. Ele poderá abrir
somente o domínio oficial, aguardar a autenticação manual, preencher os jogos,
capturar identificações expostas pelo portal e parar antes da confirmação da
compra. Não armazenará senha, código de autenticação ou dados de pagamento.

CAPTCHA, bloqueios, limites e controles de acesso nunca serão contornados. Uma
mudança de layout deverá falhar de forma segura e preservar a remessa.

## Situação desta etapa

Foi criado o contrato do adaptador e a verificação de prontidão. A execução
real permanece bloqueada porque os seletores do portal ainda não foram
validados em testes específicos. O simulador continua sendo o único executor.

## Validação controlada da Etapa 11

- O Playwright foi exercitado com o Chrome instalado em uma página local
  controlada que representa seleção de dezenas, inclusão e identificação.
- Duas combinações simuladas foram preenchidas e receberam os identificadores
  `SIM-1` e `SIM-2`.
- A ação de confirmação permaneceu sem qualquer acionamento.
- A abertura estritamente de leitura da entrada pública oficial retornou
  `HTTP 403` e a página de proteção `Azion - Default error page`.

O resultado público não permite validar seletores da área autenticada. Por
isso, nenhum seletor real foi presumido, não houve login, carrinho, aposta ou
pagamento, e o modo real continua bloqueado até uma validação assistida
específica.

## Validação assistida da Etapa 12

Em navegador Edge visível e com perfil temporário, o usuário aceitou os termos
e navegou manualmente até `#/mega-sena`. A inspeção foi somente estrutural:
nenhuma dezena foi selecionada e nenhuma ação de carrinho, confirmação ou
pagamento foi executada.

Estrutura observada em 25/11/2026:

- título da página: `Mega-Sena: Aposte`;
- 60 dezenas: `a > span > span.ng-binding`;
- ação posterior: botão `Colocar no Carrinho`;
- ação de persistência: botão `Salvar carrinho`;
- ausência de `iframe` no volante.

Esses seletores ficam documentados para o próximo adaptador, mas sua simples
identificação não libera execução real. Seleção de dezenas e carrinho continuam
bloqueados até a etapa piloto específica e autorizada.

## Piloto reversível da Etapa 13

O piloto foi executado no volante oficial com as dezenas `01, 10, 20, 30,
40, 60`. As seis dezenas apresentaram mudança de estado e, após um intervalo
controlado, foram desmarcadas e conferidas no estado original. O botão
`Colocar no Carrinho` não foi acionado e nenhuma aposta foi enviada, confirmada
ou paga.

A validação também revelou que a aplicação Angular possui uma montagem
transitória do volante. O adaptador deve aguardar a estrutura definitiva por
três leituras consecutivas antes de operar.

## Carrinho reversível da Etapa 14

Uma combinação piloto foi selecionada e adicionada ao carrinho temporário. O
portal apresentou exatamente um controle de remoção, identificado por
`a.data-remover_aposta_carrinho_resumido`. Após autorização interna da etapa,
esse controle foi acionado e uma nova inspeção confirmou que nenhum item
permaneceu no carrinho.

O botão `Salvar carrinho` não foi acionado. Não houve confirmação de compra,
pagamento ou registro de aposta.

## Lote reversível da Etapa 15

Três combinações distintas foram adicionadas sequencialmente ao carrinho
temporário. A quantidade foi conferida após cada inclusão (`1`, `2` e `3`). No
contêiner `.volantes-box`, o portal apresentou valor unitário de `R$ 6,00` e
total de `R$ 18,00`.

Os três controles de lixeira foram acionados individualmente e a inspeção final
confirmou zero itens restantes. `Salvar carrinho`, confirmação de compra e
pagamento permaneceram sem acionamento.
## Etapa 16 — adaptador reutilizável ligado às remessas

- A remessa e suas combinações são carregadas do banco em ordem, como fotografia somente de leitura.
- O adaptador aceita exclusivamente remessa `REAL` no estado `VALIDADA`.
- Antes de preencher, confere quantidade, combinações, preço atual e limites configurados.
- Cada execução exige autorização assistida explícita e carrinho inicialmente vazio.
- O preenchimento confere a quantidade após cada inclusão e ao final.
- O adaptador para em `PRONTA_PARA_SALVAR_CARRINHO` e nunca aciona **Salvar carrinho**.
- O simulador permanece como modo operacional padrão; não foi criado endpoint para iniciar o portal real.

## Etapa 17 — fotografia controlada da remessa real

- Somente uma remessa `SIMULADOR` em `CONFIRMADA` pode originar a fotografia.
- A fotografia copia os mesmos itens e preserva o vínculo `id_remessa_origem`.
- O modo real e os parâmetros conferidos precisam estar explicitamente habilitados.
- Quantidade, preço e limites vigentes são novamente conferidos.
- A criação é idempotente: a mesma origem não produz duas remessas reais.
- A nova remessa nasce `REAL` e `VALIDADA`, sem abrir navegador ou preencher jogos.

## Etapa 18 — confirmação visual da fotografia real

- A lista diferencia remessas `SIMULADOR` e fotografias `REAL`.
- Uma simulação confirmada oferece a ação **Preparar fotografia real**.
- O modal apresenta origem, quantidade de combinações e custo previsto.
- A mensagem de segurança informa que nenhum navegador ou preenchimento será iniciado.
- Depois da criação, a fotografia e seu identificador de origem aparecem na lista.
- A mesma simulação deixa de oferecer nova criação, reforçando a idempotência.

## Etapa 19 — execução assistida controlada

- Apenas uma fotografia `REAL` no estado `VALIDADA` pode iniciar o preenchimento.
- A interface exige a confirmação explícita `PREENCHER_ATE_ANTES_DE_SALVAR_CARRINHO`.
- O Microsoft Edge é aberto visivelmente e a autenticação e a navegação continuam sob controle do usuário.
- A execução ocorre em segundo plano e a página consulta e apresenta suas etapas de progresso.
- A remessa passa por `EM_PREENCHIMENTO` e termina em `PRONTA_PARA_CONFIRMACAO` após a conferência do carrinho.
- O navegador permanece aberto para revisão humana.
- A automação não aciona **Salvar carrinho**, não confirma compra e não realiza pagamento.
- Os testes automatizados desta etapa não acessam o portal oficial.


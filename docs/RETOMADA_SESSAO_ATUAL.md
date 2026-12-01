# Roteiro de retomada da sessão atual

## Atualização de 2026-12-01

- O comparativo recarrega somente o Registro ativo do concurso-alvo atual.
- Estudos persistem limite, aprovadas e métricas do Screener.
- O modal possui **Calcular faltantes**, processamento sequencial, retomada,
  encerramento seguro, barra animada e tempo decorrido.
- A tabela ordena dezenas em ordem decrescente e mostra **Retido (%)**.
- A migração `052_metricas_screener_estudos.sql` foi aplicada no banco local.
- O servidor local atualizado usa a porta 5050.
- Teste operacional pendente: repetir **Calcular faltantes** para as três
  configurações que falharam antes da correção do contrato enviado à API.

Atualizado em 2026-11-29. Este documento é o ponto de entrada curto para uma
nova sessão de desenvolvimento. Ele não substitui os contratos técnicos.

## Texto que o usuário pode enviar em uma nova sessão

> Estamos retomando o projeto Game/MSen em `C:\Applications_DSB\Game`, branch
> `developer`. Leia primeiro `docs/RETOMADA_SESSAO_ATUAL.md` e depois os
> arquivos indicados nele. Confira também `git status`, `git log -5` e os testes
> atuais antes de sugerir mudanças. Não altere código, banco, servidor, commit
> ou push sem minha autorização. Trabalhamos por etapas: apresente a etapa,
> peça autorização, execute somente o autorizado, teste, informe o resultado e
> peça autorização para a etapa seguinte. Responda de forma curta.

## Objetivo do sistema

O Game/MSen analisa resultados da Mega-Sena. O fluxo principal é:

1. manter os resultados oficiais atualizados;
2. usar configurações `k` e `j` para selecionar dezenas candidatas;
3. formar combinações de seis dezenas;
4. aplicar o Screener estatístico, geométrico e de padrões;
5. registrar as combinações aprovadas para o concurso-alvo;
6. preparar o envio assistido à CEF;
7. posteriormente conferir os acertos após o sorteio.

O sistema não promete prever sorteios. Configurações e filtros são mecanismos
de estudo e redução de combinações.

## Forma de trabalhar com o usuário

- O usuário prefere explicações curtas e objetivas.
- Não escrever textos longos quando uma resposta direta for suficiente.
- Não modificar nada enquanto o usuário estiver apenas explicando ou pedindo
  opinião.
- Quando houver plano, cada etapa exige autorização expressa.
- Não avançar automaticamente para a etapa seguinte.
- Não fazer commit, push, alteração destrutiva ou operação no banco sem pedido
  explícito.
- Antes de mudar uma regra, explicar com palavras simples o que foi entendido.
- Preservar o padrão visual e os modais já utilizados pelo sistema.
- Mensagens importantes, confirmações e erros devem aparecer em modal, não em
  texto pequeno perdido na página.
- Evitar aumentar desnecessariamente a altura vertical das páginas.

## Estado versionado

- Repositório remoto: `https://github.com/DSBTERMENGE/game.git`.
- Branch de trabalho: `developer`.
- Último commit desta sessão: `e4031c2 feat: comparar estudos da seleção de dezenas`.
- Commit de segurança anterior: `6ff1a8c Corrige sincronizacao e registro ativo da selecao`.
- O commit `e4031c2` já foi enviado para `origin/developer`.
- Ao final desse commit, o repositório estava sem alterações pendentes.

## Trabalho mais recente: comparação de configurações

O problema era escolher o registro ativo sem anotar manualmente os resultados
de cada configuração. Agora cada configuração testada para o concurso atual
gera um estudo persistido.

Fluxo implementado:

1. O usuário escolhe uma configuração e clica em **Selecionar dezenas**.
2. O estudo da configuração e suas dezenas fica registrado para comparação.
3. O usuário clica em **Formar jogos**, informa o limite e executa
   **Combinações aprovadas**.
4. O resultado do Screener é associado ao estudo: combinações brutas, limite
   solicitado e quantidade aprovada.
5. O usuário repete isso apenas para as configurações que deseja comparar.
6. Ao clicar em **Registrar dezenas para o concurso XXXX**, abre-se um modal
   comparativo.
7. O modal mostra somente estudos do concurso atual, ordenados pela quantidade
   de dezenas.
8. Resultados entre 80 e 120 combinações aprovadas recebem fundo verde-claro.
9. Estudo sem Screener executado aparece e pode ser escolhido; limite e
   aprovadas são informações adicionais quando existirem.
10. Se já existir registro ativo, ele aparece previamente marcado.
11. O usuário seleciona um estudo, continua e confirma no segundo modal.
12. O servidor impede ativar estudo antigo, mas não exige Screener para definir
    o registro ativo.

Persistência criada pela migração
`database/migrations/051_estudos_configuracao_selecao.sql`.

## Regras importantes da Seleção de dezenas

- Trocar a configuração na caixa de seleção não deve calcular dezenas sozinho.
- As dezenas só mudam quando o usuário pressiona **Selecionar dezenas**.
- Qualquer seleção calculada é um estudo até ser confirmada como registro ativo.
- Cada concurso-alvo possui uma única seleção ativa.
- Uma configuração pode ser testada sem ser escolhida como ativa.
- Somente o registro ativo permite registrar/exportar combinações destinadas à
  CEF.
- Registrar combinações CEF encerra a seleção daquele concurso e impede
  substituição incompatível.
- **Recarregar Reg. Ativo** não deve tratar um registro de concurso antigo como
  se fosse atual.
- Depois da atualização dos resultados, o concurso-alvo passa a ser o último
  concurso local mais um.

## Atualização de resultados

A página **Seleção de dezenas** possui **Atualizar resultados**. O backend
consulta a API oficial da Caixa, compara o último concurso local com o último
oficial e baixa os concursos pendentes individualmente. A gravação deve ser
atômica: se uma consulta falhar, nenhum resultado parcial é confirmado.

Após uma sincronização, as referências dependentes precisam estar homologadas
ou recalculadas antes do Screener. Não remover essa proteção apenas para fazer
o fluxo avançar.

Na última utilização observada na conversa, foram inseridos 22 concursos e o
último local passou a 3091, com alvo 3092. Esses números são apenas evidência
histórica; devem ser consultados novamente, pois mudam com novos sorteios.

## Integração CEF

A página **Integração CEF** trabalha com combinações já registradas pela página
**Seleção de dezenas**. Ela não deve escolher dezenas aleatórias nem refazer o
Screener.

Decisões aprovadas:

- o bloco se chama **Envio de apostas**;
- não existe tabela paralela permanente de “simulação”;
- as combinações são divididas em memória conforme o máximo por remessa;
- uma combinação enviada recebe identificação da CEF e data de envio;
- combinações confirmadas não devem ser reenviadas;
- falhas devem permitir retomar apenas o que ainda não foi enviado;
- o sistema nunca deve confirmar pagamento sem ação consciente do usuário;
- o botão de Excel foi mantido para novo download quando necessário;
- o antigo estudo comparativo de custo foi abandonado; o custo é calculado a
  partir das combinações registradas, preço unitário e tamanho das remessas.

A automação real da CEF é sensível a mudanças no portal, autenticação e regras
oficiais. Conferir o contrato e o código antes de afirmar que o envio real está
pronto para uso financeiro.

## Testes concluídos no último trabalho

- suíte completa do backend aprovada;
- suíte completa do frontend: 180 testes aprovados;
- 11 testes opcionais de navegador foram ignorados por ausência do pacote
  Playwright no ambiente Python;
- testes direcionados finais da Ajuda e Seleção: 23 aprovados;
- testes direcionados finais do backend: 37 aprovados;
- `git diff --check` sem erros.

## Teste manual pendente/recomendado

1. Abrir `/selecao-dezenas.html` e usar `Ctrl + Shift + R`.
2. Testar duas ou mais configurações com **Selecionar dezenas**.
3. Em cada uma, usar **Formar jogos**, informar o limite e executar
   **Combinações aprovadas**.
4. Abrir **Registrar dezenas para o concurso XXXX**.
5. Conferir se aparecem apenas os estudos realizados no concurso atual.
6. Conferir dezenas, combinações brutas, limite e aprovadas.
7. Conferir o verde-claro apenas entre 80 e 120 aprovadas.
8. Conferir que estudo sem Screener pode ser selecionado.
9. Escolher um estudo, continuar, confirmar e verificar o registro ativo.
10. Reabrir o comparativo e verificar se o ativo aparece previamente marcado.

Se aparecer erro, registrar a mensagem exata, a ação que a precedeu e uma
captura de tela. Não corrigir por hipótese antes de reproduzir o problema.

## Ordem recomendada de leitura para uma nova sessão

Leitura mínima para retomar o assunto atual:

1. `docs/RETOMADA_SESSAO_ATUAL.md` — este resumo.
2. `CONTINUIDADE_IA.md` — memória longa do projeto; contém história extensa.
3. `docs/INDICE_DOCUMENTACAO.md` — distingue documentos vigentes e históricos.
4. `docs/CONTRATO_SELECAO_DEZENAS.md` — regras funcionais da página.
5. `docs/API_SELECAO_DEZENAS.md` — contratos HTTP.
6. `docs/CONTRATO_INTEGRACAO_SCREENER_FORMACAO_JOGOS.md` — ligação com o
   Screener.
7. `docs/CONTRATO_INTEGRACAO_CEF.md` — regras da etapa seguinte.
8. `docs/API_INTEGRACAO_CEF.md` — rotas da integração.
9. `notas/decisoes.md` — decisões aprovadas.
10. `frontend/js/ajuda-conteudo.js`, tópico `pagina-selecao-dezenas` — descrição
    operacional mostrada ao usuário.

Código principal do trabalho recém-concluído:

- `frontend/selecao-dezenas.html`;
- `frontend/js/selecao-dezenas.js`;
- `frontend/css/selecao-dezenas.css`;
- `MSen/src/msen/api/selecao_dezenas.py`;
- `MSen/src/msen/services/estudos_configuracao_selecao.py`;
- `database/migrations/051_estudos_configuracao_selecao.sql`;
- `MSen/tests/test_estudos_configuracao_selecao.py`;
- `MSen/tests/test_api_selecao_dezenas.py`;
- `frontend/tests/selecao_dezenas_pagina.test.mjs`.

## Primeiras verificações técnicas da nova sessão

Executar somente verificações de leitura antes de propor mudanças:

```powershell
git status --short
git branch --show-current
git log -5 --oneline
```

Confirmar que a branch é `developer` e que o commit `e4031c2` está presente.
Depois, executar os testes proporcionais ao próximo trabalho. Não presumir que
um documento antigo descreve melhor o sistema do que o código e os testes
atuais.

## Próximo ponto de decisão

Primeiro, o usuário precisa concluir o teste manual do novo modal comparativo.
Se for aprovado, decidir com ele qual será o próximo trabalho. Não iniciar por
conta própria alterações na Integração CEF, novos critérios de pontuação das
combinações ou expansão para outras loterias.

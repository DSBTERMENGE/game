# Remoção definitiva de `PD_xxx` e `PG_xxx`

## Situação atual

As telas e APIs atuais identificam grupos e padrões por `id_grupo` e
`id_padrao`. As colunas `grupo_cod` e `padrao_cod`, porém, ainda não podem ser
removidas do PostgreSQL porque há rotinas antigas ativas que as consultam.

Dependências que precisam ser eliminadas ou migradas antes da alteração do
banco:

1. recálculo e classificação histórica executados durante a importação;
2. sincronização e leitura da validação persistida antiga;
3. comparação apresentada pelo Screener atual com o Screener anterior;
4. catálogo Python que ainda associa detectores a códigos `PD_xxx`;
5. esquema canônico e cargas iniciais que ainda geram `PD_xxx` e `PG_xxx`.

## Ordem segura

### A. Classificação e importação

**Concluída na Etapa 6.4.A.** O classificador passou a devolver chaves
semânticas; o recálculo resolve os padrões por `funcao_detectora` e persiste
somente `id_grupo` e `id_padrao`. O adaptador do Screener anterior permanece
temporariamente isolado até a Etapa C.

- Trocar resultados de classificadores baseados em `padrao_cod` por uma chave
  semântica interna ou pelo `id_padrao` resolvido no banco.
- Persistir somente `id_grupo` e `id_padrao`.
- Confirmar a importação e o recálculo completo do histórico.

### B. Validação antiga

**Concluída na Etapa 6.4.B.** A sincronização resolve grupos e padrões pelas
funções Python cadastradas e persiste seus IDs. O mapa fixo entre códigos foi
removido e a leitura detalhada passou a devolver IDs e nomes.

- Trocar consultas e contratos que ainda devolvem códigos por IDs e nomes.
- Remover o mapa fixo `PD_xxx -> PG_xxx`.
- Confirmar que a página atual de Validação e auditoria continua usando apenas
  `id_grupo`, `id_padrao` e `funcao_detectora`.

### C. Comparação com o Screener anterior

**Concluída na Etapa 6.4.C.** A segunda execução usada apenas para comparar o
resultado atual com o Screener anterior foi removida do serviço e da página.
Teste, Aplicação e Seleção de dezenas continuam compartilhando exclusivamente
o motor extensível atual, baseado em IDs.

- Remover a implementação anterior baseada em códigos ou migrá-la para IDs.
- Preservar somente o motor extensível usado pelo Teste, Aplicação e Seleção de
  dezenas.

### D. Persistência do cadastro

**Concluída funcionalmente na Etapa 6.4.D.** Modelos, APIs e atualização de
estatísticas trabalham por `id_grupo` e `id_padrao`. A geração dos códigos
permanece apenas como compatibilidade SQL temporária porque as colunas ainda
são obrigatórias no esquema atual; ela será eliminada junto com as colunas na
Etapa E.

- Retirar `grupo_cod` e `padrao_cod` dos modelos dos repositórios.
- Criar grupos e padrões sem sequências auxiliares de códigos.
- Atualizar estatísticas usando `id_padrao`.

### E. Migração PostgreSQL

**Auditoria E.1 concluída: migração ainda não liberada.** Foram encontrados
20 arquivos Python e o esquema canônico com referências remanescentes. Antes
do `ALTER TABLE`, ainda é necessário:

1. remover módulos legados do Screener anterior (`ativacao`,
   `comparacao_ordens`, `familia_padroes`, `politicas` e estruturas antigas da
   fotografia) que continuam baseados em códigos;
2. eliminar o perfil antigo de raridade ainda presente, mas não exportado, em
   `services/classificacao_padroes.py`;
3. trocar o catálogo/registro histórico dos detectores e as estatísticas para
   chaves semânticas ou funções Python;
4. retirar dos repositórios o SQL temporário que ainda gera códigos para
   satisfazer o esquema atual;
5. reescrever a carga inicial do `schema_postgresql.sql` usando nomes, funções
   e relacionamentos por IDs.

**Etapa 6.4.E.2 concluída.** Os módulos exclusivos do Screener anterior
(`ativacao`, `comparacao_ordens`, `familia_padroes` e `politicas`) foram
removidos, assim como suas exportações públicas. O cálculo antigo de perfil por
limite de raridade foi retirado de `services/classificacao_padroes.py`; permaneceu
somente o recálculo histórico identificado por `id_grupo`, `id_padrao` e função
detectora. Testes e utilitários exclusivos desses componentes foram
neutralizados. As estruturas antigas da fotografia serão tratadas junto do
catálogo na E.3, pois ainda compartilham o contrato de configuração.

**Etapa 6.4.E.3 concluída.** O catálogo de detectores e as estatísticas
históricas passaram a usar chaves semânticas, mantendo a persistência por
`id_padrao` e pela função Python. A fotografia de execução deixou de carregar
perfil, limite e seleção por raridade. O filtro diagonal antigo baseado em
incidência histórica também foi removido; o critério diagonal vigente permanece
registrado diretamente por sua função analisadora. As referências restantes a
`PD_xxx`, `PG_xxx`, `padrao_cod` e `grupo_cod` ficaram concentradas nos
repositórios/SQL temporários e na configuração antiga, que serão retirados na
E.4 antes da migração física.

**Etapa 6.4.E.4 concluída.** A configuração do Screener deixou de possuir
limite, regras e critérios de raridade. Os módulos do motor anterior que ainda
dependiam desse contrato foram retirados do carregamento e neutralizados. As
operações públicas dos repositórios de grupos e padrões agora trabalham apenas
com `id_grupo` e `id_padrao`. A leitura e a geração interna de `PG_xxx` e
`PD_xxx` permanecem temporariamente somente para satisfazer as colunas
obrigatórias do banco atual; serão eliminadas pela migração física da E.5.
Foram aprovados 871 testes de backend e 176 testes de frontend.

Portanto, aplicar agora a remoção física quebraria cadastro, carga inicial e
rotinas históricas.

Somente depois das etapas anteriores, criar a migração ativa seguinte à `038`.
Ela deverá executar, em uma única transação:

```sql
ALTER TABLE padroes_subgrupo
    DROP CONSTRAINT IF EXISTS uk_padroes_padrao_cod,
    DROP CONSTRAINT IF EXISTS ck_padroes_padrao_cod_formato,
    DROP COLUMN IF EXISTS padrao_cod;

ALTER TABLE padroes_grupo
    DROP CONSTRAINT IF EXISTS uk_padroes_grupo_grupo_cod,
    DROP CONSTRAINT IF EXISTS ck_padroes_grupo_grupo_cod_formato,
    DROP COLUMN IF EXISTS grupo_cod;

DROP SEQUENCE IF EXISTS padroes_subgrupo_codigo_seq;
DROP SEQUENCE IF EXISTS padroes_grupo_codigo_seq;
```

O `schema_postgresql.sql` deverá ser atualizado no mesmo passo para que novas
instalações já nasçam sem códigos técnicos.

## Critério de liberação

A migração somente poderá entrar em `database/migrations` quando uma busca em
todo o código de produção não encontrar `padrao_cod`, `grupo_cod`, `PD_` ou
`PG_`, exceto em migrações históricas anteriores à remoção.

Antes da aplicação em banco real devem passar:

- todos os testes backend e frontend;
- teste de criação, edição e exclusão de grupos e padrões;
- importação e recálculo histórico;
- Teste do Screener e Validação e auditoria;
- teste dirigido e aplicação pela Seleção de dezenas.

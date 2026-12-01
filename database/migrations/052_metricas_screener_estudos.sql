-- Métricas necessárias para comparar o impacto do Screener nos estudos.

BEGIN;

ALTER TABLE estudos_configuracao_selecao
    ADD COLUMN quantidade_combinacoes_examinadas BIGINT,
    ADD COLUMN quantidade_combinacoes_excluidas BIGINT,
    ADD COLUMN screener_interrompido_limite BOOLEAN;

ALTER TABLE estudos_configuracao_selecao
    ADD CONSTRAINT ck_estudo_metricas_screener CHECK (
        (
            quantidade_combinacoes_examinadas IS NULL
            AND quantidade_combinacoes_excluidas IS NULL
            AND screener_interrompido_limite IS NULL
        )
        OR
        (
            quantidade_combinacoes_examinadas >= 0
            AND quantidade_combinacoes_excluidas >= 0
            AND quantidade_combinacoes_aprovadas IS NOT NULL
            AND quantidade_combinacoes_examinadas
                = quantidade_combinacoes_excluidas + quantidade_combinacoes_aprovadas
        )
    );

COMMENT ON COLUMN estudos_configuracao_selecao.quantidade_combinacoes_examinadas IS
    'Quantidade efetivamente examinada antes do término ou do limite comparativo.';
COMMENT ON COLUMN estudos_configuracao_selecao.quantidade_combinacoes_excluidas IS
    'Quantidade examinada e barrada pelos filtros do Screener.';
COMMENT ON COLUMN estudos_configuracao_selecao.screener_interrompido_limite IS
    'Indica término antecipado após alcançar o limite de combinações aprovadas.';

COMMIT;

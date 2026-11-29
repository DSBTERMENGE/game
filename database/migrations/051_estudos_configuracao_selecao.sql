-- Histórico comparativo dos estudos realizados antes da escolha do registro ativo.

BEGIN;

CREATE TABLE estudos_configuracao_selecao (
    id_estudo_configuracao BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_configuracao_selecao BIGINT NOT NULL,
    numero_concurso_alvo INTEGER NOT NULL,
    numero_concurso_corte INTEGER NOT NULL,
    dezenas_selecionadas SMALLINT[] NOT NULL,
    quantidade_dezenas SMALLINT NOT NULL,
    quantidade_combinacoes_brutas BIGINT NOT NULL,
    quantidade_maxima_jogos BIGINT,
    quantidade_combinacoes_aprovadas BIGINT,
    screener_executado_em TIMESTAMPTZ,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_estudo_configuracao_selecao FOREIGN KEY (
        id_configuracao_selecao
    ) REFERENCES configuracoes_pesquisa_selecao (id_configuracao_selecao)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT uk_estudo_configuracao_concurso UNIQUE (
        id_configuracao_selecao, numero_concurso_alvo
    ),
    CONSTRAINT ck_estudo_configuracao_concursos CHECK (
        numero_concurso_alvo > 0
        AND numero_concurso_corte > 0
        AND numero_concurso_corte < numero_concurso_alvo
    ),
    CONSTRAINT ck_estudo_configuracao_dezenas CHECK (
        quantidade_dezenas BETWEEN 6 AND 60
        AND cardinality(dezenas_selecionadas) = quantidade_dezenas
    ),
    CONSTRAINT ck_estudo_configuracao_combinacoes CHECK (
        quantidade_combinacoes_brutas > 0
        AND (
            quantidade_maxima_jogos IS NULL
            OR quantidade_maxima_jogos > 0
        )
        AND (
            quantidade_combinacoes_aprovadas IS NULL
            OR quantidade_combinacoes_aprovadas BETWEEN 0 AND quantidade_maxima_jogos
        )
    ),
    CONSTRAINT ck_estudo_configuracao_screener CHECK (
        (quantidade_combinacoes_aprovadas IS NULL AND screener_executado_em IS NULL)
        OR
        (quantidade_combinacoes_aprovadas IS NOT NULL AND screener_executado_em IS NOT NULL)
    )
);

CREATE INDEX ix_estudo_configuracao_concurso
    ON estudos_configuracao_selecao (
        numero_concurso_alvo, quantidade_dezenas, id_configuracao_selecao
    );

COMMENT ON TABLE estudos_configuracao_selecao IS
    'Estudos de dezenas e resultados do Screener comparados antes da escolha do registro ativo.';

COMMIT;

-- Conferência reproduzível das combinações confirmadas da Integração CEF.
BEGIN;

CREATE TABLE conferencias_integracao_cef (
    id_conferencia BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_lote_jogos BIGINT NOT NULL,
    id_resultado BIGINT NOT NULL,
    numero_concurso INTEGER NOT NULL,
    resultado SMALLINT[] NOT NULL,
    dezenas_selecionadas SMALLINT[] NOT NULL,
    acertos_selecao SMALLINT NOT NULL,
    conferida_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_conferencia_lote FOREIGN KEY (id_lote_jogos)
        REFERENCES lotes_jogos_selecao (id_lote_jogos) ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT fk_conferencia_resultado FOREIGN KEY (id_resultado)
        REFERENCES resultados (id_resultado) ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT uk_conferencia_lote UNIQUE (id_lote_jogos),
    CONSTRAINT ck_conferencia_numero CHECK (numero_concurso > 0),
    CONSTRAINT ck_conferencia_resultado CHECK (
        cardinality(resultado) = 6
        AND resultado[1] BETWEEN 1 AND 60 AND resultado[2] BETWEEN 1 AND 60
        AND resultado[3] BETWEEN 1 AND 60 AND resultado[4] BETWEEN 1 AND 60
        AND resultado[5] BETWEEN 1 AND 60 AND resultado[6] BETWEEN 1 AND 60
    ),
    CONSTRAINT ck_conferencia_selecao CHECK (
        cardinality(dezenas_selecionadas) >= 6
    ),
    CONSTRAINT ck_conferencia_acertos CHECK (acertos_selecao BETWEEN 0 AND 6)
);

ALTER TABLE itens_remessa_integracao_cef
    ADD COLUMN id_conferencia BIGINT,
    ADD COLUMN acertos SMALLINT,
    ADD COLUMN conferido_em TIMESTAMPTZ,
    ADD CONSTRAINT fk_item_remessa_conferencia FOREIGN KEY (id_conferencia)
        REFERENCES conferencias_integracao_cef (id_conferencia)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    ADD CONSTRAINT ck_item_remessa_acertos CHECK (
        (id_conferencia IS NULL AND acertos IS NULL AND conferido_em IS NULL)
        OR (id_conferencia IS NOT NULL AND acertos BETWEEN 0 AND 6 AND conferido_em IS NOT NULL)
    );

CREATE INDEX ix_item_remessa_acertos
    ON itens_remessa_integracao_cef (id_conferencia, acertos);

COMMENT ON TABLE conferencias_integracao_cef IS
    'Fotografia do resultado oficial e das dezenas selecionadas usada para conferir um lote.';

COMMIT;

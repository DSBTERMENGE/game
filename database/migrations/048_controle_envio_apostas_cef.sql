-- Controle definitivo do envio das combinações à CEF, sem duplicar remessas.
BEGIN;

ALTER TABLE jogos_selecao_dezenas
    ADD COLUMN id_aposta_caixa VARCHAR(160),
    ADD COLUMN data_envio TIMESTAMPTZ,
    ADD COLUMN codigo_operacao_caixa VARCHAR(160),
    ADD COLUMN indice_aposta_caixa VARCHAR(40),
    ADD CONSTRAINT ck_jogo_envio_caixa_confirmado CHECK (
        (id_aposta_caixa IS NULL AND data_envio IS NULL)
        OR (id_aposta_caixa IS NOT NULL AND BTRIM(id_aposta_caixa) <> '' AND data_envio IS NOT NULL)
    ),
    ADD CONSTRAINT ck_jogo_operacao_caixa CHECK (
        (codigo_operacao_caixa IS NULL AND indice_aposta_caixa IS NULL)
        OR (
            id_aposta_caixa IS NOT NULL
            AND BTRIM(codigo_operacao_caixa) <> ''
            AND BTRIM(indice_aposta_caixa) <> ''
        )
    );

CREATE UNIQUE INDEX uk_jogo_id_aposta_caixa
    ON jogos_selecao_dezenas (id_aposta_caixa)
    WHERE id_aposta_caixa IS NOT NULL;

CREATE INDEX ix_jogo_pendente_envio_caixa
    ON jogos_selecao_dezenas (id_lote_jogos, ordem)
    WHERE data_envio IS NULL;

ALTER TABLE remessas_integracao_cef
    ADD COLUMN codigo_operacao_caixa VARCHAR(160),
    ADD COLUMN confirmada_em TIMESTAMPTZ,
    ADD COLUMN caminho_comprovante VARCHAR(1000),
    ADD COLUMN hash_comprovante CHAR(64),
    ADD COLUMN quantidade_tentativas INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN ultimo_erro VARCHAR(1000),
    ADD CONSTRAINT ck_remessa_confirmacao_caixa CHECK (
        (confirmada_em IS NULL AND codigo_operacao_caixa IS NULL)
        OR (
            confirmada_em IS NOT NULL
            AND codigo_operacao_caixa IS NOT NULL
            AND BTRIM(codigo_operacao_caixa) <> ''
        )
    ),
    ADD CONSTRAINT ck_remessa_comprovante_caixa CHECK (
        (caminho_comprovante IS NULL AND hash_comprovante IS NULL)
        OR (
            caminho_comprovante IS NOT NULL
            AND BTRIM(caminho_comprovante) <> ''
            AND hash_comprovante ~ '^[0-9a-fA-F]{64}$'
        )
    ),
    ADD CONSTRAINT ck_remessa_tentativas_caixa CHECK (quantidade_tentativas >= 0),
    ADD CONSTRAINT ck_remessa_ultimo_erro_caixa CHECK (
        ultimo_erro IS NULL OR BTRIM(ultimo_erro) <> ''
    );

COMMIT;

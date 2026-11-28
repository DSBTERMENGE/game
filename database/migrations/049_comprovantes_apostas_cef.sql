BEGIN;

ALTER TABLE jogos_selecao_dezenas
    ADD COLUMN caminho_comprovante_cef VARCHAR(1000),
    ADD COLUMN hash_comprovante_cef CHAR(64),
    ADD CONSTRAINT ck_jogo_comprovante_cef CHECK (
        (caminho_comprovante_cef IS NULL AND hash_comprovante_cef IS NULL)
        OR (
            data_envio IS NOT NULL
            AND BTRIM(caminho_comprovante_cef) <> ''
            AND hash_comprovante_cef ~ '^[0-9a-fA-F]{64}$'
        )
    );

CREATE INDEX ix_jogo_comprovante_cef
    ON jogos_selecao_dezenas (id_lote_jogos, codigo_operacao_caixa)
    WHERE caminho_comprovante_cef IS NOT NULL;

COMMIT;

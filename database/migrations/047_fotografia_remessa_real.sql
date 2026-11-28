-- Fotografia REAL idempotente originada exclusivamente de simulação confirmada.
BEGIN;

ALTER TABLE remessas_integracao_cef
    ADD COLUMN id_remessa_origem BIGINT,
    ADD CONSTRAINT fk_remessa_origem FOREIGN KEY (id_remessa_origem)
        REFERENCES remessas_integracao_cef (id_remessa)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    DROP CONSTRAINT uk_remessa_lote_numero,
    ADD CONSTRAINT uk_remessa_lote_numero_modo
        UNIQUE (id_lote_jogos, numero_remessa, modo),
    ADD CONSTRAINT ck_remessa_origem_real CHECK (
        (modo = 'SIMULADOR' AND id_remessa_origem IS NULL)
        OR (modo = 'REAL' AND id_remessa_origem IS NOT NULL)
    );

CREATE UNIQUE INDEX uk_remessa_real_origem
    ON remessas_integracao_cef (id_remessa_origem)
    WHERE id_remessa_origem IS NOT NULL;

COMMENT ON COLUMN remessas_integracao_cef.id_remessa_origem IS
    'Simulação confirmada que originou a fotografia REAL imutável.';

COMMIT;

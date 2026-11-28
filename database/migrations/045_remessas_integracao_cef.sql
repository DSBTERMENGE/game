-- Remessas auditáveis da integração CEF, inicialmente restritas ao simulador.
BEGIN;

CREATE TABLE remessas_integracao_cef (
    id_remessa BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_lote_jogos BIGINT NOT NULL,
    numero_remessa INTEGER NOT NULL,
    chave_idempotencia VARCHAR(80) NOT NULL,
    modo VARCHAR(12) NOT NULL DEFAULT 'SIMULADOR',
    estado VARCHAR(32) NOT NULL DEFAULT 'RASCUNHO',
    quantidade_combinacoes INTEGER NOT NULL,
    custo_previsto NUMERIC(14,2) NOT NULL,
    parametros_utilizados JSONB NOT NULL,
    criada_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizada_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_remessa_lote FOREIGN KEY (id_lote_jogos)
        REFERENCES lotes_jogos_selecao (id_lote_jogos)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT uk_remessa_lote_numero UNIQUE (id_lote_jogos, numero_remessa),
    CONSTRAINT uk_remessa_idempotencia UNIQUE (chave_idempotencia),
    CONSTRAINT ck_remessa_modo CHECK (modo IN ('SIMULADOR', 'REAL')),
    CONSTRAINT ck_remessa_estado CHECK (estado IN (
        'RASCUNHO', 'VALIDADA', 'EM_PREENCHIMENTO',
        'PRONTA_PARA_CONFIRMACAO', 'CONFIRMADA', 'FALHOU', 'CANCELADA'
    )),
    CONSTRAINT ck_remessa_quantidades CHECK (
        numero_remessa > 0 AND quantidade_combinacoes > 0 AND custo_previsto >= 0
    )
);

CREATE TABLE itens_remessa_integracao_cef (
    id_remessa BIGINT NOT NULL,
    ordem_remessa INTEGER NOT NULL,
    id_lote_jogos BIGINT NOT NULL,
    ordem_jogo BIGINT NOT NULL,
    estado VARCHAR(16) NOT NULL DEFAULT 'PENDENTE',
    identificacao_externa VARCHAR(160),
    CONSTRAINT pk_item_remessa PRIMARY KEY (id_remessa, ordem_remessa),
    CONSTRAINT fk_item_remessa FOREIGN KEY (id_remessa)
        REFERENCES remessas_integracao_cef (id_remessa)
        ON UPDATE RESTRICT ON DELETE CASCADE,
    CONSTRAINT fk_item_remessa_jogo FOREIGN KEY (id_lote_jogos, ordem_jogo)
        REFERENCES jogos_selecao_dezenas (id_lote_jogos, ordem)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT uk_item_remessa_jogo UNIQUE (id_remessa, id_lote_jogos, ordem_jogo),
    CONSTRAINT ck_item_remessa_ordem CHECK (ordem_remessa > 0 AND ordem_jogo > 0),
    CONSTRAINT ck_item_remessa_estado CHECK (estado IN ('PENDENTE', 'PREENCHIDO', 'FALHOU')),
    CONSTRAINT ck_item_remessa_identificacao CHECK (
        identificacao_externa IS NULL OR BTRIM(identificacao_externa) <> ''
    )
);

CREATE TABLE eventos_remessa_integracao_cef (
    id_evento_remessa BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_remessa BIGINT NOT NULL,
    estado VARCHAR(32) NOT NULL,
    mensagem VARCHAR(500) NOT NULL,
    ocorrido_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_evento_remessa FOREIGN KEY (id_remessa)
        REFERENCES remessas_integracao_cef (id_remessa)
        ON UPDATE RESTRICT ON DELETE CASCADE,
    CONSTRAINT ck_evento_remessa_mensagem CHECK (BTRIM(mensagem) <> '')
);

CREATE INDEX ix_remessa_estado ON remessas_integracao_cef (estado, criada_em);
CREATE INDEX ix_item_remessa_jogo ON itens_remessa_integracao_cef (id_lote_jogos, ordem_jogo);
CREATE INDEX ix_evento_remessa ON eventos_remessa_integracao_cef (id_remessa, ocorrido_em);

COMMENT ON TABLE remessas_integracao_cef IS
    'Lotes imutáveis preparados para o simulador e, futuramente, para envio assistido.';
COMMENT ON TABLE eventos_remessa_integracao_cef IS
    'Trilha cronológica de estados e falhas das remessas.';
COMMIT;

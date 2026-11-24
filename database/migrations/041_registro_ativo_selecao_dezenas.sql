-- Um único registro ativo de dezenas por concurso-alvo e auditoria de exportações.

BEGIN;

ALTER TABLE alvos_pesquisa_selecao
    ADD COLUMN registro_ativo BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN substituido_em TIMESTAMPTZ,
    ADD CONSTRAINT ck_alvo_registro_ativo CHECK (
        NOT registro_ativo OR substituido_em IS NULL
    );

WITH previsoes_ordenadas AS (
    SELECT
        a.id_alvo_selecao,
        ROW_NUMBER() OVER (
            PARTITION BY a.numero_concurso_alvo
            ORDER BY a.selecionado_em DESC, a.id_alvo_selecao DESC
        ) AS ordem
    FROM alvos_pesquisa_selecao a
    JOIN execucoes_pesquisa_selecao e
      ON e.id_execucao_selecao = a.id_execucao_selecao
    WHERE e.tipo_execucao = 'PREVISAO_FUTURA'
)
UPDATE alvos_pesquisa_selecao a
SET registro_ativo = TRUE
FROM previsoes_ordenadas p
WHERE p.id_alvo_selecao = a.id_alvo_selecao
  AND p.ordem = 1;

CREATE UNIQUE INDEX uk_alvo_registro_ativo_concurso
    ON alvos_pesquisa_selecao (numero_concurso_alvo)
    WHERE registro_ativo;

CREATE INDEX ix_alvo_registro_ativo
    ON alvos_pesquisa_selecao (registro_ativo, numero_concurso_alvo);

CREATE TABLE exportacoes_selecao_combinacoes (
    id_exportacao_selecao BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_alvo_selecao BIGINT NOT NULL,
    assinatura_combinacoes CHAR(64) NOT NULL,
    quantidade_combinacoes BIGINT NOT NULL,
    exportada_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_exportacao_selecao_alvo FOREIGN KEY (id_alvo_selecao)
        REFERENCES alvos_pesquisa_selecao (id_alvo_selecao)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT ck_exportacao_selecao_assinatura CHECK (
        assinatura_combinacoes ~ '^[0-9a-f]{64}$'
    ),
    CONSTRAINT ck_exportacao_selecao_quantidade CHECK (
        quantidade_combinacoes > 0
    )
);

CREATE INDEX ix_exportacao_selecao_alvo
    ON exportacoes_selecao_combinacoes (id_alvo_selecao, exportada_em DESC);

CREATE OR REPLACE FUNCTION proteger_configuracao_pesquisa_selecao()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF (
        EXISTS (
            SELECT 1
            FROM execucoes_pesquisa_selecao e
            JOIN alvos_pesquisa_selecao a
              ON a.id_execucao_selecao = e.id_execucao_selecao
            JOIN lotes_jogos_selecao l
              ON l.id_alvo_selecao = a.id_alvo_selecao
            WHERE e.id_configuracao_selecao = OLD.id_configuracao_selecao
              AND l.estado = 'CONCLUIDO'
        )
        OR EXISTS (
            SELECT 1
            FROM execucoes_pesquisa_selecao e
            JOIN alvos_pesquisa_selecao a
              ON a.id_execucao_selecao = e.id_execucao_selecao
            JOIN exportacoes_selecao_combinacoes x
              ON x.id_alvo_selecao = a.id_alvo_selecao
            WHERE e.id_configuracao_selecao = OLD.id_configuracao_selecao
        )
    ) AND ROW(NEW.fator_k, NEW.fator_j, NEW.assinatura_sha256)
        IS DISTINCT FROM ROW(OLD.fator_k, OLD.fator_j, OLD.assinatura_sha256)
    THEN
        RAISE EXCEPTION
            'Os parâmetros de uma configuração com combinações salvas ou exportadas são imutáveis.';
    END IF;
    RETURN NEW;
END;
$$;

COMMIT;

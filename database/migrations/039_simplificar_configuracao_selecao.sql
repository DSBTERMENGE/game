BEGIN;

DROP TRIGGER IF EXISTS tg_proteger_configuracao_pesquisa_selecao ON configuracoes_pesquisa_selecao;
DROP FUNCTION IF EXISTS proteger_configuracao_pesquisa_selecao();
DROP INDEX IF EXISTS uk_config_pesquisa_nome_normalizado;

ALTER TABLE configuracoes_pesquisa_selecao
    DROP CONSTRAINT ck_config_pesquisa_selecao_quantidade,
    DROP CONSTRAINT ck_config_pesquisa_selecao_versao,
    DROP CONSTRAINT ck_config_pesquisa_selecao_versao_assinatura,
    DROP COLUMN modo_quantidade,
    DROP COLUMN quantidade_dezenas,
    DROP COLUMN versao_calculo,
    DROP COLUMN versao_assinatura,
    ADD COLUMN observacao VARCHAR(1000) NOT NULL DEFAULT '',
    ADD CONSTRAINT uk_config_pesquisa_parametros UNIQUE (fator_k, fator_j);

DROP INDEX IF EXISTS ix_execucao_pesquisa_comparacao;
ALTER TABLE execucoes_pesquisa_selecao
    DROP CONSTRAINT uk_execucao_pesquisa_origem,
    DROP CONSTRAINT ck_execucao_pesquisa_versao,
    DROP COLUMN versao_calculo,
    ADD CONSTRAINT uk_execucao_pesquisa_origem UNIQUE (
        tipo_execucao, assinatura_configuracao, assinatura_resultados,
        concurso_alvo_inicial, concurso_alvo_final
    );
CREATE INDEX ix_execucao_pesquisa_comparacao
    ON execucoes_pesquisa_selecao (
        assinatura_resultados, concurso_alvo_inicial, concurso_alvo_final
    );

ALTER TABLE alvos_pesquisa_selecao
    DROP CONSTRAINT ck_alvo_pesquisa_quantidades,
    DROP COLUMN quantidade_configurada,
    DROP COLUMN limite_nao_atingido,
    ADD CONSTRAINT ck_alvo_pesquisa_quantidades CHECK (
        quantidade_aprovada BETWEEN 0 AND 60
        AND quantidade_retornada = quantidade_aprovada
    );

CREATE OR REPLACE FUNCTION proteger_configuracao_pesquisa_selecao()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM execucoes_pesquisa_selecao
        WHERE id_configuracao_selecao = OLD.id_configuracao_selecao
    ) AND ROW(NEW.fator_k, NEW.fator_j, NEW.assinatura_sha256)
        IS DISTINCT FROM ROW(OLD.fator_k, OLD.fator_j, OLD.assinatura_sha256)
    THEN
        RAISE EXCEPTION 'Os parâmetros de uma configuração utilizada são imutáveis.';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER tg_proteger_configuracao_pesquisa_selecao
BEFORE UPDATE ON configuracoes_pesquisa_selecao
FOR EACH ROW EXECUTE FUNCTION proteger_configuracao_pesquisa_selecao();

COMMIT;

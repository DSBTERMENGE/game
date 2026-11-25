-- Encerra a seleção ativa quando suas combinações são registradas.

BEGIN;

ALTER TABLE alvos_pesquisa_selecao
    ADD COLUMN encerrado BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN encerrado_em TIMESTAMPTZ,
    ADD CONSTRAINT ck_alvo_encerramento CHECK (
        (NOT encerrado AND encerrado_em IS NULL)
        OR (encerrado AND encerrado_em IS NOT NULL AND registro_ativo)
    );

UPDATE alvos_pesquisa_selecao AS alvo
SET encerrado = TRUE,
    encerrado_em = COALESCE((
        SELECT MAX(lote.concluido_em)
        FROM lotes_jogos_selecao AS lote
        WHERE lote.id_alvo_selecao = alvo.id_alvo_selecao
          AND lote.estado = 'CONCLUIDO'
    ), CURRENT_TIMESTAMP)
WHERE alvo.registro_ativo
  AND EXISTS (
      SELECT 1
      FROM lotes_jogos_selecao AS lote
      WHERE lote.id_alvo_selecao = alvo.id_alvo_selecao
        AND lote.estado = 'CONCLUIDO'
  );

CREATE OR REPLACE FUNCTION proteger_alvo_selecao_encerrado()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        IF OLD.encerrado THEN
            RAISE EXCEPTION 'Uma seleção encerrada não pode ser excluída.';
        END IF;
        RETURN OLD;
    END IF;
    IF TG_OP = 'UPDATE' AND OLD.encerrado AND (
        NOT NEW.encerrado
        OR NOT NEW.registro_ativo
        OR ROW(
            NEW.id_execucao_selecao,
            NEW.numero_concurso_alvo,
            NEW.numero_concurso_corte,
            NEW.quantidade_configurada,
            NEW.quantidade_aprovada,
            NEW.quantidade_retornada,
            NEW.limite_nao_atingido,
            NEW.quantidade_combinacoes_brutas,
            NEW.motivo,
            NEW.selecionado_em
        ) IS DISTINCT FROM ROW(
            OLD.id_execucao_selecao,
            OLD.numero_concurso_alvo,
            OLD.numero_concurso_corte,
            OLD.quantidade_configurada,
            OLD.quantidade_aprovada,
            OLD.quantidade_retornada,
            OLD.limite_nao_atingido,
            OLD.quantidade_combinacoes_brutas,
            OLD.motivo,
            OLD.selecionado_em
        )
    ) THEN
        RAISE EXCEPTION 'Uma seleção encerrada não permite alteração nem substituição.';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER tg_proteger_alvo_selecao_encerrado
BEFORE UPDATE OR DELETE ON alvos_pesquisa_selecao
FOR EACH ROW EXECUTE FUNCTION proteger_alvo_selecao_encerrado();

COMMIT;

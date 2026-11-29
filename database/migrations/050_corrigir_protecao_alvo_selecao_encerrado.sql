-- Corrige o gatilho após a simplificação da seleção realizada na migração 039.

BEGIN;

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
            NEW.quantidade_aprovada,
            NEW.quantidade_retornada,
            NEW.quantidade_combinacoes_brutas,
            NEW.motivo,
            NEW.selecionado_em
        ) IS DISTINCT FROM ROW(
            OLD.id_execucao_selecao,
            OLD.numero_concurso_alvo,
            OLD.numero_concurso_corte,
            OLD.quantidade_aprovada,
            OLD.quantidade_retornada,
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

COMMIT;

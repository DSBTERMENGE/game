BEGIN;

UPDATE configuracoes_pesquisa_selecao
SET nome = 'Config: k=' ||
    REPLACE(
        CASE
            WHEN fator_k = ROUND(fator_k, 2) THEN TO_CHAR(fator_k, 'FM0.00')
            ELSE RTRIM(TO_CHAR(fator_k, 'FM0.000000'), '0')
        END,
        '.', ','
    ) || '; j=' ||
    REPLACE(
        CASE
            WHEN fator_j = ROUND(fator_j, 2) THEN TO_CHAR(fator_j, 'FM0.00')
            ELSE RTRIM(TO_CHAR(fator_j, 'FM0.000000'), '0')
        END,
        '.', ','
    );

COMMENT ON COLUMN configuracoes_pesquisa_selecao.nome IS
    'Nome técnico gerado automaticamente a partir dos fatores k e j.';

COMMIT;

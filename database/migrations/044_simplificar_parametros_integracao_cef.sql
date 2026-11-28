-- Substitui configurações versionadas por um único registro de parâmetros atuais.
BEGIN;

CREATE TABLE parametros_integracao_cef (
    id_parametros SMALLINT PRIMARY KEY DEFAULT 1,
    url_portal VARCHAR(500) NOT NULL,
    valor_minimo_compra NUMERIC(12,2),
    limite_valor_operacao NUMERIC(12,2),
    limite_valor_diario NUMERIC(12,2),
    maximo_jogos_remessa INTEGER NOT NULL,
    tempo_espera_segundos INTEGER NOT NULL DEFAULT 30,
    maximo_tentativas SMALLINT NOT NULL DEFAULT 3,
    fonte VARCHAR(500),
    conferida_em TIMESTAMPTZ,
    modo_real_habilitado BOOLEAN NOT NULL DEFAULT FALSE,
    atualizada_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_parametros_integracao_linha_unica CHECK (id_parametros = 1),
    CONSTRAINT ck_parametros_integracao_url CHECK (BTRIM(url_portal) ~* '^https://'),
    CONSTRAINT ck_parametros_integracao_valores CHECK (
        (valor_minimo_compra IS NULL OR valor_minimo_compra >= 0)
        AND (limite_valor_operacao IS NULL OR limite_valor_operacao > 0)
        AND (limite_valor_diario IS NULL OR limite_valor_diario > 0)
        AND (limite_valor_operacao IS NULL OR limite_valor_diario IS NULL
             OR limite_valor_operacao <= limite_valor_diario)
    ),
    CONSTRAINT ck_parametros_integracao_remessa CHECK (maximo_jogos_remessa BETWEEN 1 AND 10000),
    CONSTRAINT ck_parametros_integracao_execucao CHECK (
        tempo_espera_segundos BETWEEN 1 AND 600 AND maximo_tentativas BETWEEN 1 AND 10
    ),
    CONSTRAINT ck_parametros_integracao_fonte CHECK (fonte IS NULL OR BTRIM(fonte) <> ''),
    CONSTRAINT ck_parametros_integracao_real_conferido CHECK (
        NOT modo_real_habilitado OR conferida_em IS NOT NULL
    )
);

CREATE TABLE precos_apostas_integracao_cef_atuais (
    id_parametros SMALLINT NOT NULL DEFAULT 1,
    quantidade_dezenas SMALLINT NOT NULL,
    valor_aposta NUMERIC(12,2) NOT NULL,
    CONSTRAINT pk_precos_apostas_integracao_atuais PRIMARY KEY (id_parametros, quantidade_dezenas),
    CONSTRAINT fk_preco_integracao_parametros FOREIGN KEY (id_parametros)
        REFERENCES parametros_integracao_cef (id_parametros) ON UPDATE RESTRICT ON DELETE CASCADE,
    CONSTRAINT ck_preco_integracao_parametros_unicos CHECK (id_parametros = 1),
    CONSTRAINT ck_preco_integracao_dezenas_atuais CHECK (quantidade_dezenas BETWEEN 6 AND 20),
    CONSTRAINT ck_preco_integracao_valor_atual CHECK (valor_aposta > 0)
);

WITH escolhida AS (
    SELECT * FROM configuracoes_integracao_cef
    ORDER BY ativa DESC, atualizada_em DESC, id_configuracao_integracao DESC LIMIT 1
)
INSERT INTO parametros_integracao_cef (
    id_parametros,url_portal,valor_minimo_compra,limite_valor_operacao,
    limite_valor_diario,maximo_jogos_remessa,tempo_espera_segundos,
    maximo_tentativas,fonte,conferida_em,modo_real_habilitado,atualizada_em
)
SELECT 1,url_portal,valor_minimo_compra,limite_valor_operacao,
       limite_valor_diario,maximo_jogos_remessa,tempo_espera_segundos,
       maximo_tentativas,fonte,conferida_em,ambiente='REAL',atualizada_em
FROM escolhida;

INSERT INTO precos_apostas_integracao_cef_atuais (id_parametros,quantidade_dezenas,valor_aposta)
SELECT 1,p.quantidade_dezenas,p.valor_aposta
FROM precos_apostas_integracao_cef p
WHERE p.id_configuracao_integracao = (
    SELECT id_configuracao_integracao FROM configuracoes_integracao_cef
    ORDER BY ativa DESC,atualizada_em DESC,id_configuracao_integracao DESC LIMIT 1
);

DROP TABLE precos_apostas_integracao_cef;
DROP TABLE configuracoes_integracao_cef;
ALTER TABLE precos_apostas_integracao_cef_atuais RENAME TO precos_apostas_integracao_cef;

COMMENT ON TABLE parametros_integracao_cef IS
    'Registro único dos parâmetros operacionais atuais da integração assistida com a CAIXA.';
COMMENT ON TABLE precos_apostas_integracao_cef IS
    'Preços atuais por quantidade de dezenas; valores anteriores não são versionados.';
COMMIT;

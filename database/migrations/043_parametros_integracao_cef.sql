-- Parâmetros versionados da integração assistida com as Loterias CAIXA.

BEGIN;

CREATE TABLE configuracoes_integracao_cef (
    id_configuracao_integracao BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome VARCHAR(120) NOT NULL,
    ambiente VARCHAR(12) NOT NULL DEFAULT 'SIMULADOR',
    url_portal VARCHAR(500) NOT NULL,
    valor_minimo_compra NUMERIC(12,2),
    limite_valor_operacao NUMERIC(12,2),
    limite_valor_diario NUMERIC(12,2),
    maximo_jogos_remessa INTEGER NOT NULL,
    tempo_espera_segundos INTEGER NOT NULL DEFAULT 30,
    maximo_tentativas SMALLINT NOT NULL DEFAULT 3,
    vigencia_inicio DATE NOT NULL,
    vigencia_fim DATE,
    fonte VARCHAR(500),
    conferida_em TIMESTAMPTZ,
    ativa BOOLEAN NOT NULL DEFAULT FALSE,
    criada_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizada_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT ck_config_integracao_nome CHECK (BTRIM(nome) <> ''),
    CONSTRAINT ck_config_integracao_ambiente CHECK (
        ambiente IN ('SIMULADOR', 'REAL')
    ),
    CONSTRAINT ck_config_integracao_url CHECK (BTRIM(url_portal) ~* '^https://'),
    CONSTRAINT ck_config_integracao_valores CHECK (
        (valor_minimo_compra IS NULL OR valor_minimo_compra >= 0)
        AND (limite_valor_operacao IS NULL OR limite_valor_operacao > 0)
        AND (limite_valor_diario IS NULL OR limite_valor_diario > 0)
        AND (limite_valor_operacao IS NULL OR limite_valor_diario IS NULL
             OR limite_valor_operacao <= limite_valor_diario)
    ),
    CONSTRAINT ck_config_integracao_remessa CHECK (
        maximo_jogos_remessa BETWEEN 1 AND 10000
    ),
    CONSTRAINT ck_config_integracao_execucao CHECK (
        tempo_espera_segundos BETWEEN 1 AND 600
        AND maximo_tentativas BETWEEN 1 AND 10
    ),
    CONSTRAINT ck_config_integracao_vigencia CHECK (
        vigencia_fim IS NULL OR vigencia_fim >= vigencia_inicio
    ),
    CONSTRAINT ck_config_integracao_fonte CHECK (
        fonte IS NULL OR BTRIM(fonte) <> ''
    ),
    CONSTRAINT ck_config_integracao_real_conferida CHECK (
        ambiente <> 'REAL' OR conferida_em IS NOT NULL
    )
);

CREATE UNIQUE INDEX uk_config_integracao_nome
    ON configuracoes_integracao_cef (LOWER(BTRIM(nome)));
CREATE UNIQUE INDEX uk_config_integracao_ativa_ambiente
    ON configuracoes_integracao_cef (ambiente) WHERE ativa;
CREATE INDEX ix_config_integracao_vigencia
    ON configuracoes_integracao_cef (
        ambiente, vigencia_inicio DESC, vigencia_fim
    );

CREATE TABLE precos_apostas_integracao_cef (
    id_configuracao_integracao BIGINT NOT NULL,
    quantidade_dezenas SMALLINT NOT NULL,
    valor_aposta NUMERIC(12,2) NOT NULL,
    criada_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_precos_apostas_integracao PRIMARY KEY (
        id_configuracao_integracao, quantidade_dezenas
    ),
    CONSTRAINT fk_preco_integracao_configuracao FOREIGN KEY (
        id_configuracao_integracao
    ) REFERENCES configuracoes_integracao_cef (id_configuracao_integracao)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT ck_preco_integracao_dezenas CHECK (
        quantidade_dezenas BETWEEN 6 AND 20
    ),
    CONSTRAINT ck_preco_integracao_valor CHECK (valor_aposta > 0)
);

COMMENT ON TABLE configuracoes_integracao_cef IS
    'Versões dos parâmetros operacionais usados no simulador ou na integração assistida com a CAIXA.';
COMMENT ON TABLE precos_apostas_integracao_cef IS
    'Preços por quantidade de dezenas pertencentes a uma versão dos parâmetros da integração.';

COMMIT;

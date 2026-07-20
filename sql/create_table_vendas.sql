CREATE TABLE IF NOT EXISTS vendas (
    nunota              BIGINT PRIMARY KEY,
    dtneg               TIMESTAMP NOT NULL,
    vlrnota             NUMERIC(15,2) NOT NULL,
    codparc             INTEGER NOT NULL,
    razao_social        TEXT,
    nome_cidade         TEXT,
    cod_uf              INTEGER,
    codvend             INTEGER,
    nome_vendedor       TEXT,
    cod_tipo_operacao   INTEGER,
    desc_tipo_operacao  TEXT,
    qtd_itens           INTEGER,
    ticket_medio_item   NUMERIC(15,2),
    carregado_em        TIMESTAMP NOT NULL DEFAULT now()
);
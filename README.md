# Pipeline de Vendas Sankhya

Pipeline ETL que extrai as maiores vendas faturadas do ERP Sankhya (via API REST) e carrega num banco PostgreSQL, orquestrado pelo Airflow.

## O que o pipeline faz

1. **Extract** (`src/extract_data.py`) — autentica na API Sankhya (OAuth2 client_credentials) e consulta as maiores vendas faturadas de um período via `DbExplorerSP.executeQuery`, já enriquecidas com nome do vendedor, cidade/UF do cliente, descrição do tipo de operação e quantidade de itens. Salva o resultado em `data/maiores_vendas.json`.
2. **Transform** (`src/transform_data.py`) — lê o JSON e trata os dados com pandas: converte datas, ajusta tipos numéricos, padroniza texto e calcula o ticket médio por item. Salva em `data/maiores_vendas_tratado.csv`.
3. **Load** (`src/load_data.py`) — faz upsert do CSV tratado na tabela `vendas` do PostgreSQL (por `nunota`, então pode rodar de novo sem duplicar).

A DAG `dags/dag.py` (`sankhya_etl_pipeline`) encadeia as três etapas (`extract >> transform >> load`) e roda diariamente às 2h.

## Stack

- Python 3.13 + `uv`
- Apache Airflow (CeleryExecutor, via Docker Compose)
- PostgreSQL (banco de destino)
- pandas, requests, psycopg2

## Estrutura

```
├── dags/
│   └── dag.py                  # DAG do Airflow
├── src/
│   ├── extract_data.py         # autenticação + extração via API Sankhya
│   ├── transform_data.py       # tratamento dos dados com pandas
│   └── load_data.py            # carga no PostgreSQL
├── sql/
│   └── create_table_vendas.sql # DDL da tabela de destino
├── config/
│   └── .env                    # credenciais (não versionado)
├── data/                       # arquivos intermediários (json/csv)
└── docker-compose.yaml         # Airflow local
```

## Configuração

Crie `config/.env` com:

```
BASE_URL=
X_TOKEN=
CLIENT_ID=
CLIENT_SECRET=

PG_HOST=
PG_PORT=
PG_DB=
PG_USER=
PG_PASSWORD=
```

## Como rodar

**Banco:**
```bash
psql -h localhost -U <usuario> -d <banco> -f sql/create_table_vendas.sql
```

**Manual, passo a passo:**
```bash
uv sync
uv run src/extract_data.py
uv run src/transform_data.py
uv run src/load_data.py
```

**Via Airflow:**
```bash
docker compose up
```
Acesse `localhost:8080` e dispare a DAG `sankhya_etl_pipeline`.
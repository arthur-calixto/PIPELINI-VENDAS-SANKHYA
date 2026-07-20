"""
Carga do CSV tratado (data/maiores_vendas_tratado.csv) na tabela `vendas` do Postgres.
Usa upsert por NUNOTA, então pode rodar de novo sem duplicar.

Rodar com: uv run src/load_data.py
"""
from __future__ import annotations

import os
import logging
from pathlib import Path

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv

#BASE_DIR = Path(__file__).resolve().parent.parent / 'config' / '.env' # Path(__file__).resolve().parent.parent
#load_dotenv (BASE_DIR) #(BASE_DIR / ".env")


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / "config" / ".env")

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

INPUT_PATH = BASE_DIR / "data" / "maiores_vendas_tratado.csv"

COLUNAS = [
    "nunota", "dtneg", "vlrnota", "codparc", "razao_social", "nome_cidade",
    "cod_uf", "codvend", "nome_vendedor", "cod_tipo_operacao",
    "desc_tipo_operacao", "qtd_itens", "ticket_medio_item",
]


def get_connection():
    return psycopg2.connect(
        host=os.environ["PG_HOST"],
        port=os.environ.get("PG_PORT", 5432),
        dbname=os.environ["PG_DB"],
        user=os.environ["PG_USER"],
        password=os.environ["PG_PASSWORD"],
    )


def carregar(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["dtneg"])
    logger.info("Lidos %d registros de %s", len(df), path)
    return df


def upsert(df: pd.DataFrame) -> int:
    df = df.where(pd.notnull(df), None)  # NaN -> None pro psycopg2 gravar NULL
    values = [tuple(row) for row in df[COLUNAS].itertuples(index=False)]

    sql = f"""
        INSERT INTO vendas ({", ".join(COLUNAS)})
        VALUES %s
        ON CONFLICT (nunota) DO UPDATE SET
            {", ".join(f"{c} = EXCLUDED.{c}" for c in COLUNAS if c != "nunota")}
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            execute_values(cur, sql, values)
        conn.commit()

    logger.info("✅ Carregados/atualizados %d registros na tabela vendas", len(values))
    return len(values)


def load_sankhya_data():
    """
    Lê o arquivo tratado e faz o upsert no PostgreSQL.
    """
    df = carregar(INPUT_PATH)
    return upsert(df)


def main():
    load_sankhya_data()


if __name__ == "__main__":
    main()
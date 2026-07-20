from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_PATH = BASE_DIR / "data" / "maiores_vendas.json"
OUTPUT_PATH = BASE_DIR / "data" / "maiores_vendas_tratado.csv"


def carregar(path: Path) -> pd.DataFrame:
    df = pd.read_json(path)
    logger.info("Carregado %d registros de %s", len(df), path)
    return df


def tratar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # DTNEG vem como "DDMMYYYY HH:MM:SS" sem separador -> datetime real
    df["DTNEG"] = pd.to_datetime(df["DTNEG"], format="%d%m%Y %H:%M:%S")

    # Tipos numéricos explícitos (a API às vezes manda int quando o valor é "redondo",
    # ex: 94340 em vez de 94340.00 -- garante consistência antes de ir pro Postgres)
    df["VLRNOTA"] = df["VLRNOTA"].astype(float)
    df["QTD_ITENS"] = df["QTD_ITENS"].fillna(0).astype(int)
    df["CODVEND"] = df["CODVEND"].astype(int)

    # Nome do vendedor: mantém "<SEM VENDEDOR>" como está -- é dado real, não nulo técnico
    df["NOME_VENDEDOR"] = df["NOME_VENDEDOR"].fillna("<SEM VENDEDOR>")

    # Padroniza texto (alguns parceiros vêm com espaços duplicados, ex: "CONSUMIDOR FINAL  DF")
    df["RAZAOSOCIAL"] = df["RAZAOSOCIAL"].str.strip().str.replace(r"\s+", " ", regex=True)
    df["NOMECID"] = df["NOMECID"].str.strip()

    # Métrica derivada útil pra análise
    df["TICKET_MEDIO_ITEM"] = (df["VLRNOTA"] / df["QTD_ITENS"].replace(0, pd.NA)).round(2)

    # Colunas em snake_case, já pensando no nome de tabela/coluna no Postgres
    df = df.rename(columns={
        "NUNOTA": "nunota",
        "DTNEG": "dtneg",
        "VLRNOTA": "vlrnota",
        "CODPARC": "codparc",
        "RAZAOSOCIAL": "razao_social",
        "NOMECID": "nome_cidade",
        "UF": "cod_uf",  # ainda é o código interno do Sankhya, não a sigla -- ver nota abaixo
        "CODVEND": "codvend",
        "NOME_VENDEDOR": "nome_vendedor",
        "CODTIPOPER": "cod_tipo_operacao",
        "DESCROPER": "desc_tipo_operacao",
        "QTD_ITENS": "qtd_itens",
        "TICKET_MEDIO_ITEM": "ticket_medio_item",
    })

    # Checagem de qualidade: NUNOTA deveria ser único (é a chave da nota)
    duplicados = df["nunota"].duplicated().sum()
    if duplicados:
        logger.warning("Encontrados %d NUNOTA duplicados -- investigar antes de carregar", duplicados)

    df = df.sort_values("vlrnota", ascending=False).reset_index(drop=True)
    return df


def transform_sankhya_data() -> pd.DataFrame:
    """
    Lê o JSON extraído, aplica as transformações e salva o CSV tratado.
    """
    df = carregar(INPUT_PATH)
    df_tratado = tratar(df)

    OUTPUT_PATH.parent.mkdir(exist_ok=True)
    df_tratado.to_csv(OUTPUT_PATH, index=False)

    logger.info(
        "✅ Dados tratados salvos em %s (%d linhas)",
        OUTPUT_PATH,
        len(df_tratado),
    )

    logger.info("Preview:\n%s", df_tratado.head(5).to_string())

    return df_tratado


def main():
    transform_sankhya_data()


if __name__ == "__main__":
    main()
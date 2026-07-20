from __future__ import annotations

import os
import time
import logging
import json

from pathlib import Path

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / "config" / ".env")


logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

BASE_URL = os.environ["BASE_URL"]
X_TOKEN = os.environ["X_TOKEN"]
CLIENT_ID = os.environ["CLIENT_ID"]
CLIENT_SECRET = os.environ["CLIENT_SECRET"]

_token_cache = {"access_token": None, "expires_at": 0}


def autenticar() -> str:
    """Retorna um access_token válido, reautenticando se necessário."""
    if _token_cache["access_token"] and time.time() < _token_cache["expires_at"]:
        return _token_cache["access_token"]

    logger.info("Autenticando na API Sankhya (%s)", BASE_URL)
    resp = requests.post(
        f"{BASE_URL}/authenticate",
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
            "X-Token": X_TOKEN,
        },
        data={
            "grant_type": "client_credentials",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        },
        timeout=30,
    )
    resp.raise_for_status()
    payload = resp.json()

    _token_cache["access_token"] = payload["access_token"]
    _token_cache["expires_at"] = time.time() + max(payload.get("expires_in", 300) - 15, 5)
    logger.info("Token obtido, válido por ~%ss", payload.get("expires_in"))

    return _token_cache["access_token"]


def executar_query(sql: str) -> list[dict]:
    """Executa SQL livre via DbExplorerSP.executeQuery e retorna lista de dicts."""
    token = autenticar()

    resp = requests.post(
        f"{BASE_URL}/gateway/v1/mge/service.sbr",
        params={"serviceName": "DbExplorerSP.executeQuery", "outputType": "json"},
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"serviceName": "DbExplorerSP.executeQuery", "requestBody": {"sql": sql}},
        timeout=30,
    )

    if resp.status_code == 401:
        logger.warning("Token expirado, renovando e tentando de novo")
        _token_cache["access_token"] = None
        return executar_query(sql)

    resp.raise_for_status()
    data = resp.json()

    if data.get("status") != "1":
        raise RuntimeError(f"Erro na query Sankhya: {data.get('statusMessage', data)}")

    body = data.get("responseBody", {})
    rows = body.get("rows", [])
    cols = [f["name"] for f in body.get("fieldsMetadata", [])]

    logger.info("Query retornou %d linhas em %s", len(rows), body.get("timeQuery", "?"))
    return [dict(zip(cols, row)) for row in rows]


def maiores_vendas(data_inicio: str, data_fim: str, top_n: int = 100) -> list[dict]:
    """
    Maiores vendas faturadas (TIPMOV=V, STATUSNOTA=L) num período, já enriquecidas com:
      - nome do vendedor (TGFVEN)
      - cidade/UF do cliente (TSICID)
      - descrição do tipo de operação (TGFOPE) — importante pra filtrar fora
        bonificação/devolução que também podem cair em TIPMOV='V' dependendo do cadastro
      - valor de desconto (VLRDESC)
      - quantidade total de itens da nota (subquery em TGFITE)
    Datas em 'YYYY-MM-DD'.
    """
    sql = f"""
   SELECT * FROM (
            SELECT
                CAB.NUNOTA,
                CAB.DTNEG,
                CAB.VLRNOTA,
                CAB.CODPARC,
                PAR.RAZAOSOCIAL,
                CID.NOMECID,
                CID.UF,
                CAB.CODVEND,
                VEND.APELIDO AS NOME_VENDEDOR,
                CAB.CODTIPOPER,
                OPE.DESCROPER,
                (SELECT SUM(ITE.QTDNEG)
                   FROM TGFITE ITE
                  WHERE ITE.NUNOTA = CAB.NUNOTA) AS QTD_ITENS
            FROM TGFCAB CAB
            INNER JOIN TGFPAR PAR ON PAR.CODPARC = CAB.CODPARC
            LEFT JOIN TSICID CID ON CID.CODCID = PAR.CODCID
            LEFT JOIN TGFVEN VEND ON VEND.CODVEND = CAB.CODVEND
            LEFT JOIN TGFTOP OPE ON OPE.CODTIPOPER = CAB.CODTIPOPER AND OPE.DHALTER = CAB.DHTIPOPER
            WHERE CAB.TIPMOV = 'V'
              AND CAB.STATUSNOTA = 'L'
             AND CAB.DTNEG BETWEEN TO_DATE('{data_inicio}', 'YYYY-MM-DD')
                AND TO_DATE('{data_fim}', 'YYYY-MM-DD')
            ORDER BY CAB.VLRNOTA DESC
        ) WHERE ROWNUM <= {top_n}
    """
    return executar_query(sql)


def salvar_json(dados: list[dict], nome_arquivo: str) -> None:
    output_dir = BASE_DIR / "data"
    output_dir.mkdir(exist_ok=True)

    arquivo = output_dir / nome_arquivo

    with open(arquivo, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=4, default=str)

    logger.info("✅ Arquivo salvo em: %s", arquivo)
    
    
def extract_sankhya_data(
    data_inicio: str = "2024-01-01",
    data_fim: str = "2026-12-31",
    top_n: int = 100,
) -> list[dict]:
    """
    Extrai os dados da API Sankhya e salva o resultado em JSON.
    """

    resultado = maiores_vendas(
        data_inicio=data_inicio,
        data_fim=data_fim,
        top_n=top_n,
    )

    salvar_json(resultado, "maiores_vendas.json")

    return resultado    


#if __name__ == "__main__":
#    resultado = maiores_vendas("2024-01-01", "2026-12-31", top_n=100)

#    salvar_json(resultado, "maiores_vendas.json")

    # for r in resultado:
    #     logger.info("NUNOTA=%s DTNEG=%s VLRNOTA=%s", r["NUNOTA"], r["DTNEG"], r["VLRNOTA"])
    
if __name__ == "__main__":
    extract_sankhya_data()
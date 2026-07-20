"""
Teste isolado #2: autentica e já dispara uma query simples via DbExplorerSP.
Rodar com: uv run src/test_query.py
"""
import json
import requests

BASE_URL = "https://api.sandbox.sankhya.com.br"
X_TOKEN = "a8c1003c-7640-41e1-aff2-5713fbbcaa55"
CLIENT_ID = "e251900c-ff79-4c2c-8de8-5252439a6111"
CLIENT_SECRET = "lj3H86rJP3sRQ7pBsQQ8uY9MychHLZbE"

# Maiores vendas faturadas num período. Ajuste as datas conforme o que existir no sandbox.
DATA_INICIO = "2024-01-01"
DATA_FIM = "2026-12-31"
TOP_N = 10

SQL_TESTE = f"""
    SELECT * FROM (
        SELECT
            CAB.NUNOTA,
            CAB.DTNEG,
            CAB.VLRNOTA,
            CAB.CODPARC,
            CAB.CODVEND
        FROM TGFCAB CAB
        WHERE CAB.TIPMOV = 'V'
          AND CAB.STATUSNOTA = 'L'
          AND CAB.DTNEG BETWEEN TO_DATE('{DATA_INICIO}', 'YYYY-MM-DD')
                             AND TO_DATE('{DATA_FIM}', 'YYYY-MM-DD')
        ORDER BY CAB.VLRNOTA DESC
    ) WHERE ROWNUM <= {TOP_N}
"""


def autenticar() -> str:
    url = f"{BASE_URL}/authenticate"
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Token": X_TOKEN,
    }
    data = {
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }
    resp = requests.post(url, headers=headers, data=data, timeout=30)
    resp.raise_for_status()
    return resp.json()["access_token"]


def consultar(token: str, sql: str):
    url = f"{BASE_URL}/gateway/v1/mge/service.sbr"
    params = {"serviceName": "DbExplorerSP.executeQuery", "outputType": "json"}
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    body = {
        "serviceName": "DbExplorerSP.executeQuery",
        "requestBody": {"sql": sql},
    }
    resp = requests.post(url, params=params, headers=headers, json=body, timeout=30)
    print(f"Status: {resp.status_code}")
    try:
        print("Body:", json.dumps(resp.json(), indent=2, ensure_ascii=False))
    except ValueError:
        print("Body (raw):", resp.text)


if __name__ == "__main__":
    print("Autenticando...")
    token = autenticar()
    print("Token obtido, consultando...\n")
    consultar(token, SQL_TESTE)
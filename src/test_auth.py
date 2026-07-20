"""
Teste isolado de autenticação — só isso, nada de query ainda.
Rodar com: uv run src/test_auth.py

Antes de rodar, defina as variáveis de ambiente (ou coloque num .env
e use `uv add python-dotenv` + load_dotenv() se preferir):

    export SANKHYA_BASE_URL="https://api.sandbox.sankhya.com.br"
    export SANKHYA_X_TOKEN="..."
    export SANKHYA_CLIENT_ID="..."
    export SANKHYA_CLIENT_SECRET="..."
"""
import os
import json
import requests

#BASE_URL = os.environ.get("SANKHYA_BASE_URL", "https://api.sandbox.sankhya.com.br")
#X_TOKEN = os.environ["a8c1003c-7640-41e1-aff2-5713fbbcaa55"]
#CLIENT_ID = os.environ["e251900c-ff79-4c2c-8de8-5252439a6111"]
#CLIENT_SECRET = os.environ["lj3H86rJP3sRQ7pBsQQ8uY9MychHLZbE"]

BASE_URL = "https://api.sandbox.sankhya.com.br"
X_TOKEN = "a8c1003c-7640-41e1-aff2-5713fbbcaa55"
CLIENT_ID = "e251900c-ff79-4c2c-8de8-5252439a6111"
CLIENT_SECRET = "lj3H86rJP3sRQ7pBsQQ8uY9MychHLZbE"


def main():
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

    print(f"Status: {resp.status_code}")
    print("Headers de resposta:", dict(resp.headers))
    try:
        print("Body:", json.dumps(resp.json(), indent=2, ensure_ascii=False))
    except ValueError:
        print("Body (raw):", resp.text)


if __name__ == "__main__":
    main()
"""DCA Anexo I-E (despesa por função) de cada município × ano → bronze/siconfi/{ano}/{cod}.json.

Retomável: arquivo já baixado é pulado. Rode de novo após uma falha.
"""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode

import httpx

from collectors.common import ANOS, BRONZE, salvar

API = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca"
TENTATIVAS = 8  # até ~2 min de espera somando os intervalos


def url_dca(cod_ibge: str, ano: int) -> str:
    return f"{API}?" + urlencode({"an_exercicio": ano, "no_anexo": "DCA-Anexo I-E", "id_ente": cod_ibge})


def baixar(http: httpx.Client, cod_ibge: str, ano: int) -> str:
    destino = BRONZE / "siconfi" / str(ano) / f"{cod_ibge}.json"
    if destino.exists():
        return "pulado"
    url = url_dca(cod_ibge, ano)
    for tentativa in range(TENTATIVAS):
        try:
            r = http.get(url)
            if r.status_code == 429 or r.status_code >= 500:
                raise httpx.HTTPStatusError(f"HTTP {r.status_code} em {url}", request=r.request, response=r)
            r.raise_for_status()
            payload = r.json()
            if payload.get("hasMore"):
                raise RuntimeError(f"paginação não tratada: {url}")
            salvar(destino, url, payload)
            return "ok" if payload["items"] else "vazio"
        except (httpx.TransportError, httpx.HTTPStatusError):
            if tentativa == TENTATIVAS - 1:
                raise
            print(f"siconfi: tentativa {tentativa + 1} falhou ({cod_ibge}/{ano}), aguardando", flush=True)
            time.sleep(min(2 ** tentativa, 60))
    raise AssertionError("inalcançável")


def main() -> None:
    municipios = json.loads((BRONZE / "ibge" / "municipios.json").read_text())["payload"]
    tarefas = [(str(m["id"]), ano) for ano in ANOS for m in municipios]
    contagem: dict[str, int] = {}
    # ponytail: 4 conexões em paralelo; a API do Tesouro limita requisições, não aumente sem medir.
    with httpx.Client(timeout=60) as http, ThreadPoolExecutor(4) as pool:
        for status in pool.map(lambda t: baixar(http, *t), tarefas):
            contagem[status] = contagem.get(status, 0) + 1
    print(f"siconfi: {len(tarefas)} consultas {contagem}")


if __name__ == "__main__":
    main()

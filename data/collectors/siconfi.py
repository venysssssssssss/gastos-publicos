"""DCA Anexo I-E (despesa por função) de cada município × ano → bronze/siconfi/{ano}/{cod}.json.

Retomável: arquivo já baixado é pulado. Rode de novo após uma falha.
"""
import json
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode

import httpx

from collectors.common import ANOS, BRONZE, get_json, salvar

API = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca"
# ponytail: ritmo fixo de 2 req/s medido na mão (3,5 req/s já leva 429 em ~1 min). A API não manda Retry-After.
INTERVALO = 0.5


def url_dca(cod_ibge: str, ano: int) -> str:
    return f"{API}?" + urlencode({"an_exercicio": ano, "no_anexo": "DCA-Anexo I-E", "id_ente": cod_ibge})


def baixar(http: httpx.Client, cod_ibge: str, ano: int) -> str:
    destino = BRONZE / "siconfi" / str(ano) / f"{cod_ibge}.json"
    if destino.exists():
        return "pulado"
    url = url_dca(cod_ibge, ano)
    payload = get_json(http, url, f"siconfi {cod_ibge}/{ano}", INTERVALO)
    if payload.get("hasMore"):
        raise RuntimeError(f"paginação não tratada: {url}")
    salvar(destino, url, payload)
    return "ok" if payload["items"] else "vazio"


def main() -> None:
    municipios = json.loads((BRONZE / "ibge" / "municipios.json").read_text())["payload"]
    tarefas = [(str(m["id"]), ano) for ano in ANOS for m in municipios]
    contagem: dict[str, int] = {}
    with httpx.Client(timeout=60) as http, ThreadPoolExecutor(4) as pool:
        for status in pool.map(lambda t: baixar(http, *t), tarefas):
            contagem[status] = contagem.get(status, 0) + 1
    print(f"siconfi: {len(tarefas)} consultas {contagem}")


if __name__ == "__main__":
    main()

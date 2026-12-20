"""Obrasgov.br (API pública do MGI): projetos de investimento e geometrias da UF → bronze/obrasgov/.

A API devolve no máximo 100 itens por página. Retomável: página já baixada é pulada.
"""
from concurrent.futures import ThreadPoolExecutor

import httpx

from collectors.common import BRONZE, UF_SIGLA, get_json, salvar

API = "https://api-publica.obrasgov.gestao.gov.br/obras"
POR_PAGINA = 100
# endpoint → filtro de UF
ENDPOINTS = {"projeto-investimento": "uf_principal", "geometria": "sg_uf"}


def url(endpoint: str, pagina: int) -> str:
    return f"{API}/{endpoint}?{ENDPOINTS[endpoint]}={UF_SIGLA}&pagina={pagina}&tamanho_da_pagina={POR_PAGINA}"


def baixar(http: httpx.Client, endpoint: str, pagina: int) -> str:
    destino = BRONZE / "obrasgov" / endpoint / f"{pagina:05d}.json"
    if destino.exists():
        return "pulado"
    u = url(endpoint, pagina)
    salvar(destino, u, get_json(http, u, f"obrasgov {endpoint} p{pagina}"))
    return "ok"


def main() -> None:
    with httpx.Client(timeout=120, headers={"User-Agent": "Mozilla/5.0"}) as http:
        for endpoint in ENDPOINTS:
            total = get_json(http, url(endpoint, 1))["total_pages"]
            with ThreadPoolExecutor(4) as pool:
                status = list(pool.map(lambda p: baixar(http, endpoint, p), range(1, total + 1)))
            print(f"obrasgov: {endpoint} {total} páginas "
                  f"{ {s: status.count(s) for s in set(status)} }", flush=True)


if __name__ == "__main__":
    main()

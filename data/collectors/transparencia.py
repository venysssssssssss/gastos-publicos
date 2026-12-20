"""Portal da Transparência (CGU): downloads em ZIP de transferências (mensal), emendas e convênios → bronze.

Os arquivos de download não precisam de chave. Ficam como vieram (ZIP com CSV Latin-1 `;`);
o normalizador Rust (data/normalizer) converte para Parquet.
"""
import re
import time
from pathlib import Path

import httpx

from collectors.common import ANOS, BRONZE

PORTAL = "https://portaldatransparencia.gov.br/download-de-dados"
DESTINO = BRONZE / "transparencia"
TENTATIVAS = 5


def baixar(http: httpx.Client, url: str, destino: Path) -> str:
    """Baixa com streaming e escrita atômica. Arquivo já presente é pulado (retomável)."""
    if destino.exists():
        return "pulado"
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".tmp")
    for tentativa in range(TENTATIVAS):
        try:
            with http.stream("GET", url) as r:
                r.raise_for_status()
                with tmp.open("wb") as f:
                    for bloco in r.iter_bytes(1 << 20):
                        f.write(bloco)
            tmp.replace(destino)
            return "ok"
        except (httpx.TransportError, httpx.HTTPStatusError) as e:
            if tentativa == TENTATIVAS - 1:
                raise RuntimeError(f"falha ao baixar {url}: {e}") from e
            time.sleep(min(2 ** tentativa, 60))
    raise AssertionError("inalcançável")


def ultima_data_convenios(http: httpx.Client) -> str:
    """Convênios só existem como retrato diário; a página lista as datas disponíveis."""
    html = http.get(f"{PORTAL}/convenios").text
    datas = re.findall(r'"ano"\s*:\s*"(\d{4})",\s*"mes"\s*:\s*"(\d{2})",\s*"dia"\s*:\s*"(\d{2})"', html)
    if not datas:
        raise RuntimeError("página de convênios mudou: nenhuma data encontrada")
    return "".join(max(datas))


def main() -> None:
    contagem: dict[str, int] = {}
    with httpx.Client(timeout=300, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as http:
        arquivos = [(f"{PORTAL}/transferencias/{ano}{mes:02d}", DESTINO / "transferencias" / f"{ano}{mes:02d}.zip")
                    for ano in ANOS for mes in range(1, 13)]
        arquivos.append((f"{PORTAL}/emendas-parlamentares/UNICO", DESTINO / "emendas" / "emendas.zip"))
        data = ultima_data_convenios(http)
        arquivos.append((f"{PORTAL}/convenios/{data}", DESTINO / "convenios" / f"{data}.zip"))
        for url, destino in arquivos:
            status = baixar(http, url, destino)
            contagem[status] = contagem.get(status, 0) + 1
            print(f"transparencia: {destino.relative_to(BRONZE)} {status}", flush=True)
    print(f"transparencia: {contagem}")


if __name__ == "__main__":
    main()

"""Configuração, HTTP com retry e gravação no bronze, compartilhados pelos coletores."""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).resolve().parent.parent))
BRONZE = DATA_DIR / "bronze"
UF_CODIGO = os.environ.get("UF_CODIGO", "29")  # 29 = Bahia
UF_SIGLA = os.environ.get("UF_SIGLA", "BA")
UF_NOME = os.environ.get("UF_NOME", "BAHIA")
ANOS = [int(a) for a in os.environ.get("ANOS", "2023,2024,2025").split(",")]
TENTATIVAS = 8  # até ~2 min de espera somando os intervalos


def get_json(http: httpx.Client, url: str, contexto: str = ""):
    """GET com backoff exponencial em 429, 5xx e falha de rede. Outros erros sobem na hora."""
    for tentativa in range(TENTATIVAS):
        try:
            r = http.get(url)
            if r.status_code == 429 or r.status_code >= 500:
                raise httpx.HTTPStatusError(f"HTTP {r.status_code} em {url}", request=r.request, response=r)
            r.raise_for_status()
            return r.json()
        except (httpx.TransportError, httpx.HTTPStatusError) as e:
            transitorio = not isinstance(e, httpx.HTTPStatusError) or e.response.status_code in (429,) \
                or e.response.status_code >= 500
            if not transitorio or tentativa == TENTATIVAS - 1:
                raise
            print(f"{contexto or url}: tentativa {tentativa + 1} falhou, aguardando", flush=True)
            time.sleep(min(2 ** tentativa, 60))
    raise AssertionError("inalcançável")


def salvar(caminho: Path, url: str, payload) -> None:
    """Grava o dado bruto como veio, com URL e data da coleta. Escrita atômica."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_suffix(".tmp")
    tmp.write_text(json.dumps({
        "url": url,
        "coletado_em": datetime.now(timezone.utc).isoformat(),
        "payload": payload,
    }, ensure_ascii=False))
    tmp.replace(caminho)

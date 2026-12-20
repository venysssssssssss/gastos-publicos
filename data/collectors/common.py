"""Configuração, HTTP com retry e gravação no bronze, compartilhados pelos coletores."""
import json
import os
import threading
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
TENTATIVAS = 10  # até ~6 min de espera somando os intervalos

_ritmo = threading.Lock()
_proxima = [0.0]


def _aguardar_vez(intervalo: float) -> None:
    """Espaça as requisições (todas as threads juntas) em pelo menos `intervalo` segundos."""
    with _ritmo:
        agora = time.monotonic()
        espera = _proxima[0] - agora
        _proxima[0] = max(agora, _proxima[0]) + intervalo
    if espera > 0:
        time.sleep(espera)


def get_json(http: httpx.Client, url: str, contexto: str = "", intervalo: float = 0.0):
    """GET com ritmo mínimo entre requisições e backoff exponencial em 429, 5xx e falha de rede.

    Respeita Retry-After quando a API manda. Outros erros sobem na hora.
    """
    for tentativa in range(TENTATIVAS):
        espera = min(2 ** tentativa, 120)
        try:
            _aguardar_vez(intervalo)
            r = http.get(url)
            if r.status_code == 429 and r.headers.get("Retry-After", "").isdigit():
                espera = int(r.headers["Retry-After"])
            if r.status_code == 429 or r.status_code >= 500:
                raise httpx.HTTPStatusError(f"HTTP {r.status_code} em {url}", request=r.request, response=r)
            r.raise_for_status()
            return r.json()
        except (httpx.TransportError, httpx.HTTPStatusError) as e:
            transitorio = not isinstance(e, httpx.HTTPStatusError) or e.response.status_code == 429 \
                or e.response.status_code >= 500
            if not transitorio or tentativa == TENTATIVAS - 1:
                raise
            print(f"{contexto or url}: tentativa {tentativa + 1} falhou, aguardando {espera}s", flush=True)
            time.sleep(espera)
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

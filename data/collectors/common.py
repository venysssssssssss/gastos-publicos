"""Configuração e gravação no bronze, compartilhadas pelos coletores."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).resolve().parent.parent))
BRONZE = DATA_DIR / "bronze"
UF_CODIGO = os.environ.get("UF_CODIGO", "29")  # 29 = Bahia
ANOS = [int(a) for a in os.environ.get("ANOS", "2023,2024,2025").split(",")]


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

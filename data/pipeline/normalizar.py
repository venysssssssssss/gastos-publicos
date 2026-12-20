"""Passa os CSVs (dentro dos ZIPs do Portal da Transparência) pelo normalizador Rust → Parquet.

Saída em bronze/transparencia/parquet/. Pula Parquet mais novo que o ZIP de origem.
"""
import shutil
import subprocess
import zipfile
from pathlib import Path

from collectors.common import BRONZE

NORMALIZER = Path(__file__).resolve().parent.parent / "normalizer" / "target" / "release" / "normalizer"
ORIGEM = BRONZE / "transparencia"
SAIDA = ORIGEM / "parquet"

# (padrão do ZIP, nome do CSV dentro do ZIP ou None para o único CSV, pasta de saída)
ARQUIVOS = [
    ("transferencias/*.zip", None, "transferencias"),
    ("emendas/emendas.zip", "EmendasParlamentares.csv", "emendas"),
]


def normalizar(zip_path: Path, membro: str | None, destino: Path) -> str:
    if destino.exists() and destino.stat().st_mtime >= zip_path.stat().st_mtime:
        return "pulado"
    destino.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        nome = membro or next(n for n in z.namelist() if n.lower().endswith(".csv"))
        with z.open(nome) as csv:
            proc = subprocess.Popen([NORMALIZER, "-", destino], stdin=subprocess.PIPE)
            shutil.copyfileobj(csv, proc.stdin, 1 << 20)
            proc.stdin.close()
            if proc.wait() != 0:
                raise RuntimeError(f"normalizer falhou em {zip_path}:{nome}")
    return "ok"


def main() -> None:
    if not NORMALIZER.exists():
        raise SystemExit(f"{NORMALIZER} não existe: rode `cargo build --release` em data/normalizer")
    for padrao, membro, pasta in ARQUIVOS:
        for zip_path in sorted(ORIGEM.glob(padrao)):
            destino = SAIDA / pasta / f"{zip_path.stem}.parquet"
            print(f"normalizar: {zip_path.relative_to(BRONZE)} {normalizar(zip_path, membro, destino)}", flush=True)


if __name__ == "__main__":
    main()

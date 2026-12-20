"""Benchmark Rust × Polars × pandas no mesmo CSV do Portal da Transparência (#21).

Mede tempo de parede e pico de memória (RSS) de cada processo, 3 execuções, mediana do tempo.
Imprime a tabela em Markdown para docs/benchmark.md.
"""
import os
import platform
import statistics
import sys
import tempfile
import time
import zipfile
from pathlib import Path

from collectors.common import BRONZE
from pipeline.normalizar import NORMALIZER

AQUI = Path(__file__).parent
RODADAS = 3


def medir(cmd: list) -> tuple[float, float]:
    """(segundos, pico de RSS em MB) de um processo filho."""
    inicio = time.perf_counter()
    pid = os.spawnvp(os.P_NOWAIT, str(cmd[0]), [str(c) for c in cmd])
    _, status, uso = os.wait4(pid, 0)
    if status != 0:
        raise RuntimeError(f"{cmd} falhou ({status})")
    return time.perf_counter() - inicio, uso.ru_maxrss / 1024


def main() -> None:
    zip_path = sorted((BRONZE / "transparencia" / "transferencias").glob("*.zip"))[-1]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        with zipfile.ZipFile(zip_path) as z:
            nome = z.namelist()[0]
            z.extract(nome, tmp)
        csv = tmp / nome
        tamanho = csv.stat().st_size / 1e6
        linhas = sum(1 for _ in csv.open("rb")) - 1
        casos = {
            "Rust (normalizer)": [NORMALIZER, csv, tmp / "rust.parquet"],
            "Python + Polars": [sys.executable, AQUI / "python_polars.py", csv, tmp / "polars.parquet"],
            "Python + pandas": [sys.executable, AQUI / "python_pandas.py", csv, tmp / "pandas.parquet"],
        }
        print(f"Arquivo: `{nome}` ({tamanho:.0f} MB, {linhas:,} linhas). "
              f"Máquina: {platform.processor() or platform.machine()}, {os.cpu_count()} CPUs, "
              f"{platform.system()} {platform.release()}.\n")
        print("| Implementação | Tempo (mediana de 3) | Pico de memória |")
        print("|---|---:|---:|")
        for nome_caso, cmd in casos.items():
            medidas = [medir(cmd) for _ in range(RODADAS)]
            t = statistics.median(m[0] for m in medidas)
            mem = max(m[1] for m in medidas)
            print(f"| {nome_caso} | {t:.1f} s | {mem:.0f} MB |", flush=True)


if __name__ == "__main__":
    main()

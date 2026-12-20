# Benchmark: Rust × Python no mesmo CSV (#21)

## Resultado

Arquivo: `202512_Transferencias.csv` do Portal da Transparência (174 MB, 230.734 linhas, Latin-1, separador `;`). Máquina: x86_64, 16 CPUs, Linux 6.18 (WSL2). Medido em 2026-12-20.

| Implementação | Tempo (mediana de 3) | Pico de memória |
|---|---:|---:|
| Rust (`data/normalizer`) | 1,6 s | 107 MB |
| Python + Polars | 2,1 s | 552 MB |
| Python + pandas | 6,0 s | 499 MB |

## Como ler

- O Rust e o Polars ficam próximos no tempo. O Polars lê o CSV em várias threads, e o normalizador usa uma só, em streaming.
- A diferença grande está na memória. O normalizador processa lotes de 64 mil linhas e não carrega o arquivo inteiro, então usa cerca de 5 vezes menos memória que o Python. Com os arquivos anuais (vários GB), é isso que decide entre rodar numa VM pequena ou não rodar.
- O pandas é o mais lento porque converte os valores linha a linha para `Decimal`, a única forma de não perder centavos com `float`.

## Metodologia

- As três implementações fazem a mesma tarefa: ler Latin-1 com `;`, converter as colunas com "VALOR" no nome de `1.234,56` para decimal com 2 casas e gravar Parquet. O código está em `data/benchmark/`.
- Cada implementação roda como processo separado, 3 vezes. O tempo é a mediana do tempo de parede. A memória é o maior pico de RSS (`wait4`).
- O CSV é extraído do ZIP antes da medição, então a descompressão fica fora da conta.
- Para reproduzir, rode `cd data && make benchmark`. É preciso ter coletado as transferências antes (`make coletar`).

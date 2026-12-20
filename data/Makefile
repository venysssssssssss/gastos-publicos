# Pipeline de dados. Variáveis vêm do ../.env; se ele não existir, o make gera a partir do
# ../.env.example com senhas aleatórias e relê (include + regra = GNU make reinicia sozinho).
-include ../.env
export

PY = uv run python -m
NORMALIZER = normalizer/target/release/normalizer

.PHONY: tudo coletar normalizar transformar carregar pipeline test e2e db benchmark

# Do zero, sem intervenção: .env, banco + migrações, coleta, normalização, transformação, carga e checagens.
tudo: ../.env e2e

../.env:
	uv run python -c "import secrets,pathlib; t=pathlib.Path('../.env.example').read_text(); \
	pathlib.Path('../.env').write_text(t.replace('=trocar', '=' + secrets.token_hex(12), 1).replace('=trocar', '=' + secrets.token_hex(12), 1))"
	@echo ".env criado com senhas aleatórias (o make relê o arquivo sozinho)."

coletar:
	$(PY) collectors.ibge
	$(PY) collectors.siconfi
	$(PY) collectors.transparencia
	$(PY) collectors.obrasgov

$(NORMALIZER): $(wildcard normalizer/src/*.rs) normalizer/Cargo.toml
	cd normalizer && cargo build --release

normalizar: $(NORMALIZER)
	$(PY) pipeline.normalizar

transformar:
	$(PY) pipeline.transform

carregar:
	$(PY) pipeline.load

pipeline: coletar normalizar transformar carregar

test: $(NORMALIZER)
	uv run pytest
	cd normalizer && cargo test --release

db:
	cd .. && docker compose up -d --wait postgres && docker compose run --rm flyway

e2e: db pipeline
	$(PY) tests.e2e_check

# Rust × Python no mesmo CSV (docs/benchmark.md). Usa um mês de transferências já coletado.
benchmark: $(NORMALIZER)
	uv run --group bench python -m benchmark.rodar

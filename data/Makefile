# Pipeline de dados. Variáveis do ../.env (copie de ../.env.example).
-include ../.env
export

PY = uv run python -m

.PHONY: coletar transformar carregar pipeline test e2e db

coletar:
	$(PY) collectors.ibge
	$(PY) collectors.siconfi

transformar:
	$(PY) pipeline.transform

carregar:
	$(PY) pipeline.load

pipeline: coletar transformar carregar

test:
	uv run pytest

db:
	cd .. && docker compose up -d --wait postgres && docker compose run --rm flyway

# Ponta a ponta com dados reais: banco + migração + coleta + carga + checagens.
e2e: db pipeline
	$(PY) tests.e2e_check

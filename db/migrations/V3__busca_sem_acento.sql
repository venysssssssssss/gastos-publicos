-- #15: busca de município por nome ignorando acento e caixa ("vitoria" → Vitória da Conquista).
-- O app consulta com unaccent(lower(nome)) LIKE unaccent(lower(:texto)), sempre parametrizado.
CREATE EXTENSION IF NOT EXISTS unaccent;

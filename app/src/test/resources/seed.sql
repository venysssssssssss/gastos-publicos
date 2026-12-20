-- Amostra real do gold (Siconfi + IBGE, carga de 2026-12-20). Roda depois das migrações de db/migrations.
INSERT INTO gold.municipio (cod_ibge, nome, uf, populacao, ano_pop, porte) VALUES
('2910800','Feira de Santana','BA',660806,2025,'Mais de 500 mil'),
('2927408','Salvador','BA',2564204,2025,'Mais de 500 mil'),
('2933307','Vitória da Conquista','BA',396613,2025,'100 a 500 mil');

INSERT INTO gold.gasto_area_ano (cod_ibge, ano, area, valor_pago, por_habitante, media_estado_ph, media_porte_ph, fonte_url) VALUES
('2910800',2024,'Educação',582629084.45,885.52,1806.90,954.79,'https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio=2024&no_anexo=DCA-Anexo+I-E&id_ente=2910800'),
('2910800',2024,'Saúde',606012923.79,921.07,1170.64,1074.64,'https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio=2024&no_anexo=DCA-Anexo+I-E&id_ente=2910800'),
('2910800',2025,'Educação',578715599.71,875.77,1999.50,931.03,'https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio=2025&no_anexo=DCA-Anexo+I-E&id_ente=2910800'),
('2910800',2025,'Saúde',645164849.94,976.33,1202.72,1090.51,'https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio=2025&no_anexo=DCA-Anexo+I-E&id_ente=2910800'),
('2927408',2025,'Educação',2423876006.90,945.27,1999.50,931.03,'https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio=2025&no_anexo=DCA-Anexo+I-E&id_ente=2927408'),
('2927408',2025,'Saúde',2871734595.06,1119.93,1202.72,1090.51,'https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio=2025&no_anexo=DCA-Anexo+I-E&id_ente=2927408'),
('2927408',2025,'Urbanismo',1954915770.05,762.39,546.45,691.35,'https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio=2025&no_anexo=DCA-Anexo+I-E&id_ente=2927408');

INSERT INTO gold.resumo_municipio_ano (cod_ibge, ano, populacao, total_pago, total_por_habitante, top_areas, fonte_url) VALUES
('2927408',2025,2564204,11365151066.32,4432.23,'{Saúde,Educação,Urbanismo}','https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio=2025&no_anexo=DCA-Anexo+I-E&id_ente=2927408');

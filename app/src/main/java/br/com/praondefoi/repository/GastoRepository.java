package br.com.praondefoi.repository;

import java.math.BigDecimal;
import java.util.List;
import java.util.Optional;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

/** Gastos e resumo do schema gold, preenchidos pelo pipeline de dados (Siconfi + IBGE). */
@Repository
public class GastoRepository {

    public record GastoArea(String area, BigDecimal valorPago, BigDecimal porHabitante,
                            BigDecimal mediaEstadoPorHabitante, BigDecimal mediaPortePorHabitante,
                            String fonteUrl) {}

    public record Resumo(int ano, Integer populacao, BigDecimal totalPago, BigDecimal totalPorHabitante,
                         List<String> maioresAreas, String fonteUrl) {}

    private final JdbcClient jdbc;

    public GastoRepository(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    public List<GastoArea> gastosPorArea(String codIbge, int ano) {
        return jdbc.sql("""
                        SELECT area, valor_pago, por_habitante, media_estado_ph AS media_estado_por_habitante,
                               media_porte_ph AS media_porte_por_habitante, fonte_url
                        FROM gold.gasto_area_ano
                        WHERE cod_ibge = :codIbge AND ano = :ano
                        ORDER BY valor_pago DESC""")
                .param("codIbge", codIbge).param("ano", ano)
                .query(GastoArea.class).list();
    }

    public Optional<Resumo> resumo(String codIbge, int ano) {
        return jdbc.sql("""
                        SELECT ano, populacao, total_pago, total_por_habitante, top_areas, fonte_url
                        FROM gold.resumo_municipio_ano
                        WHERE cod_ibge = :codIbge AND ano = :ano""")
                .param("codIbge", codIbge).param("ano", ano)
                .query((rs, i) -> new Resumo(rs.getInt("ano"), (Integer) rs.getObject("populacao"),
                        rs.getBigDecimal("total_pago"), rs.getBigDecimal("total_por_habitante"),
                        List.of((String[]) rs.getArray("top_areas").getArray()), rs.getString("fonte_url")))
                .optional();
    }
}

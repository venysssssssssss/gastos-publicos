package br.com.praondefoi.tools;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.text.Normalizer;
import java.util.List;
import java.util.Locale;

import org.springframework.ai.tool.annotation.Tool;
import org.springframework.stereotype.Component;

@Component
public class GastoTools {

    public static final int ANO = 2025;
    public static final String FONTE = "Base demonstrativa fictícia do Pra Onde Foi?";

    public record Municipio(String codIbge, String nome, String uf) {}
    public record Gasto(String area, BigDecimal valorTotal, BigDecimal porHabitante) {}
    public record Resultado(Municipio municipio, int ano, String fonte, boolean ficticio,
                            List<Gasto> gastos, String mensagem) {}

    private record Exemplo(Municipio municipio, int populacao, long saude, long educacao) {}

    private final List<Exemplo> exemplos = List.of(
            new Exemplo(new Municipio("2910800", "Feira de Santana", "BA"), 600_000, 540_000_000, 720_000_000),
            new Exemplo(new Municipio("2927408", "Salvador", "BA"), 2_500_000, 2_750_000_000L, 3_250_000_000L),
            new Exemplo(new Municipio("2933307", "Vitória da Conquista", "BA"), 350_000, 315_000_000, 420_000_000)
    );

    public List<Municipio> municipios() {
        return exemplos.stream().map(Exemplo::municipio).toList();
    }

    @Tool(description = "Busca municípios da Bahia disponíveis na base fictícia pelo nome ou código IBGE. Lista vazia significa que não há dados.")
    public List<Municipio> buscaMunicipio(String texto) {
        if (texto == null || texto.isBlank()) {
            return List.of();
        }
        String busca = normalizar(texto);
        return municipios().stream()
                .filter(m -> normalizar(m.nome()).contains(busca) || m.codIbge().equals(busca))
                .toList();
    }

    @Tool(description = "Consulta valores fictícios em reais de saúde e educação, totais e por habitante, pelo código IBGE e ano. Retorna a fonte e informa quando não há dados.")
    public Resultado gastosPorArea(String codIbge, int ano) {
        Exemplo exemplo = exemplos.stream()
                .filter(e -> e.municipio().codIbge().equals(codIbge))
                .findFirst().orElse(null);
        if (exemplo == null || ano != ANO) {
            return new Resultado(exemplo == null ? null : exemplo.municipio(), ano, FONTE,
                    true, List.of(), "Dados indisponíveis para esse município e ano.");
        }
        return new Resultado(exemplo.municipio(), ano, FONTE, true, List.of(
                gasto("Saúde", exemplo.saude(), exemplo.populacao()),
                gasto("Educação", exemplo.educacao(), exemplo.populacao())), "Dados fictícios.");
    }

    private Gasto gasto(String area, long total, int populacao) {
        BigDecimal valor = BigDecimal.valueOf(total).setScale(2);
        return new Gasto(area, valor, valor.divide(BigDecimal.valueOf(populacao), 2, RoundingMode.HALF_UP));
    }

    private String normalizar(String texto) {
        return Normalizer.normalize(texto.strip(), Normalizer.Form.NFD)
                .replaceAll("\\p{M}", "").toLowerCase(Locale.ROOT);
    }
}

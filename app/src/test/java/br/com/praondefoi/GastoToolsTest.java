package br.com.praondefoi;

import br.com.praondefoi.tools.GastoTools;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class GastoToolsTest {

    private final GastoTools tools = new GastoTools();

    @Test
    void buscaNomeSemAcentosECodigo() {
        assertThat(tools.buscaMunicipio(" vitoria ")).extracting(GastoTools.Municipio::codIbge)
                .containsExactly("2933307");
        assertThat(tools.buscaMunicipio("2910800")).extracting(GastoTools.Municipio::nome)
                .containsExactly("Feira de Santana");
        assertThat(tools.buscaMunicipio("Recife")).isEmpty();
        assertThat(tools.buscaMunicipio(" ")).isEmpty();
    }

    @Test
    void calculaGastosPorHabitanteEIdentificaDadosFicticios() {
        var resultado = tools.gastosPorArea("2927408", 2025);
        assertThat(resultado.ficticio()).isTrue();
        assertThat(resultado.fonte()).contains("fictícia");
        assertThat(resultado.gastos()).hasSize(2);
        assertThat(resultado.gastos().getFirst().valorTotal()).isEqualByComparingTo("2750000000.00");
        assertThat(resultado.gastos().getFirst().porHabitante()).isEqualByComparingTo("1100.00");
        assertThat(resultado.gastos().getLast().porHabitante()).isEqualByComparingTo("1300.00");
    }

    @Test
    void dadosInexistentes() {
        assertThat(tools.gastosPorArea("0000000", 2025).gastos()).isEmpty();
        assertThat(tools.gastosPorArea("2927408", 2024).mensagem()).contains("indisponíveis");
    }
}

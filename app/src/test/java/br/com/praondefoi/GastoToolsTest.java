package br.com.praondefoi;

import br.com.praondefoi.repository.MunicipioRepository.Municipio;
import br.com.praondefoi.tools.GastoTools;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.NONE)
@Import(BancoDeTeste.class)
class GastoToolsTest {

    @Autowired
    GastoTools tools;

    @Test
    void buscaNomeSemAcentoTrechoECodigo() {
        assertThat(tools.buscaMunicipio(" vitoria ")).extracting(Municipio::codIbge).containsExactly("2933307");
        assertThat(tools.buscaMunicipio("FEIRA")).extracting(Municipio::nome).containsExactly("Feira de Santana");
        assertThat(tools.buscaMunicipio("2910800")).extracting(Municipio::nome).containsExactly("Feira de Santana");
        assertThat(tools.buscaMunicipio("Recife")).isEmpty();
        assertThat(tools.buscaMunicipio(" ")).isEmpty();
    }

    @Test
    void textoDoUsuarioNuncaViraSql() {
        assertThat(tools.buscaMunicipio("' OR 1=1 --")).isEmpty();
        assertThat(tools.buscaMunicipio("%")).isEmpty();
        assertThat(tools.buscaMunicipio("_")).isEmpty();
        assertThat(tools.gastosPorArea("2927408' OR '1'='1", 2025).gastos()).isEmpty();
    }

    @Test
    void gastosPorAreaComPerCapitaMediasEFonte() {
        var resultado = tools.gastosPorArea("2927408", 2025);
        assertThat(resultado.gastos()).extracting("area").containsExactly("Saúde", "Educação", "Urbanismo");
        var saude = resultado.gastos().getFirst();
        assertThat(saude.valorPago()).isEqualByComparingTo("2871734595.06");
        assertThat(saude.porHabitante()).isEqualByComparingTo("1119.93");
        assertThat(saude.mediaEstadoPorHabitante()).isEqualByComparingTo("1202.72");
        assertThat(saude.mediaPortePorHabitante()).isEqualByComparingTo("1090.51");
        assertThat(saude.fonteUrl()).contains("apidatalake.tesouro.gov.br", "an_exercicio=2025", "id_ente=2927408");
    }

    @Test
    void resumoComAsTresMaioresAreas() {
        var resumo = tools.resumoMunicipio("2927408", 2025).resumo();
        assertThat(resumo.totalPago()).isEqualByComparingTo("11365151066.32");
        assertThat(resumo.totalPorHabitante()).isEqualByComparingTo("4432.23");
        assertThat(resumo.maioresAreas()).containsExactly("Saúde", "Educação", "Urbanismo");
        assertThat(resumo.fonteUrl()).contains("id_ente=2927408");
    }

    @Test
    void dadosInexistentes() {
        assertThat(tools.gastosPorArea("0000000", 2025).gastos()).isEmpty();
        assertThat(tools.gastosPorArea("2927408", 2023).mensagem()).contains("indisponíveis");
        assertThat(tools.resumoMunicipio("2910800", 2025).resumo()).isNull();
        assertThat(tools.resumoMunicipio("2910800", 2025).mensagem()).contains("indisponíveis");
    }

    @Test
    void listaMunicipiosEmOrdemAlfabetica() {
        assertThat(tools.municipios()).extracting(Municipio::nome)
                .containsExactly("Feira de Santana", "Salvador", "Vitória da Conquista");
    }
}

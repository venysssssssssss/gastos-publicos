package br.com.praondefoi.tools;

import java.util.List;

import br.com.praondefoi.repository.GastoRepository;
import br.com.praondefoi.repository.GastoRepository.GastoArea;
import br.com.praondefoi.repository.GastoRepository.Resumo;
import br.com.praondefoi.repository.MunicipioRepository;
import br.com.praondefoi.repository.MunicipioRepository.Municipio;
import org.springframework.ai.tool.annotation.Tool;
import org.springframework.ai.tool.annotation.ToolParam;
import org.springframework.stereotype.Component;

/** Ferramentas que o modelo chama. Os números vêm sempre do banco (schema gold), nunca do modelo. */
@Component
public class GastoTools {

    public static final String FONTE = "Siconfi (Tesouro Nacional) e IBGE";

    public record Gastos(String codIbge, int ano, List<GastoArea> gastos, String mensagem) {}
    public record ResumoMunicipio(String codIbge, int ano, Resumo resumo, String mensagem) {}

    private static final String SEM_DADOS = "Dados indisponíveis para esse município e ano.";

    private final MunicipioRepository municipios;
    private final GastoRepository gastos;

    public GastoTools(MunicipioRepository municipios, GastoRepository gastos) {
        this.municipios = municipios;
        this.gastos = gastos;
    }

    public List<Municipio> municipios() {
        return municipios.todos();
    }

    @Tool(description = """
            Encontra municípios da Bahia pelo nome (aceita sem acento e só um trecho, ex.: "feira")
            ou pelo código IBGE de 7 dígitos. Devolve código IBGE, nome, UF, população e porte.
            Use antes das outras ferramentas quando a pessoa citar uma cidade pelo nome.
            Lista vazia significa que a cidade não está na base.""")
    public List<Municipio> buscaMunicipio(@ToolParam(description = "Nome ou trecho do nome do município, ou código IBGE") String texto) {
        if (texto == null || texto.isBlank()) {
            return List.of();
        }
        return municipios.buscaPorNomeOuCodigo(texto);
    }

    @Tool(description = """
            Gasto do município em cada área (saúde, educação, urbanismo...) num ano, em reais:
            valor pago, valor por habitante, média por habitante do estado e média dos municípios
            de porte parecido, mais o link da fonte oficial (fonteUrl). Use o código IBGE de buscaMunicipio.
            Lista vazia significa que o município não declarou dados para esse ano.""")
    public Gastos gastosPorArea(@ToolParam(description = "Código IBGE de 7 dígitos") String codIbge,
                                @ToolParam(description = "Ano, ex.: 2025") int ano) {
        List<GastoArea> lista = gastos.gastosPorArea(codIbge, ano);
        return new Gastos(codIbge, ano, lista, lista.isEmpty() ? SEM_DADOS : "Valores pagos, em reais.");
    }

    @Tool(description = """
            Visão geral do município num ano: população, total pago, total por habitante e as 3 áreas
            com mais gasto, com o link da fonte oficial (fonteUrl). Use para perguntas gerais
            ("como a cidade gastou o dinheiro?"). Use o código IBGE de buscaMunicipio.""")
    public ResumoMunicipio resumoMunicipio(@ToolParam(description = "Código IBGE de 7 dígitos") String codIbge,
                                           @ToolParam(description = "Ano, ex.: 2025") int ano) {
        return gastos.resumo(codIbge, ano)
                .map(r -> new ResumoMunicipio(codIbge, ano, r, "Valores pagos, em reais."))
                .orElseGet(() -> new ResumoMunicipio(codIbge, ano, null, SEM_DADOS));
    }
}

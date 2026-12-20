package br.com.praondefoi.repository;

import java.util.List;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

/** Municípios do schema gold. Toda consulta é parametrizada: nada de concatenar texto do usuário. */
@Repository
public class MunicipioRepository {

    public record Municipio(String codIbge, String nome, String uf, Integer populacao, String porte) {}

    private static final String COLUNAS = "SELECT cod_ibge, nome, uf, populacao, porte FROM gold.municipio ";

    private final JdbcClient jdbc;

    public MunicipioRepository(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    public List<Municipio> todos() {
        return jdbc.sql(COLUNAS + "ORDER BY nome").query(Municipio.class).list();
    }

    /** Por trecho do nome, ignorando acento e caixa, ou pelo código IBGE exato. */
    public List<Municipio> buscaPorNomeOuCodigo(String texto) {
        // strpos em vez de LIKE: "%" e "_" digitados pela pessoa não viram curinga.
        return jdbc.sql(COLUNAS + """
                        WHERE strpos(unaccent(lower(nome)), unaccent(lower(:texto))) > 0
                           OR cod_ibge = :texto
                        ORDER BY nome LIMIT 10""")
                .param("texto", texto.strip())
                .query(Municipio.class).list();
    }
}

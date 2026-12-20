package br.com.praondefoi;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.stream.Stream;

import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.context.annotation.Bean;
import org.testcontainers.postgresql.PostgreSQLContainer;
import org.testcontainers.utility.DockerImageName;
import org.testcontainers.utility.MountableFile;

/**
 * Postgres de verdade para os testes: mesma imagem do docker-compose, as migrações de db/migrations
 * (o contrato do banco) e uma amostra real do gold (seed.sql). Rodam em ordem pelo nome do arquivo.
 */
@TestConfiguration(proxyBeanMethods = false)
public class BancoDeTeste {

    @Bean
    @ServiceConnection
    PostgreSQLContainer postgres() throws IOException {
        var container = new PostgreSQLContainer(DockerImageName.parse("pgvector/pgvector:pg17")
                .asCompatibleSubstituteFor("postgres"));
        try (Stream<Path> migracoes = Files.list(Path.of("../db/migrations"))) {
            migracoes.filter(p -> p.toString().endsWith(".sql")).forEach(p -> container.withCopyFileToContainer(
                    MountableFile.forHostPath(p), "/docker-entrypoint-initdb.d/" + p.getFileName()));
        }
        return container.withCopyFileToContainer(MountableFile.forClasspathResource("seed.sql"),
                "/docker-entrypoint-initdb.d/zz_seed.sql");
    }
}

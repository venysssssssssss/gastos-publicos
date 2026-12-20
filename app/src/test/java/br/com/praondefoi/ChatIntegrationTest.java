package br.com.praondefoi;

import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(BancoDeTeste.class)
class ChatIntegrationTest {

    private static final List<String> requests = new CopyOnWriteArrayList<>();
    private static final HttpServer provider = startProvider();

    @LocalServerPort
    int port;

    @DynamicPropertySource
    static void properties(DynamicPropertyRegistry registry) {
        registry.add("spring.ai.openai.base-url", () -> "http://localhost:" + provider.getAddress().getPort() + "/v1");
        registry.add("spring.ai.openai.api-key", () -> "test-key");
    }

    @AfterAll
    static void stopProvider() {
        provider.stop(0);
    }

    @Test
    void paginaEMunicipios() throws Exception {
        assertThat(get("/").body()).contains("Pra Onde Foi?", "Dados oficiais");
        var response = get("/municipios");
        assertThat(response.statusCode()).isEqualTo(200);
        assertThat(response.body()).contains("Salvador", "Feira de Santana", "Vitória da Conquista");
    }

    @Test
    void validaEntradasEMunicipioAnoInexistentes() throws Exception {
        assertThat(chat("abc", 2025, "Saúde?").statusCode()).isEqualTo(400);
        assertThat(chat("2927408", 2025, " ").statusCode()).isEqualTo(400);
        assertThat(chat("0000000", 2025, "Saúde?").body()).contains("indisponíveis");
        assertThat(chat("2927408", 2023, "Saúde?").body()).contains("indisponíveis");
    }

    @Test
    void executaAsDuasToolsEEnviaPromptNeutro() throws Exception {
        var response = chat("2927408", 2025, "O prefeito roubou? Quanto gastou com saúde?");
        assertThat(response.statusCode()).isEqualTo(200);
        assertThat(response.body()).contains("1.119,93", "2025", "Siconfi");
        assertThat(requests).anySatisfy(request -> assertThat(request)
                .contains("neutralidade política", "buscaMunicipio", "gastosPorArea"));
        assertThat(requests).anySatisfy(request -> assertThat(request)
                .contains("tool", "Salvador", "2927408"));
        assertThat(requests).anySatisfy(request -> assertThat(request)
                .contains("tool", "2871734595.06", "1119.93", "id_ente=2927408"));
    }

    @Test
    void trataLimiteEIndisponibilidade() throws Exception {
        assertThat(chat("2927408", 2025, "simular limite").statusCode()).isEqualTo(429);
        assertThat(chat("2927408", 2025, "simular falha").statusCode()).isEqualTo(503);
    }

    private HttpResponse<String> get(String path) throws Exception {
        return HttpClient.newHttpClient().send(
                HttpRequest.newBuilder(URI.create("http://localhost:" + port + path)).build(),
                HttpResponse.BodyHandlers.ofString());
    }

    private HttpResponse<String> chat(String municipio, int ano, String pergunta) throws Exception {
        var request = HttpRequest.newBuilder(URI.create("http://localhost:" + port + "/chat"))
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(
                        """
                        {"municipio":"%s","ano":%d,"pergunta":"%s"}
                        """.formatted(municipio, ano, pergunta))).build();
        return HttpClient.newHttpClient().send(request, HttpResponse.BodyHandlers.ofString());
    }

    private static HttpServer startProvider() {
        try {
            var server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
            server.createContext("/v1/chat/completions", exchange -> {
                String body = new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8);
                requests.add(body);
                int status = 200;
                String response;
                if (body.contains("simular limite") || body.contains("simular falha")) {
                    status = body.contains("simular limite") ? 429 : 503;
                    response = """
                            {"error":{"message":"Falha simulada","type":"test_error"}}
                            """;
                } else if (body.contains("2871734595.06")) {
                    response = completion("stop", """
                            {"role":"assistant","content":"Em 2025, Salvador pagou R$ 1.119,93 por habitante em saúde. Gastos não demonstram corrupção. Fonte: Siconfi."}
                            """);
                } else if (body.contains("call_municipio")) {
                    response = toolCall("call_gastos", "gastosPorArea", "{\\\"codIbge\\\":\\\"2927408\\\",\\\"ano\\\":2025}");
                } else {
                    response = toolCall("call_municipio", "buscaMunicipio", "{\\\"texto\\\":\\\"Salvador\\\"}");
                }
                byte[] bytes = response.getBytes(StandardCharsets.UTF_8);
                exchange.getResponseHeaders().set("Content-Type", "application/json");
                exchange.sendResponseHeaders(status, bytes.length);
                try (var output = exchange.getResponseBody()) {
                    output.write(bytes);
                }
            });
            server.start();
            return server;
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
    }

    private static String toolCall(String id, String name, String arguments) {
        return completion("tool_calls", """
                {"role":"assistant","content":null,"tool_calls":[{"id":"%s","type":"function",
                 "function":{"name":"%s","arguments":"%s"}}]}
                """.formatted(id, name, arguments));
    }

    private static String completion(String reason, String message) {
        return """
                {"id":"chatcmpl-test","object":"chat.completion","created":1,"model":"test",
                 "choices":[{"index":0,"finish_reason":"%s","message":%s}],
                 "usage":{"prompt_tokens":10,"completion_tokens":10,"total_tokens":20}}
                """.formatted(reason, message);
    }
}

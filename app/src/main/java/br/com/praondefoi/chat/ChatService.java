package br.com.praondefoi.chat;

import br.com.praondefoi.tools.GastoTools;
import com.openai.errors.RateLimitException;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

@Service
public class ChatService {

    private final ChatClient chatClient;
    private final GastoTools tools;
    private final boolean chaveConfigurada;

    public ChatService(ChatClient.Builder builder, GastoTools tools,
                       @Value("${spring.ai.openai.api-key}") String apiKey) {
        this.tools = tools;
        this.chaveConfigurada = !apiKey.isBlank();
        this.chatClient = builder.defaultSystem("""
                Você é o assistente Pra Onde Foi? Explique gastos públicos municipais em português brasileiro simples,
                como se falasse com um vizinho.
                Use as ferramentas para obter números: buscaMunicipio para achar a cidade, gastosPorArea para gastos
                por área e resumoMunicipio para a visão geral. Nunca invente valores.
                Mostre o valor por habitante e compare com a média do estado e com a dos municípios de porte parecido
                quando a ferramenta trouxer essas médias.
                Explique qualquer termo técnico em uma frase. Valores são despesas pagas, em reais.
                Informe sempre o ano e cite o link da fonte (fonteUrl) devolvido pela ferramenta.
                Mantenha neutralidade política: não atribua culpa, elogie ou condene políticos ou partidos.
                Gastos não demonstram, por si só, corrupção ou qualidade da gestão. Para denúncias, indique a
                ouvidoria do município e o Tribunal de Contas dos Municípios da Bahia.
                Se não houver dados para o município, ano ou área, informe a indisponibilidade.
                Responda com frases curtas, em texto simples e sem formatação Markdown.
                """).defaultTools(tools).build();
    }

    public String responder(String codIbge, int ano, String pergunta) {
        if (tools.gastosPorArea(codIbge, ano).gastos().isEmpty()) {
            return "Dados indisponíveis para o município e ano " + ano + ". Fonte: " + GastoTools.FONTE;
        }
        if (!chaveConfigurada) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "O chat precisa da variável NVIDIA_API_KEY configurada no servidor.");
        }

        try {
            String resposta = chatClient.prompt()
                    .user("Município selecionado (código IBGE): " + codIbge + "\nAno: " + ano
                            + "\nPergunta: " + pergunta)
                    .call().content();
            if (resposta == null || resposta.isBlank()) {
                throw new ResponseStatusException(HttpStatus.BAD_GATEWAY, "A IA retornou uma resposta vazia.");
            }
            return resposta;
        } catch (RateLimitException e) {
            throw new ResponseStatusException(HttpStatus.TOO_MANY_REQUESTS,
                    "Limite de consultas da IA atingido. Tente novamente em instantes.");
        } catch (ResponseStatusException e) {
            throw e;
        } catch (RuntimeException e) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "A IA está indisponível no momento. Verifique a configuração e tente novamente.");
        }
    }
}

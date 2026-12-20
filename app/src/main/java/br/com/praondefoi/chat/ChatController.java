package br.com.praondefoi.chat;

import java.util.List;

import br.com.praondefoi.repository.MunicipioRepository;
import br.com.praondefoi.tools.GastoTools;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController
public class ChatController {

    public record ChatRequest(@NotBlank @Pattern(regexp = "[0-9]{7}") String municipio,
                              @NotNull @Min(1900) @Max(2100) Integer ano,
                              @NotBlank @Size(max = 1000) String pergunta) {}
    public record ChatResponse(String resposta, int ano, String fonte) {}
    public record Erro(String mensagem) {}

    private final ChatService chatService;
    private final GastoTools tools;

    public ChatController(ChatService chatService, GastoTools tools) {
        this.chatService = chatService;
        this.tools = tools;
    }

    @GetMapping("/municipios")
    public List<MunicipioRepository.Municipio> municipios() {
        return tools.municipios();
    }

    @PostMapping("/chat")
    public ChatResponse chat(@Valid @RequestBody ChatRequest request) {
        return new ChatResponse(chatService.responder(request.municipio(), request.ano(), request.pergunta()),
                request.ano(), GastoTools.FONTE);
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<Erro> entradaInvalida() {
        return ResponseEntity.badRequest().body(new Erro(
                "Informe um código IBGE de 7 dígitos, um ano válido e uma pergunta de até 1000 caracteres."));
    }

    @ExceptionHandler(ResponseStatusException.class)
    public ResponseEntity<Erro> falhaChat(ResponseStatusException e) {
        return ResponseEntity.status(e.getStatusCode()).body(new Erro(e.getReason()));
    }
}

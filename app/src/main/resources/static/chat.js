const form = document.querySelector('#chat-form');
const municipio = document.querySelector('#municipio');
const ano = document.querySelector('#ano');
const pergunta = document.querySelector('#pergunta');
const enviar = document.querySelector('#enviar');
const historico = document.querySelector('#historico');
const status = document.querySelector('#status');

function mensagem(tipo, titulo, texto, fonte) {
    const article = document.createElement('article');
    article.className = 'message ' + tipo;
    const nome = document.createElement('strong');
    nome.textContent = titulo;
    const corpo = document.createElement('p');
    corpo.textContent = texto;
    article.append(nome, corpo);
    if (fonte) {
        const rodape = document.createElement('small');
        rodape.textContent = fonte;
        article.append(rodape);
    }
    historico.append(article);
    historico.scrollTop = historico.scrollHeight;
}

async function carregarMunicipios() {
    try {
        const response = await fetch('/municipios');
        if (!response.ok) throw new Error('Não foi possível carregar os municípios.');
        const municipios = await response.json();
        municipio.replaceChildren(new Option('Escolha sua cidade', ''));
        for (const cidade of municipios) {
            municipio.add(new Option(cidade.nome + ' • ' + cidade.uf, cidade.codIbge));
        }
        municipio.disabled = false;
        enviar.disabled = false;
    } catch (error) {
        status.textContent = 'Falha ao carregar municípios. Recarregue a página para tentar novamente.';
    }
}

document.querySelectorAll('[data-question]').forEach(button => {
    button.addEventListener('click', () => {
        pergunta.value = button.dataset.question;
        pergunta.focus();
    });
});

form.addEventListener('submit', async event => {
    event.preventDefault();
    const texto = pergunta.value.trim();
    if (!texto) {
        pergunta.focus();
        return;
    }
    const dados = { municipio: municipio.value, ano: Number(ano.value), pergunta: texto };
    mensagem('user', 'Você · ' + municipio.selectedOptions[0].textContent + ' · ' + ano.value, texto);
    pergunta.value = '';
    enviar.disabled = true;
    status.textContent = 'Consultando a IA...';
    try {
        const response = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(dados)
        });
        const resultado = await response.json();
        if (!response.ok) throw new Error(resultado.mensagem || 'Não foi possível consultar a IA.');
        mensagem('assistant', 'Assistente', resultado.resposta,
            resultado.ano + ' · Dados fictícios · ' + resultado.fonte);
    } catch (error) {
        mensagem('error', 'Falha na consulta', error.message || 'Tente novamente.');
        if (!pergunta.value) pergunta.value = texto;
    } finally {
        status.textContent = '';
        enviar.disabled = false;
    }
});

carregarMunicipios();

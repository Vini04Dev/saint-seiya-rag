// Scroll Spy e Navegação Suave
document.addEventListener('DOMContentLoaded', function() {
    // Elementos da navbar
    const navLinks = document.querySelectorAll('.nav-link');
    const sections = document.querySelectorAll('section');
    const hamburger = document.querySelector('.hamburger');
    const navMenu = document.querySelector('.nav-menu');
    
    // Mobile menu toggle
    if (hamburger) {
        hamburger.addEventListener('click', () => {
            navMenu.classList.toggle('active');
            hamburger.classList.toggle('active');
        });
    }
    
    // Scroll Spy
    function updateActiveNav() {
        let current = '';
        const scrollPosition = window.scrollY + 100;
        
        sections.forEach(section => {
            const sectionTop = section.offsetTop;
            const sectionHeight = section.clientHeight;
            
            if (scrollPosition >= sectionTop && scrollPosition < sectionTop + sectionHeight) {
                current = section.getAttribute('id');
            }
        });
        
        navLinks.forEach(link => {
            link.classList.remove('active');
            if (link.getAttribute('href') === `#${current}`) {
                link.classList.add('active');
            }
        });
    }
    
    // Smooth scroll para os links
    navLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const targetId = this.getAttribute('href');
            const target = document.querySelector(targetId);
            
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
                
                // Fechar menu mobile se estiver aberto
                if (navMenu.classList.contains('active')) {
                    navMenu.classList.remove('active');
                    hamburger.classList.remove('active');
                }
            }
        });
    });
    
    window.addEventListener('scroll', updateActiveNav, { passive: true });
    updateActiveNav();
    
    // ==============================
    // LÓGICA DO CHAT
    // ==============================

    const input = document.getElementById("pergunta");
    const chatBox = document.getElementById("chatBox");
    const chatVazio = document.getElementById("chatVazio");
    const btnEnviar = document.getElementById("btnEnviar");
    const CHAVE = "conversaSeiya";
    let historico = [];

    function criar(tag, classe, texto) {
        const elemento = document.createElement(tag);
        if (classe) elemento.className = classe;
        if (texto) elemento.textContent = texto;
        return elemento;
    }

    function descer() {
        chatBox.scrollTop = chatBox.scrollHeight;
    }

    function mostrarPergunta(texto) {
        chatVazio.remove();
        chatBox.append(criar("div", "msg user", texto));
        descer();
    }

    function completarResposta(msg, { fontes, medida }) {
        const imagem = fontes.find((fonte) => fonte.imagem);
        if (imagem) {
            const retrato = criar("img");
            retrato.src = imagem.imagem;
            retrato.alt = "";
            msg.prepend(retrato);
        }
        const bloco = criar("details", "fontes");
        bloco.append(criar("summary", "", `Ver os ${fontes.length} textos consultados`));
        fontes.forEach((fonte) => {
            bloco.append(criar("h4", "", `${fonte.titulo} (${fonte.documento})`), criar("p", "", fonte.texto));
        });
        msg.append(bloco);
        if (medida) msg.append(criar("p", "medida", medida));
    }

    function carregarChat() {
        try {
            historico = JSON.parse(localStorage.getItem(CHAVE)) || [];
        } catch {
            historico = [];
        }
        historico.forEach((item) => {
            mostrarPergunta(item.pergunta);
            const msg = criar("div", "msg ia");
            msg.append(criar("p", "texto", item.texto));
            completarResposta(msg, item);
            chatBox.append(msg);
        });
        descer();
    }

    function limparChat() {
        if (btnEnviar.disabled) return;
        historico = [];
        localStorage.removeItem(CHAVE);
        chatBox.replaceChildren(chatVazio);
    }

    // A resposta chega em linhas JSON: as fontes, os pedaços do texto e o tempo.
    async function* lerLinhas(corpo) {
        const leitor = corpo.pipeThrough(new TextDecoderStream()).getReader();
        let resto = "";
        while (true) {
            const { done, value } = await leitor.read();
            if (done) return;
            const linhas = (resto + value).split("\n");
            resto = linhas.pop();
            for (const linha of linhas) if (linha) yield JSON.parse(linha);
        }
    }

    async function enviarPergunta(texto) {
        const pergunta = texto.trim();
        if (!pergunta || btnEnviar.disabled) return;
        btnEnviar.disabled = true;
        input.value = "";
        mostrarPergunta(pergunta);

        const espera = criar("div", "typing");
        if (chatBox.dataset.espera) {
            const gif = criar("img");
            gif.src = chatBox.dataset.espera;
            gif.alt = "Buscando a resposta";
            espera.append(gif);
        } else {
            espera.append(criar("span"), criar("span"), criar("span"));
        }
        chatBox.append(espera);
        descer();

        const msg = criar("div", "msg ia");
        const paragrafo = criar("p", "texto");
        const dados = { pergunta, texto: "", fontes: [], medida: "" };
        msg.append(paragrafo);

        try {
            const response = await fetch("/ask", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ question: pergunta })
            });
            if (!response.ok) throw new Error((await response.json()).erro);

            for await (const linha of lerLinhas(response.body)) {
                if (linha.fontes) dados.fontes = linha.fontes;
                if (linha.medida) dados.medida = linha.medida;
                if (linha.texto) {
                    if (!dados.texto) espera.replaceWith(msg);
                    dados.texto += linha.texto;
                    paragrafo.textContent = dados.texto;
                    descer();
                }
            }
            if (!dados.medida) throw new Error("A resposta foi interrompida. Veja o erro no terminal e pergunte de novo.");
            completarResposta(msg, dados);
            historico.push(dados);
            localStorage.setItem(CHAVE, JSON.stringify(historico.slice(-30)));
        } catch (error) {
            espera.remove();
            msg.classList.add("erro");
            paragrafo.textContent = error instanceof TypeError
                ? "O servidor não respondeu. Confira se o app.py está rodando e pergunte de novo."
                : error.message;
            chatBox.append(msg);
        }
        descer();
        btnEnviar.disabled = false;
    }

    carregarChat();

    btnEnviar.addEventListener("click", () => enviarPergunta(input.value));
    document.getElementById("btnLimpar").addEventListener("click", limparChat);

    input.addEventListener("keydown", function(e) {
        if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
            e.preventDefault();
            enviarPergunta(input.value);
        }
    });

    // Cavaleiros e sugestões já fazem a pergunta
    document.addEventListener("click", (e) => {
        const botao = e.target.closest("[data-pergunta]");
        if (!botao) return;
        document.getElementById("especialista").scrollIntoView();
        enviarPergunta(botao.dataset.pergunta);
    });
});

// Criar estrelas dinamicamente
function createStars() {
    const starsContainer = document.createElement('div');
    starsContainer.className = 'stars';
    document.body.insertBefore(starsContainer, document.body.firstChild);
    
    for (let i = 0; i < 200; i++) {
        const star = document.createElement('div');
        star.style.position = 'absolute';
        star.style.width = Math.random() * 2 + 1 + 'px';
        star.style.height = star.style.width;
        star.style.backgroundColor = 'white';
        star.style.borderRadius = '50%';
        star.style.top = Math.random() * 100 + '%';
        star.style.left = Math.random() * 100 + '%';
        star.style.opacity = Math.random() * 0.6 + 0.2;
        star.style.animation = `twinkle ${Math.random() * 3 + 2}s infinite`;
        starsContainer.appendChild(star);
    }
}

// Adicionar animação de twinkle
const style = document.createElement('style');
style.textContent = `
    @keyframes twinkle {
        0%, 100% { opacity: 0.3; }
        50% { opacity: 1; }
    }
`;
document.head.appendChild(style);

createStars();

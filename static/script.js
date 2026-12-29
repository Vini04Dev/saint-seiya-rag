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
    
    // O logo começa grande e entra na barra aos poucos, conforme a rolagem
    const navbar = document.getElementById('navbar');
    function ajustarBarra() {
        const andou = Math.min(1, window.scrollY / (window.innerHeight * 0.6));
        navbar.style.setProperty('--andou', andou.toFixed(3));
    }

    window.addEventListener('scroll', () => {
        updateActiveNav();
        ajustarBarra();
    }, { passive: true });
    ajustarBarra();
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

    function completarResposta(msg, { fontes, medida, imagem }) {
        if (imagem) {
            const retrato = criar("img");
            retrato.src = imagem;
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

    // No GitHub Pages não há servidor: a página usa as respostas que o RAG gravou antes
    const gravadas = document.body.dataset.respostas;
    const simplificar = (texto) => texto.toLowerCase().normalize("NFD").replace(/[^a-z0-9 ]/g, "").trim();

    async function buscarGravada(pergunta) {
        const respostas = await (await fetch(gravadas)).json();
        const achada = respostas.find((r) => simplificar(r.pergunta) === simplificar(pergunta));
        if (!achada) throw new Error("Esta página só tem respostas gravadas. Escolha um cavaleiro ou uma das sugestões; para perguntas livres, rode o projeto no computador.");
        return achada;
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
            if (gravadas) {
                Object.assign(dados, await buscarGravada(pergunta));
                paragrafo.textContent = dados.texto;
                espera.replaceWith(msg);
            } else {
                const response = await fetch("/ask", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ question: pergunta })
                });
                if (!response.ok) throw new Error((await response.json()).erro);

                for await (const linha of lerLinhas(response.body)) {
                    if (linha.fontes) dados.fontes = linha.fontes;
                    if (linha.medida) {
                        dados.medida = linha.medida;
                        dados.imagem = linha.imagem;
                    }
                    if (linha.texto) {
                        if (!dados.texto) espera.replaceWith(msg);
                        dados.texto += linha.texto;
                        paragrafo.textContent = dados.texto;
                        descer();
                    }
                }
                if (!dados.medida) throw new Error("A resposta foi interrompida. Veja o erro no terminal e pergunte de novo.");
            }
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

// Céu: Via Láctea, poeira de estrelas e as mais brilhantes, que cintilam
function desenharCeu() {
    const ceu = document.createElement('div');
    ceu.className = 'ceu';
    const tela = document.createElement('canvas');
    ceu.append(tela);
    document.body.prepend(ceu);

    // Mais azuis e brancas do que douradas e vermelhas, como no céu de verdade
    const CORES = ['255,255,255', '255,255,255', '190,210,255', '160,190,255', '255,236,190', '255,200,160'];
    const sortear = (lista) => lista[Math.floor(Math.random() * lista.length)];
    // Soma de sorteios: concentra os pontos perto de zero
    const espalhar = () => (Math.random() + Math.random() + Math.random() - 1.5) / 1.5;

    function pintar() {
        const { innerWidth: largura, innerHeight: altura } = window;
        const escala = window.devicePixelRatio || 1;
        tela.width = largura * escala;
        tela.height = altura * escala;
        const c = tela.getContext('2d');
        c.scale(escala, escala);

        function mancha(x, y, raio, cor, forca) {
            const g = c.createRadialGradient(x, y, 0, x, y, raio);
            g.addColorStop(0, `rgba(${cor},${forca})`);
            g.addColorStop(1, `rgba(${cor},0)`);
            c.fillStyle = g;
            c.fillRect(x - raio, y - raio, raio * 2, raio * 2);
        }

        function ponto(x, y, raio, opacidade) {
            c.fillStyle = `rgba(${sortear(CORES)},${opacidade})`;
            c.beginPath();
            c.arc(x, y, raio, 0, Math.PI * 2);
            c.fill();
        }

        // A faixa cruza a tela na diagonal
        const naFaixa = (abertura) => {
            const t = Math.random() * 1.2 - 0.1;
            return [t * largura, altura * (0.95 - 0.9 * t) + espalhar() * altura * abertura];
        };
        for (let i = 0; i < 46; i++) {
            const [x, y] = naFaixa(0.22);
            mancha(x, y, altura * (0.12 + Math.random() * 0.2), sortear(['92,84,190', '60,80,180', '130,60,140', '70,60,150']), 0.075);
        }
        const area = largura * altura;
        for (let i = 0; i < area / 700; i++) ponto(...naFaixa(0.32), 0.3 + Math.random() * 0.5, 0.15 + Math.random() * 0.45);
        for (let i = 0; i < area / 2600; i++) {
            ponto(Math.random() * largura, Math.random() * altura, 0.4 + Math.random() ** 4 * 1.2, 0.25 + Math.random() * 0.6);
        }
    }

    pintar();
    let espera;
    window.addEventListener('resize', () => {
        clearTimeout(espera);
        espera = setTimeout(pintar, 200);
    });

    for (let i = 0; i < 38; i++) {
        const estrela = document.createElement('i');
        const tamanho = 10 + Math.random() ** 3 * 34;
        estrela.className = tamanho > 20 ? 'estrela raios' : 'estrela';
        estrela.style.cssText = `left:${Math.random() * 100}%;top:${Math.random() * 100}%;width:${tamanho}px;height:${tamanho}px;` +
            `--cor:${sortear(CORES)};animation-duration:${3 + Math.random() * 5}s;animation-delay:-${Math.random() * 8}s`;
        ceu.append(estrela);
    }

    const meteoro = document.createElement('i');
    meteoro.className = 'meteoro';
    meteoro.addEventListener('animationiteration', () => {
        meteoro.style.left = `${30 + Math.random() * 65}%`;
        meteoro.style.top = `${Math.random() * 40}%`;
    });
    ceu.append(meteoro);
}

desenharCeu();

// Abertura: a rolagem transforma os cavaleiros em silhueta de Cosmo e depois em flashes que sobem.
// Como tudo depende só da posição da página, rolar de volta desfaz o caminho.
function animarCavaleiros() {
    const secao = document.getElementById('intro');
    const palco = secao.querySelector('.hero-palco');
    const cavaleiros = [...secao.querySelectorAll('.cavaleiro')];
    if (!cavaleiros.length || matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    const ATRASOS = [0.06, 0, 0.16, 0.03, 0.09]; // o Seiya é o último a subir
    const trecho = (valor, inicio, fim) => Math.min(1, Math.max(0, (valor - inicio) / (fim - inicio)));
    let atual = null;
    let rodando = false;

    function quadro() {
        const alvo = trecho(window.scrollY, 0, secao.offsetHeight - palco.offsetHeight);
        // Aproxima aos poucos, para a roda do mouse não dar trancos
        atual = atual === null || Math.abs(alvo - atual) < 0.001 ? alvo : atual + (alvo - atual) * 0.16;
        cavaleiros.forEach((cavaleiro, i) => {
            const p = atual - ATRASOS[i];
            const voo = trecho(p, 0.5, 0.84);
            cavaleiro.style.setProperty('--silhueta', trecho(p, 0.02, 0.3).toFixed(3));
            cavaleiro.style.setProperty('--luz', trecho(p, 0.36, 0.54).toFixed(3));
            cavaleiro.style.setProperty('--voo', (voo * voo).toFixed(3));
        });
        rodando = atual !== alvo;
        if (rodando) requestAnimationFrame(quadro);
    }

    function acordar() {
        if (rodando) return;
        rodando = true;
        requestAnimationFrame(quadro);
    }

    window.addEventListener('scroll', acordar, { passive: true });
    window.addEventListener('resize', acordar);
    acordar();
}

animarCavaleiros();

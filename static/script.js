// Scroll Spy e Navegação Suave
document.addEventListener('DOMContentLoaded', function() {
    // Elementos da navbar
    const navbar = document.getElementById('navbar');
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
    
    // Mudar cor da navbar no scroll
    window.addEventListener('scroll', () => {
        updateActiveNav();
        
        if (window.scrollY > 50) {
            navbar.style.background = 'rgba(5, 5, 20, 0.98)';
        } else {
            navbar.style.background = 'rgba(10, 10, 30, 0.95)';
        }
    });
    
    updateActiveNav();
    
    // ==============================
    // LÓGICA DO CHAT
    // ==============================
    
    const input = document.getElementById("pergunta");
    const chatBox = document.getElementById("chatBox");
    const btnEnviar = document.getElementById("btnEnviar");
    const btnLimpar = document.getElementById("btnLimpar");
    
    // Salvar/Limpar histórico
    function salvarChat() {
        localStorage.setItem("chatHistoricoSeiya", chatBox.innerHTML);
    }
    
    function carregarChat() {
        const historico = localStorage.getItem("chatHistoricoSeiya");
        if (historico) {
            chatBox.innerHTML = historico;
            chatBox.scrollTop = chatBox.scrollHeight;
        }
    }
    
    function limparChat() {
        localStorage.removeItem("chatHistoricoSeiya");
        chatBox.innerHTML = "";
    }
    
    carregarChat();
    
    async function enviarPergunta() {
        const pergunta = input.value.trim();
        if (!pergunta) return;
        
        // Mensagem do usuário
        const userMsg = document.createElement("div");
        userMsg.className = "msg user";
        userMsg.innerText = pergunta;
        chatBox.appendChild(userMsg);
        salvarChat();
        input.value = "";
        chatBox.scrollTop = chatBox.scrollHeight;
        
        // Indicador de digitação
        const typingIndicator = document.createElement("div");
        typingIndicator.className = "typing";
        typingIndicator.innerHTML = `<span></span><span></span><span></span>`;
        chatBox.appendChild(typingIndicator);
        chatBox.scrollTop = chatBox.scrollHeight;
        
        try {
            const response = await fetch("/ask", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ question: pergunta })
            });
            
            const reader = response.body.getReader();
            const decoder = new TextDecoder("utf-8");
            let buffer = "";
            
            chatBox.removeChild(typingIndicator);
            
            const iaMsg = document.createElement("div");
            iaMsg.className = "msg ia";
            chatBox.appendChild(iaMsg);
            
            while (true) {
                const { done, value } = await reader.read();
                if (done) break;
                buffer += decoder.decode(value, { stream: true });
                iaMsg.innerText = buffer;
                chatBox.scrollTop = chatBox.scrollHeight;
            }
            
            salvarChat();
        } catch (error) {
            chatBox.removeChild(typingIndicator);
            const errorMsg = document.createElement("div");
            errorMsg.className = "msg ia";
            errorMsg.innerText = "❌ Erro de conexão com o servidor. Verifique se o backend está rodando.";
            chatBox.appendChild(errorMsg);
            console.error("Erro:", error);
        }
    }
    
    btnEnviar.addEventListener("click", enviarPergunta);
    btnLimpar.addEventListener("click", limparChat);
    
    input.addEventListener("keydown", function(e) {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            enviarPergunta();
        }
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

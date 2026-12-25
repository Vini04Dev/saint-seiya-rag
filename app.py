"""Site do especialista: python app.py e abrir http://localhost:5000"""
import json
import re
import time
import unicodedata
from functools import cache
from pathlib import Path
from threading import Lock, Thread

from flask import Flask, Response, render_template, request, url_for

from rag.conhecimento import carregar

app = Flask(__name__)
LIMITE_PERGUNTA = 300
PASTA_IMAGENS = Path(app.static_folder) / "imagens"

# (signo, cavaleiro, golpe)
CASAS = [
    ("Áries", "Mu", "Extinção Estelar"),
    ("Touro", "Aldebaran", "Grande Chifre"),
    ("Gêmeos", "Saga", "Explosão Galáctica"),
    ("Câncer", "Máscara da Morte", "Ondas do Inferno"),
    ("Leão", "Aiolia", "Relâmpago de Plasma"),
    ("Virgem", "Shaka", "Tesouro do Céu"),
    ("Libra", "Dohko", "Cólera dos Cem Dragões"),
    ("Escorpião", "Milo", "Agulha Escarlate"),
    ("Sagitário", "Aiolos", "Flecha de Sagitário"),
    ("Capricórnio", "Shura", "Excalibur"),
    ("Aquário", "Camus", "Execução Aurora"),
    ("Peixes", "Afrodite", "Rosas Diabólicas Reais"),
]
# (cavaleiro, constelação, local de treino, golpe)
BRONZES = [
    ("Seiya", "Pégaso", "Santuário, Grécia", "Meteoro de Pégaso"),
    ("Shiryu", "Dragão", "Rozan, China", "Cólera do Dragão"),
    ("Hyoga", "Cisne", "Sibéria, Rússia", "Pó de Diamante"),
    ("Shun", "Andrômeda", "Ilha de Andrômeda", "Corrente de Andrômeda"),
    ("Ikki", "Fênix", "Ilha da Rainha da Morte", "Ave Fênix"),
]
SUGESTOES = [
    "Por que Shiryu ficou cego?",
    "O que acontece na batalha das Doze Casas?",
    "Quem começou a guerra de Poseidon?",
    "Como o Muro das Lamentações foi destruído?",
]
CONSTELACOES = json.loads((Path(__file__).parent / "data" / "constelacoes.json").read_text(encoding="utf-8"))


def apelido(nome):
    """Nome de arquivo de um título: 'Máscara da Morte de Câncer' vira 'mascara-da-morte-de-cancer'."""
    texto = unicodedata.normalize("NFD", nome.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", texto).strip("-")


def imagens():
    """Imagens em static/imagens. Sem elas, a página usa símbolos e texto."""
    arquivos = (a for a in PASTA_IMAGENS.glob("*.*") if a.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif"})
    return {a.stem: url_for("static", filename=f"imagens/{a.name}") for a in arquivos}


def quem_aparece(pergunta, resposta):
    """Cavaleiro que ilustra a resposta: o primeiro citado nela ou, se nenhum for, o da pergunta."""
    if resposta.startswith("Não encontrei"):
        return None
    titulos = {nome: f"{nome} de {grupo}" for nome, grupo, *_ in BRONZES} | {nome: f"{nome} de {signo}" for signo, nome, _ in CASAS}
    for texto, opcoes in ((resposta, 0), (pergunta, re.IGNORECASE)):
        citados = []
        for nome in titulos:
            # "Saga de Hades" é uma parte da história, não o cavaleiro
            padrao = r"\bSaga\b(?! d[aeo]s? (?!Gêmeos))" if nome == "Saga" else rf"\b{nome}\b"
            achado = re.search(padrao, texto, 0 if nome == "Saga" else opcoes)
            if achado:
                citados.append((achado.start(), nome))
        if citados:
            return apelido(titulos[min(citados)[1]])
    return None


trava = Lock()


@cache
def _montar():
    from rag.busca import Busca
    from rag.llm import Gerador
    busca, gerador = Busca(), Gerador()
    "".join(gerador.responder("Quem é Seiya?", busca.buscar("Quem é Seiya?")))  # a primeira geração é mais lenta
    return busca, gerador


def motores():
    """Carrega os modelos uma vez só, mesmo com pedidos ao mesmo tempo."""
    with trava:
        return _montar()


@app.get("/")
def inicio():
    fotos = imagens()
    return render_template(
        "index.html",
        imagens=fotos,
        total_trechos=len(carregar()),
        sugestoes=SUGESTOES,
        constelacoes=CONSTELACOES,
        casas=[
            {"signo": s, "nome": n, "golpe": g, "desenho": apelido(s), "imagem": fotos.get(apelido(f"{n} de {s}"))}
            for s, n, g in CASAS
        ],
        bronzes=[
            {"nome": n, "constelacao": c, "treino": t, "golpe": g, "desenho": apelido(c),
             "imagem": fotos.get(apelido(f"{n} de {c}"))}
            for n, c, t, g in BRONZES
        ],
    )


@app.post("/ask")
def perguntar():
    """Devolve linhas JSON: as fontes, os pedaços da resposta e, no fim, o tempo e a imagem."""
    pergunta = str((request.get_json(silent=True) or {}).get("question", "")).strip()
    if not pergunta or len(pergunta) > LIMITE_PERGUNTA:
        return {"erro": f"Escreva uma pergunta de até {LIMITE_PERGUNTA} caracteres."}, 400
    fotos = imagens()

    def eventos():
        busca, gerador = motores()
        comeco = time.perf_counter()
        trechos = busca.buscar(pergunta)
        yield {"fontes": [
            {"titulo": t.titulo, "documento": t.documento, "texto": t.texto} for t in trechos
        ]}
        resposta = ""
        for pedaco in gerador.responder(pergunta, trechos):
            if pedaco:
                resposta += pedaco
                yield {"texto": pedaco}
        segundos = f"{time.perf_counter() - comeco:.1f}".replace(".", ",")
        onde = "na placa de vídeo" if gerador.dispositivo == "cuda" else "no processador"
        yield {"medida": f"Respondido em {segundos} s {onde}", "imagem": fotos.get(quem_aparece(pergunta, resposta.strip()))}

    linhas = (json.dumps(e, ensure_ascii=False) + "\n" for e in eventos())
    return Response(linhas, mimetype="application/x-ndjson")


if __name__ == "__main__":
    Thread(target=motores, daemon=True).start()  # adianta a carga enquanto a página abre
    app.run(port=5000)

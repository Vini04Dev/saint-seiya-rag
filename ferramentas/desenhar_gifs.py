"""Desenha os GIFs da Mitologia: pip install pillow numpy, depois python ferramentas/desenhar_gifs.py

Usa as imagens de static/imagens e as constelações de data/constelacoes.json. Todo movimento
fecha um ciclo inteiro, então o GIF recomeça sem salto.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RAIZ = Path(__file__).resolve().parent.parent
IMAGENS = RAIZ / "static" / "imagens"
CONSTELACOES = json.loads((RAIZ / "data" / "constelacoes.json").read_text(encoding="utf-8"))
L, A = 520, 320  # medida do desenho
LADO = (416, 256)  # medida do GIF
QUADROS, PAUSA = 30, 70  # cada quadro fica 70 ms na tela
Y, X = np.mgrid[0:A, 0:L].astype(np.float32)
OURO, AZUL, VERMELHO = (255, 205, 70), (70, 160, 255), (255, 60, 50)


def ruido(semente, celulas=4, oitavas=4):
    """Textura de nuvem de 512 x 512 que emenda nos quatro lados."""
    sorteio, soma, peso = np.random.default_rng(semente), 0, 1
    for _ in range(oitavas):
        grade = np.pad(sorteio.random((celulas, celulas)), 3, mode="wrap").astype(np.float32)
        lado = 512 // celulas
        grande = Image.fromarray(grade).resize([(celulas + 6) * lado] * 2, Image.BICUBIC)
        soma = soma + peso * np.asarray(grande)[3 * lado : 3 * lado + 512, 3 * lado : 3 * lado + 512]
        celulas, peso = celulas * 2, peso / 2
    return (soma - soma.min()) / (soma.max() - soma.min())


def ler(textura, x, y):
    return textura[y.astype(int) % 512, x.astype(int) % 512]


def degrau(v, de, ate):
    v = np.clip((v - de) / (ate - de), 0, 1)
    return v * v * (3 - 2 * v)


def cavaleiro(nome, altura, x, topo):
    """A figura do cavaleiro posta no quadro, com `x` no centro dela."""
    figura = Image.open(IMAGENS / f"{nome}.webp").convert("RGBA")
    figura = figura.resize((round(figura.width * altura / figura.height), altura), Image.LANCZOS)
    quadro = Image.new("RGBA", (L, A))
    quadro.paste(figura, (round(x - figura.width / 2), topo))
    return quadro


def borrar(mascara, raio):
    return np.asarray(Image.fromarray((np.clip(mascara, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(raio)), np.float32) / 255


def alfa(figura):
    return np.asarray(figura.getchannel("A"), np.float32) / 255


def somar(tela, luz, cor):
    tela += luz[..., None] * np.array(cor, np.float32)


def cobrir(tela, figura, brilho=1.0):
    pontos = np.asarray(figura, np.float32)
    a = pontos[..., 3:] / 255
    tela[:] = tela * (1 - a) + pontos[..., :3] * brilho * a


def fogo(t, textura, forma, velocidade=1):
    """Chamas que sobem em volta de `forma`. Em um ciclo a textura dá voltas inteiras."""
    sobe = t * 512 * velocidade
    torto = (ler(textura, X * 0.8, Y * 0.8 + sobe) - 0.5) * 70
    return np.clip(forma * 1.55 + (ler(textura, X * 1.7 + torto, Y * 1.1 + sobe) - 0.62) * 1.5, 0, 1.4) * degrau(forma, 0.02, 0.3)


def ponto(x, y, raio):
    return np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (2 * raio * raio))


def ceu(semente, quantas=170):
    sorteio = np.random.default_rng(semente)
    return [(sorteio.uniform(0, L), sorteio.uniform(0, A), sorteio.uniform(0.25, 1), sorteio.integers(1, 4), sorteio.random()) for _ in range(quantas)]


def estrelas(tela, t, lista):
    for x, y, forca, voltas, fase in lista:
        brilho = forca * (0.6 + 0.4 * np.sin(2 * np.pi * (t * voltas + fase))) * 210
        i, j = int(y), int(x)
        tela[i, j] += brilho
        if forca > 0.8:
            tela[max(0, i - 1) : i + 2, j] += brilho * 0.35
            tela[i, max(0, j - 1) : j + 2] += brilho * 0.35


def tracos(linhas, espessura, foco=0):
    camada = Image.new("L", (L * 2, A * 2))
    desenho = ImageDraw.Draw(camada)
    for x1, y1, x2, y2 in linhas:
        desenho.line((x1 * 2, y1 * 2, x2 * 2, y2 * 2), fill=255, width=round(espessura * 2))
    camada = camada.resize((L, A), Image.LANCZOS)
    return np.asarray(camada.filter(ImageFilter.GaussianBlur(foco)) if foco else camada, np.float32) / 255


def constelacao(nome, x, y, escala, ate):
    """Linhas de uma constelação desenhadas até a fração `ate`, e as estrelas que já acenderam."""
    dados, prontas = CONSTELACOES[nome], []
    total = ate * len(dados["linhas"])
    for i, (x1, y1, x2, y2) in enumerate(dados["linhas"]):
        parte = float(np.clip(total - i, 0, 1))
        if parte:
            prontas.append([x + (x1 - 100) * escala, y + (y1 - 60) * escala, x + (x1 + (x2 - x1) * parte - 100) * escala, y + (y1 + (y2 - y1) * parte - 60) * escala])
    return prontas, [(x + (a - 100) * escala, y + (b - 60) * escala, r) for a, b, r in dados["estrelas"]]


def cosmo():
    """Seiya queima o cosmo, com Pégaso aceso no céu."""
    figura = cavaleiro("seiya-de-pegaso", 440, 260, 14)
    dentro, textura, fundo = alfa(figura), ruido(3), ceu(1)
    forma = np.clip(borrar(dentro, 34) * 1.5 + borrar(np.roll(dentro, -40, 0), 46) * 0.9, 0, 1)
    borda = np.clip(borrar(dentro, 5) - dentro * 0.75, 0, 1)
    linhas, pontos = constelacao("pegaso", 262, 118, 2.35, 1)
    traco, luz = tracos(linhas, 1.6), tracos(linhas, 4, 5)
    faiscas = [(s[0], s[1], s[2], s[3]) for s in ceu(8, 70)]
    for i in range(QUADROS):
        t = i / QUADROS
        pulso = 0.5 + 0.5 * np.sin(2 * np.pi * t * 2)
        tela = np.zeros((A, L, 3), np.float32) + (5, 8, 26)
        estrelas(tela, t, fundo)
        aceso = 0.55 + 0.45 * pulso
        somar(tela, traco * aceso, (190, 220, 255))
        somar(tela, luz * aceso, (60, 120, 255))
        for x, y, r in pontos:
            somar(tela, ponto(x, y, r * 1.5) * aceso, (230, 240, 255))
        chama = fogo(t, textura, forma * (0.86 + 0.14 * pulso))
        somar(tela, degrau(chama, 0.05, 0.8), (15, 80, 235))
        somar(tela, degrau(chama, 0.5, 1.1), (60, 130, 60))
        somar(tela, degrau(chama, 0.85, 1.35), (170, 60, 0))
        cobrir(tela, figura, 1.02 + 0.1 * pulso)
        somar(tela, borda * (0.6 + 0.4 * pulso), (120, 190, 255))
        for x, y, r, voltas in faiscas:
            alto = (y - t * A * voltas) % A
            perto = np.exp(-(((x - 260) / 130) ** 2))
            somar(tela, ponto(x + 8 * np.sin(2 * np.pi * (t + r)), alto, 1.1 + r) * perto, (190, 225, 255))
        yield tela


def sete_sentidos():
    """Shaka medita; os sentidos acendem um a um, e o sétimo explode em ouro."""
    figura = cavaleiro("shaka-de-virgem", 520, 260, 26)
    dentro, textura, fundo = alfa(figura), ruido(5), ceu(2, 110)
    forma = np.clip(borrar(dentro, 40) * 1.7, 0, 1)
    borda = np.clip(borrar(dentro, 5) - dentro * 0.75, 0, 1)
    angulos = np.radians([200, 225, 250, 290, 315, 340, 270])
    lugares = [(260 + np.cos(a) * 196, 214 + np.sin(a) * 150) for a in angulos[:6]] + [(260, 26)]
    raio, giro = np.hypot(X - 260, Y - 150), np.arctan2(Y - 150, X - 260)
    for i in range(QUADROS + 10):
        t = i / (QUADROS + 10)
        tela = np.zeros((A, L, 3), np.float32) + (10, 7, 20)
        estrelas(tela, t, fundo)
        some = 1 - degrau(np.float32(t), 0.9, 1)
        auge = degrau(np.float32(t), 0.6, 0.72) * some
        raios = degrau(np.sin(giro * 14 + 2 * np.pi * t * 2) * 0.5 + 0.5, 0.35, 1) * np.exp(-raio / 210)
        somar(tela, raios * auge, (190, 130, 25))
        somar(tela, np.exp(-raio / 120) * (0.25 + 0.75 * auge), (150, 95, 15))
        chama = fogo(t, textura, forma * (0.55 + 0.45 * auge))
        somar(tela, degrau(chama, 0.1, 0.9), (215, 125, 15))
        somar(tela, degrau(chama, 0.6, 1.3), (60, 110, 60))
        onda = float((t - 0.64) / 0.26)
        if 0 < onda < 1:
            somar(tela, np.exp(-(((raio - onda * 340) / 9) ** 2)) * (1 - onda), (255, 215, 120))
        cobrir(tela, figura, 0.72 + 0.4 * auge)
        somar(tela, borda * (0.25 + 0.75 * auge), OURO)
        for n, (x, y) in enumerate(lugares):
            quando = 0.04 + n * 0.09
            vivo = float(degrau(np.float32(t), quando, quando + 0.06) * some)
            grande = 9 if n < 6 else 15
            somar(tela, ponto(x, y, 3.2) * (0.25 + 0.75 * vivo), (255, 240, 200))
            somar(tela, ponto(x, y, grande) * vivo, OURO)
            somar(tela, ponto(x, y, grande * 2.4) * vivo * 0.4, (255, 150, 30))
        yield tela


def constelacoes():
    """O céu passa enquanto três constelações se desenham, uma depois da outra."""
    textura, fundo = ruido(9, 3), ceu(4, 260)
    cenas = [("pegaso", "seiya-de-pegaso", AZUL), ("dragao", "shiryu-de-dragao", (50, 220, 150)), ("cisne", "hyoga-de-cisne", (150, 220, 255))]
    figuras = [cavaleiro(nome, 430, 400, 10) for _, nome, _ in cenas]
    formas = [borrar(alfa(f), 26) for f in figuras]
    cada = 18
    for i in range(cada * len(cenas)):
        t, cena = i / (cada * len(cenas)), i // cada
        dentro = (i % cada) / cada
        nome, _, cor = cenas[cena]
        tela = np.zeros((A, L, 3), np.float32) + (4, 6, 22)
        nuvem = degrau(ler(textura, X + t * 512, Y), 0.42, 1)
        somar(tela, nuvem, (14, 42, 100))
        andando = [((x - t * L) % L, y, f, v, p) for x, y, f, v, p in fundo]
        estrelas(tela, t, andando)
        vivo = float(degrau(np.float32(dentro), 0, 0.12) * (1 - degrau(np.float32(dentro), 0.88, 1)))
        linhas, pontos = constelacao(nome, 172, 160, 1.62, min(1, dentro / 0.5))
        if linhas:
            somar(tela, tracos(linhas, 1.7) * vivo, (235, 235, 215))
            somar(tela, tracos(linhas, 5, 6) * vivo, cor)
        for x, y, r in pontos:
            somar(tela, ponto(x, y, r * 1.1) * vivo, (255, 255, 240))
            somar(tela, ponto(x, y, r * 3.4) * vivo * 0.6, cor)
        surge = float(degrau(np.float32(dentro), 0.32, 0.55)) * vivo
        if surge:
            somar(tela, formas[cena] * surge * 0.8, cor)
            sombra = figuras[cena].copy()
            sombra.putalpha(sombra.getchannel("A").point(lambda v, s=surge: int(v * s)))
            cobrir(tela, sombra)
        yield tela


def guerra_santa():
    """Os Cavaleiros de Ouro à frente do choque entre os mares e o mundo dos mortos."""
    nomes = [("camus-de-aquario", 52, 268), ("shura-de-capricornio", 148, 292), ("aiolos-de-sagitario", 262, 318), ("aiolia-de-leao", 374, 292), ("mu-de-aries", 470, 268)]
    grupo = Image.new("RGBA", (L, A))
    for nome, x, altura in sorted(nomes, key=lambda n: n[2]):
        grupo.alpha_composite(cavaleiro(nome, altura, x, A - altura + 44))
    dentro, mar, brasa = alfa(grupo), ruido(11), ruido(12)
    borda = np.clip(borrar(dentro, 4) - dentro * 0.8, 0, 1)
    sorteio = np.random.default_rng(6)
    raios = []
    for _ in range(5):
        y = np.linspace(-6, 230, 15)
        x = 260 + np.cumsum(sorteio.uniform(-17, 17, 15))
        raios.append(np.column_stack([x[:-1], y[:-1], x[1:], y[1:]]).tolist())
    quando = {3: 0, 4: 0, 5: 1, 13: 2, 14: 2, 20: 3, 21: 3, 22: 4, 27: 1}
    for i in range(QUADROS):
        t = i / QUADROS
        tela = np.zeros((A, L, 3), np.float32) + (6, 6, 12)
        divisa = 260 + (ler(mar, X * 0 + 40, Y * 1.4 + t * 512) - 0.5) * 90
        lado = degrau(X, divisa - 26, divisa + 26)
        agua = ler(mar, X * 0.9 - t * 512, Y * 1.5 + np.sin(X / 40 + 2 * np.pi * t) * 14)
        fogo_ = ler(brasa, X * 1.1 + t * 512, Y * 1.2 + t * 512)
        somar(tela, degrau(agua, 0.25, 0.95) * (1 - lado), (18, 105, 225))
        somar(tela, degrau(agua, 0.62, 1) * (1 - lado), (130, 150, 60))
        somar(tela, degrau(fogo_, 0.25, 0.95) * lado, (215, 26, 18))
        somar(tela, degrau(fogo_, 0.62, 1) * lado, (90, 120, 30))
        choque = np.exp(-(((X - divisa) / 15) ** 2))
        somar(tela, choque * (0.7 + 0.3 * np.sin(2 * np.pi * t * 6)), (255, 235, 190))
        somar(tela, np.exp(-np.hypot(X - 260, Y - 120) / 85), (120, 100, 70))
        clarao = 0
        if i in quando:
            clarao = 1
            somar(tela, tracos(raios[quando[i]], 2.6), (255, 255, 255))
            somar(tela, tracos(raios[quando[i]], 7, 7), (190, 200, 255))
        cobrir(tela, grupo, 0.74 + 0.32 * clarao)
        somar(tela, borda * (1 - lado), (90, 170, 255))
        somar(tela, borda * lado, (255, 90, 60))
        yield tela


def pontilhar(quadro):
    """Trama fixa no lugar do degradê: não cintila e comprime muito melhor que o pontilhado comum."""
    trama = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32)
    pontos = np.asarray(quadro, np.float32) + (np.tile(trama, (LADO[1] // 4, LADO[0] // 4)) - 7.5)[..., None]
    return Image.fromarray(np.clip(pontos, 0, 255).astype(np.uint8))


def gravar(nome, cenas):
    quadros = [Image.fromarray(np.clip(q, 0, 255).astype(np.uint8)).resize(LADO, Image.LANCZOS) for q in cenas]
    # Uma paleta só para o GIF inteiro: sem ela as cores tremem de um quadro para o outro
    amostra = Image.new("RGB", (LADO[0] * 3, LADO[1] * 2))
    for i in range(6):
        amostra.paste(quadros[i * len(quadros) // 6], (i % 3 * LADO[0], i // 3 * LADO[1]))
    paleta = amostra.quantize(160, method=Image.Quantize.MEDIANCUT)
    prontos = [pontilhar(q).quantize(palette=paleta, dither=Image.Dither.NONE) for q in quadros]
    arquivo = IMAGENS / f"{nome}.gif"
    prontos[0].save(arquivo, save_all=True, append_images=prontos[1:], duration=PAUSA, loop=0)
    print(arquivo.name, len(prontos), "quadros,", arquivo.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    # Os nomes são os que a página procura em static/imagens
    cenas = {"cosmo": cosmo, "sete-sentidos": sete_sentidos, "constelacoes": constelacoes, "guerra-santa": guerra_santa}
    for nome in sys.argv[1:] or cenas:
        gravar(nome, cenas[nome]())

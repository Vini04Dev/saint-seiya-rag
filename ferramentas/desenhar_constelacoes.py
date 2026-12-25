"""Gera data/constelacoes.json com as linhas das constelações usadas na página.

As posições são as reais: ascensão reta em horas (+24 depois da meia-noite) e declinação em graus.
"""
import json
from math import atan2, cos, hypot, pi, radians, sin
from pathlib import Path

LARGURA, ALTURA, MARGEM = 200, 120, 12

ESTRELAS = {
    "pegaso": ("a 23.08 15.2, b 23.06 28.08, g 24.22 15.18, al 24.14 29.09, z 22.69 10.83, t 22.17 6.2, e 21.74 9.88, n 22.72 30.2, i 22.12 25.35",
               "a-b b-al al-g g-a a-z z-t t-e b-n n-i"),
    "dragao": ("l 11.52 69.33, k 12.56 69.79, a 14.07 64.38, i 15.42 58.97, t 16.03 58.57, h 16.4 61.51, z 17.15 65.71, c 18.35 72.73, e 19.8 70.27, d 19.21 67.66, x 17.89 56.87, g 17.94 51.49, b 17.51 52.3, n 17.54 55.18",
               "l-k k-a a-i i-t t-h h-z z-c c-e e-d d-x x-g g-b b-n n-x"),
    "cisne": ("a 20.69 45.28, g 20.37 40.26, e 20.77 33.97, d 19.75 45.13, b 19.51 27.96, h 19.94 35.08, z 21.22 30.23, i 19.5 51.73, k 19.28 53.37",
              "a-g g-h h-b g-e e-z g-d d-i i-k"),
    "andromeda": ("a 24.14 29.09, d 24.66 30.86, b 25.16 35.62, g 26.06 42.33, m 24.95 38.5, n 24.83 41.08, p 24.61 33.72",
                  "a-d d-b b-g b-m m-n d-p"),
    "fenix": ("a 24.44 -42.3, b 25.1 -46.72, g 25.47 -43.32, d 25.52 -49.07, z 25.14 -55.25, e 24.16 -45.75, h 24.72 -57.46",
              "e-a a-b b-g g-d d-b b-e b-z z-h h-e"),
    "aries": ("a 2.12 23.46, b 1.91 20.81, g 1.89 19.29, c 2.83 27.26", "c-a a-b b-g"),
    "touro": ("a 4.6 16.51, t 4.48 15.87, g 4.33 15.63, d 4.38 17.54, e 4.48 19.18, b 5.44 28.61, z 5.63 21.14, l 4.01 12.49, o 3.41 9.03",
              "b-e e-d d-g g-t t-a a-z g-l l-o"),
    "gemeos": ("a 7.58 31.89, b 7.76 28.03, g 6.63 16.4, e 6.73 25.13, m 6.38 22.51, h 6.25 22.51, d 7.34 21.98, z 7.07 20.57, x 6.75 12.9, t 7.19 30.25, u 7.6 26.9, l 7.3 16.54",
               "a-t t-e e-m m-h a-b b-u u-d d-z z-g d-l l-x"),
    "cancer": ("a 8.97 11.86, d 8.74 18.15, g 8.72 21.47, i 8.78 28.76, b 8.28 9.19", "i-g g-d d-a d-b"),
    "leao": ("a 10.14 11.97, h 10.12 16.76, g 10.33 19.84, z 10.28 23.42, m 9.88 26, e 9.76 23.77, d 11.24 20.52, b 11.82 14.57, t 11.24 15.43",
             "a-h h-g g-z z-m m-e g-d d-b b-t t-a d-t"),
    "virgem": ("a 13.42 -11.16, g 12.69 -1.45, h 12.33 -.67, b 11.84 1.76, d 12.93 3.4, e 13.04 10.96, z 13.58 -.6, t 13.17 -5.54, u 14.03 1.54, n 14.77 1.89, i 14.27 -6, m 14.72 -5.66",
               "b-h h-g g-t t-a g-d d-e d-z z-u u-n z-i i-m"),
    "libra": ("a 14.85 -16.04, b 15.28 -9.38, g 15.59 -14.79, s 15.07 -25.28, u 15.62 -28.14, t 15.64 -29.78", "a-b b-g g-a a-s g-u u-t"),
    "escorpiao": ("a 16.49 -26.43, s 16.35 -25.59, t 16.6 -28.22, b 16.09 -19.81, d 16.01 -22.62, p 15.98 -26.11, e 16.84 -34.29, m 16.86 -38.05, z 16.91 -42.36, h 17.2 -43.24, q 17.62 -43, i 17.79 -40.13, k 17.71 -39.03, l 17.56 -37.1",
                  "b-d d-p d-s s-a a-t t-e e-m m-z z-h h-q q-i i-k k-l"),
    "sagitario": ("e 18.4 -34.38, d 18.35 -29.83, l 18.47 -25.42, f 18.76 -26.99, s 18.92 -26.3, t 19.12 -27.67, z 19.04 -29.88, g 18.1 -30.42, h 18.29 -36.76",
                  "e-d d-l l-f f-s s-t t-z z-e g-d g-e f-z f-d e-h"),
    "capricornio": ("a 20.3 -12.54, b 20.35 -14.78, p 20.77 -25.27, o 20.86 -26.92, z 21.44 -22.41, d 21.78 -16.13, g 21.67 -16.66, i 21.37 -16.83, t 21.1 -17.23",
                    "a-b b-p p-o o-z z-d d-g g-i i-t t-b"),
    "aquario": ("e 20.79 -9.5, b 21.53 -5.57, a 22.1 -.32, g 22.36 -1.39, z 22.48 -.02, h 22.59 -.12, t 22.28 -7.78, l 22.88 -7.58, p 23.26 -9.09, d 22.91 -15.82, i 22.11 -13.87",
                "e-b b-a a-g g-z z-h a-t t-l l-p p-d b-i"),
    "peixes": ("t 25.19 30.09, f 25.23 24.58, h 25.52 15.35, o 25.76 9.16, a 26.03 2.76, n 25.69 5.49, e 25.05 7.89, d 24.81 7.59, w 23.99 6.86, i 23.67 5.63, q 23.47 6.38, g 23.29 3.28, k 23.45 1.26, l 23.7 1.78",
               "t-f f-h h-o o-a a-n n-e e-d d-w w-i i-q q-g g-k k-l l-i"),
}


def projetar(estrelas):
    """Projeção estereográfica em torno do centro da constelação, como em um mapa do céu."""
    angulos = {nome: (ar * pi / 12, radians(dec)) for nome, (ar, dec) in estrelas.items()}
    x, y, z = (sum(e) for e in zip(*((cos(d) * cos(a), cos(d) * sin(a), sin(d)) for a, d in angulos.values())))
    a0, d0 = atan2(y, x), atan2(z, hypot(x, y))
    pontos = {}
    for nome, (a, d) in angulos.items():
        escala = 1 + sin(d0) * sin(d) + cos(d0) * cos(d) * cos(a - a0)
        pontos[nome] = (-cos(d) * sin(a - a0) / escala, -(cos(d0) * sin(d) - sin(d0) * cos(d) * cos(a - a0)) / escala)
    return pontos


def enquadrar(pontos):
    xs, ys = zip(*pontos.values())
    escala = min((LARGURA - 2 * MARGEM) / (max(xs) - min(xs)), (ALTURA - 2 * MARGEM) / (max(ys) - min(ys)))
    meio_x, meio_y = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    return {
        nome: (round(LARGURA / 2 + (x - meio_x) * escala, 1), round(ALTURA / 2 + (y - meio_y) * escala, 1))
        for nome, (x, y) in pontos.items()
    }


def desenhar(estrelas, linhas):
    posicoes = {}
    for estrela in estrelas.split(", "):
        nome, ar, dec = estrela.split()
        posicoes[nome] = (float(ar), float(dec))
    pontos = enquadrar(projetar(posicoes))
    return {
        "linhas": [[*pontos[a], *pontos[b]] for a, b in (linha.split("-") for linha in linhas.split())],
        "estrelas": [[*ponto, 3.4 if n == 0 else 2.2] for n, ponto in enumerate(pontos.values())],
    }


if __name__ == "__main__":
    destino = Path(__file__).resolve().parent.parent / "data" / "constelacoes.json"
    desenhos = {nome: desenhar(*dados) for nome, dados in ESTRELAS.items()}
    destino.write_text(json.dumps(desenhos, separators=(",", ":")) + "\n", encoding="utf-8")
    print(len(desenhos), "constelações em", destino.name)

"""Busca por palavras com BM25: acerta nomes próprios, como Shiryu ou Mizar."""
import math
import re
import unicodedata
from collections import Counter

# Palavras que aparecem em quase toda pergunta e não ajudam a achar o trecho.
VAZIAS = set(
    "a o as os um uma uns umas de do da dos das em no na nos nas por pelo pela pelos pelas para pra com sem "
    "e ou que quem qual quais quando onde como porque se ao aos sobre entre "
    "foi foram era eram ser sao esta tem ter teve ha seu sua seus suas ele ela eles elas isso esse essa "
    "me fale explique conte diga chama nome cavaleiro cavaleiros zodiaco saint seiya cdz anime serie".split()
) - {"seiya"}


def normalizar(texto):
    """Minúsculas, sem acento, sem plural simples."""
    texto = unicodedata.normalize("NFD", texto.lower()).encode("ascii", "ignore").decode()
    palavras = []
    for palavra in re.findall(r"[a-z0-9]+", texto):
        if palavra in VAZIAS:
            continue
        palavras.append(palavra[:-1] if len(palavra) > 4 and palavra.endswith("s") else palavra)
    return palavras


class BuscaPorPalavras:
    K1, B, PESO_TITULO = 1.2, 0.75, 3

    def __init__(self, trechos):
        self.contagens = [
            Counter(normalizar(t.texto) + normalizar(t.titulo) * self.PESO_TITULO) for t in trechos
        ]
        self.tamanhos = [sum(c.values()) for c in self.contagens]
        self.media = sum(self.tamanhos) / len(self.tamanhos)
        em_quantos = Counter(p for c in self.contagens for p in c)
        total = len(trechos)
        self.raridade = {p: math.log(1 + (total - n + 0.5) / (n + 0.5)) for p, n in em_quantos.items()}

    def pontuar(self, pergunta):
        """Uma nota por trecho; zero quando nenhuma palavra coincide."""
        palavras = [p for p in set(normalizar(pergunta)) if p in self.raridade]
        notas = []
        for contagem, tamanho in zip(self.contagens, self.tamanhos):
            ajuste = self.K1 * (1 - self.B + self.B * tamanho / self.media)
            notas.append(sum(
                self.raridade[p] * contagem[p] * (self.K1 + 1) / (contagem[p] + ajuste) for p in palavras
            ))
        return notas

"""Junta a busca por palavras e a busca por significado."""
from rag.conhecimento import carregar
from rag.palavras import BuscaPorPalavras
from rag.significado import BuscaPorSignificado


def posicoes(notas):
    ordem = sorted(range(len(notas)), key=lambda i: -notas[i])
    return {indice: lugar for lugar, indice in enumerate(ordem, 1)}


def combinar(notas_palavras, notas_significado, k=10):
    """Reciprocal Rank Fusion: soma as posições, já que as notas têm escalas diferentes."""
    por_palavras, por_significado = posicoes(notas_palavras), posicoes(notas_significado)
    return [
        (1 / (k + por_palavras[i]) if notas_palavras[i] > 0 else 0) + 1 / (k + por_significado[i])
        for i in range(len(notas_palavras))
    ]


class Busca:
    def __init__(self):
        self.trechos = carregar()
        self.palavras = BuscaPorPalavras(self.trechos)
        self.significado = BuscaPorSignificado(self.trechos)

    def pontuar(self, pergunta):
        return combinar(self.palavras.pontuar(pergunta), self.significado.pontuar(pergunta))

    def buscar(self, pergunta, quantos=4):
        notas = self.pontuar(pergunta)
        melhores = sorted(range(len(notas)), key=lambda i: -notas[i])[:quantos]
        return [self.trechos[i] for i in melhores]

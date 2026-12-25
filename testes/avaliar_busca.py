"""Mede em quantas perguntas o trecho certo aparece entre os primeiros."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

from rag.conhecimento import carregar
from rag.palavras import BuscaPorPalavras


def posicao(notas, trechos, esperados):
    ordem = sorted(range(len(trechos)), key=lambda i: -notas[i])
    return next(n for n, i in enumerate(ordem, 1) if trechos[i].titulo in esperados)


if __name__ == "__main__":
    trechos = carregar()
    casos = json.loads((Path(__file__).parent / "perguntas.json").read_text(encoding="utf-8"))
    busca = BuscaPorPalavras(trechos)
    posicoes = [posicao(busca.pontuar(c["pergunta"]), trechos, c["trechos"]) for c in casos]
    for caso, p in zip(casos, posicoes):
        if p > 1:
            print(f"  {p}º lugar: {caso['pergunta']}")
    print(f"{len(trechos)} trechos, {len(casos)} perguntas")
    for k in (1, 3, 4):
        print(f"certo entre os {k} primeiros: {sum(p <= k for p in posicoes)}/{len(casos)}")

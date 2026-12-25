"""Mede em quantas perguntas o trecho certo aparece entre os primeiros."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

from rag.busca import Busca, posicoes

CASOS = json.loads((Path(__file__).parent / "perguntas.json").read_text(encoding="utf-8"))


def avaliar(pontuar, trechos):
    """Melhor posição de um trecho certo, para cada pergunta."""
    resultado = []
    for caso in CASOS:
        lugares = posicoes(pontuar(caso["pergunta"]))
        resultado.append(min(lugares[i] for i, t in enumerate(trechos) if t.titulo in caso["trechos"]))
    return resultado


if __name__ == "__main__":
    busca = Busca()
    print(f"{len(busca.trechos)} trechos, {len(CASOS)} perguntas\n")
    print("busca          1º   até 3º   até 4º")
    for nome, pontuar in (
        ("palavras", busca.palavras.pontuar),
        ("significado", busca.significado.pontuar),
        ("as duas", busca.pontuar),
    ):
        lugares = avaliar(pontuar, busca.trechos)
        print(f"{nome:<13}" + "".join(f"{sum(p <= k for p in lugares):>4}{'':>4}" for k in (1, 3, 4)))
    print()
    for caso, lugar in zip(CASOS, lugares):
        if lugar > 4:
            print(f"  {lugar}º lugar: {caso['pergunta']}")

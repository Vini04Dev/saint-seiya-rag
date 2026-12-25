"""Mostra as respostas do modelo e mede acerto e tempo. Uso: avaliar_respostas.py [inicio] [fim]"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

from rag.busca import Busca
from rag.llm import NAO_ENCONTREI, Gerador

CASOS = json.loads((Path(__file__).parent / "perguntas.json").read_text(encoding="utf-8"))
# Perguntas sem resposta na base: o certo é admitir que não encontrou.
CASOS += [
    {"pergunta": p, "resposta": NAO_ENCONTREI}
    for p in ("quem é Naruto?", "qual é a capital da França?", "qual é a comida favorita de Shiryu?")
]

if __name__ == "__main__":
    inicio, fim = (int(n) for n in (sys.argv[1:3] or (0, len(CASOS))))
    busca, gerador = Busca(), Gerador()
    "".join(gerador.responder("aquecimento", busca.buscar("Seiya")))  # a primeira geração é mais lenta
    casos, certas, tempos = CASOS[inicio:fim], 0, []
    for caso in casos:
        comeco = time.perf_counter()
        resposta = "".join(gerador.responder(caso["pergunta"], busca.buscar(caso["pergunta"]))).strip()
        tempos.append(time.perf_counter() - comeco)
        # "Não encontrei" só vale quando a base realmente não tem a resposta.
        desistiu = NAO_ENCONTREI in resposta and caso["resposta"] != NAO_ENCONTREI
        certa = caso["resposta"].lower() in resposta.lower() and not desistiu
        certas += certa
        print(f"{'ok ' if certa else 'ERRO'} {tempos[-1]:4.1f}s  {caso['pergunta']}\n       {resposta}", flush=True)
    print(f"\n{certas}/{len(casos)} certas, {sum(tempos) / len(tempos):.1f}s em média ({gerador.dispositivo})")

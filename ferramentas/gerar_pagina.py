"""Gera a versão do GitHub Pages, com respostas gravadas do RAG: python ferramentas/gerar_pagina.py <pasta>

O RAG precisa de um modelo rodando, e o Pages só guarda arquivos. Por isso cada pergunta passa antes
pelo RAG de verdade, neste computador, e a página mostra o que ele respondeu.
"""
import json
import re
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from app import app  # noqa: E402


def gravar(cliente, pergunta):
    """A resposta inteira do RAG, com as mesmas partes que o site recebe."""
    dados = {"pergunta": pergunta, "texto": ""}
    linhas = cliente.post("/ask", json={"question": pergunta}).get_data(as_text=True).splitlines()
    for parte in map(json.loads, linhas):
        dados["texto"] += parte.pop("texto", "")
        dados |= parte
    if dados["imagem"]:
        dados["imagem"] = dados["imagem"].lstrip("/")
    return dados


def adaptar(pagina):
    """O Pages publica em uma subpasta, então os endereços dos arquivos precisam ser relativos."""
    pagina = re.sub(r"""(["'])/static/""", r"\1static/", pagina)
    return pagina.replace("<body", '<body data-respostas="respostas.json"', 1)


def main(pasta):
    pasta = Path(pasta)
    cliente = app.test_client()
    pagina = cliente.get("/").get_data(as_text=True)
    perguntas = re.findall(r'data-pergunta="([^"]+)"', pagina)
    testes = json.loads((RAIZ / "testes" / "perguntas.json").read_text(encoding="utf-8"))
    perguntas += [t["pergunta"][0].upper() + t["pergunta"][1:] for t in testes]
    unicas = {p.casefold(): p for p in reversed(perguntas)}  # a grafia da página vale mais

    pasta.mkdir(parents=True, exist_ok=True)
    shutil.copytree(app.static_folder, pasta / "static", dirs_exist_ok=True)
    (pasta / "index.html").write_text(adaptar(pagina), encoding="utf-8")
    (pasta / ".nojekyll").touch()
    respostas = [gravar(cliente, p) for p in reversed(unicas.values())]
    (pasta / "respostas.json").write_text(json.dumps(respostas, ensure_ascii=False), encoding="utf-8")
    print(f"{len(respostas)} respostas gravadas em {pasta}")


if __name__ == "__main__":
    main(sys.argv[1])

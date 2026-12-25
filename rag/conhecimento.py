"""Lê os textos de conhecimento/ e divide em trechos."""
import re
from dataclasses import dataclass
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "conhecimento"


@dataclass(frozen=True)
class Trecho:
    fonte: str      # arquivo de origem, ex.: personagens/asgard.md
    documento: str  # título do arquivo
    titulo: str     # título da seção
    texto: str

    @property
    def completo(self):
        """Texto com os títulos, para a busca e o modelo saberem do que se trata."""
        return f"{self.documento} - {self.titulo}\n{self.texto}"


def dividir(conteudo, fonte):
    """Cada seção (##) vira um trecho: o assunto nunca é cortado no meio."""
    documento = re.search(r"^# (.+)$", conteudo, re.M).group(1).strip()
    trechos = []
    for secao in re.split(r"^## ", conteudo, flags=re.M)[1:]:
        titulo, _, texto = secao.partition("\n")
        trechos.append(Trecho(fonte, documento, titulo.strip(), " ".join(texto.split())))
    return trechos


def carregar(pasta=PASTA):
    trechos = []
    for arquivo in sorted(pasta.rglob("*.md")):
        fonte = arquivo.relative_to(pasta).as_posix()
        trechos.extend(dividir(arquivo.read_text(encoding="utf-8"), fonte))
    return trechos

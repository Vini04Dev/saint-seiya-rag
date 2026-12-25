"""Busca por significado: acha o trecho mesmo quando a pergunta usa outras palavras."""
import hashlib
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from rag.modelos import local_ou_remoto

MODELO = "intfloat/multilingual-e5-small"
PASTA_INDICE = Path(__file__).resolve().parent.parent / "indice"


class BuscaPorSignificado:
    def __init__(self, trechos):
        self.modelo = SentenceTransformer(local_ou_remoto(MODELO), device="cpu")
        self.vetores = self._indexar([t.completo for t in trechos])

    def _indexar(self, textos):
        """Guarda os vetores em disco e só recalcula quando algum texto muda."""
        chave = hashlib.sha256("\0".join([MODELO, *textos]).encode()).hexdigest()[:16]
        arquivo = PASTA_INDICE / f"{chave}.npy"
        if arquivo.exists():
            return np.load(arquivo)
        # O e5 foi treinado com estes prefixos para separar textos de perguntas.
        vetores = self.modelo.encode([f"passage: {t}" for t in textos], normalize_embeddings=True)
        PASTA_INDICE.mkdir(exist_ok=True)
        np.save(arquivo, vetores)
        return vetores

    def pontuar(self, pergunta):
        """Semelhança de cosseno entre a pergunta e cada trecho."""
        vetor = self.modelo.encode(f"query: {pergunta}", normalize_embeddings=True)
        return (self.vetores @ vetor).tolist()

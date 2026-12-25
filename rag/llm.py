"""Escreve a resposta com um modelo pequeno, carregado direto pelo Python."""
from threading import Lock, Thread

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer

from rag.modelos import local_ou_remoto

MODELO = "Qwen/Qwen2.5-1.5B-Instruct"
NAO_ENCONTREI = "Não encontrei essa informação na base de conhecimento."

INSTRUCOES = f"""Você é um especialista em Os Cavaleiros do Zodíaco (Saint Seiya).
Responda à pergunta usando somente os trechos fornecidos.
- Responda em português do Brasil, em no máximo duas frases curtas, começando pela resposta direta.
- Copie nomes de personagens, golpes e lugares exatamente como estão nos trechos.
- Não acrescente nada que não esteja escrito nos trechos, nem comentários seus.
- Se os trechos não responderem à pergunta, escreva apenas: {NAO_ENCONTREI}"""


def montar_mensagens(pergunta, trechos):
    contexto = "\n\n".join(f"[{n}] {t.completo}" for n, t in enumerate(trechos, 1))
    return [
        {"role": "system", "content": INSTRUCOES},
        {"role": "user", "content": f"Trechos:\n{contexto}\n\nPergunta: {pergunta}"},
    ]


class Gerador:
    def __init__(self):
        self.dispositivo = "cuda" if torch.cuda.is_available() else "cpu"
        origem = local_ou_remoto(MODELO)
        self.tokenizador = AutoTokenizer.from_pretrained(origem)
        self.modelo = AutoModelForCausalLM.from_pretrained(origem, dtype=torch.bfloat16).to(self.dispositivo)
        self.trava = Lock()  # uma resposta por vez

    def responder(self, pergunta, trechos):
        """Entrega a resposta aos poucos, conforme o modelo escreve."""
        entrada = self.tokenizador.apply_chat_template(
            montar_mensagens(pergunta, trechos),
            add_generation_prompt=True, return_tensors="pt", return_dict=True,
        ).to(self.dispositivo)
        saida = TextIteratorStreamer(self.tokenizador, skip_prompt=True, skip_special_tokens=True)
        # do_sample=False: a mesma pergunta gera sempre a mesma resposta.
        opcoes = dict(
            **entrada, streamer=saida, max_new_tokens=220,
            do_sample=False, temperature=None, top_p=None, top_k=None,
        )
        with self.trava:
            tarefa = Thread(target=self.modelo.generate, kwargs=opcoes, daemon=True)
            tarefa.start()
            yield from saida
            tarefa.join()

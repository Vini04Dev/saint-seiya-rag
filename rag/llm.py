# ==============================
# IMPORTAÇÕES
# ==============================
import json
import requests
from typing import List

# ==============================
# CONFIGURAÇÕES DO MODELO
# ==============================
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3"

# ==============================
# FUNÇÃO: MONTAR PROMPT
# ==============================
def montar_prompt(contexto: str, pergunta: str, historico: List[str] = None) -> str:
    """
    Monta o prompt enviado ao modelo.

    Parâmetros:
    - contexto: textos recuperados pelo RAG
    - pergunta: pergunta do usuário
    - historico: histórico da conversa

    Retorna:
    - prompt completo com instruções + contexto + pergunta
    """

    historico_formatado = ""
    if historico:
        historico_formatado = "\n".join(historico)

    # ==============================
    # PROMPT (ENGENHARIA DE PROMPT)
    # FIX: Prompt completo, claro e restritivo para evitar alucinações
    # ==============================
    prompt = f"""Você é um assistente de Saint Seiya. Use APENAS o texto abaixo para responder.

TEXTO:
{contexto}

REGRAS:
- Responda em português
- Use APENAS informações do TEXTO acima
- Se a resposta estiver no TEXTO, responda diretamente e com precisão
- Se não estiver no TEXTO, diga: "Não encontrei essa informação."
- NUNCA invente nomes, personagens ou fatos
- Seja direto e conciso

PERGUNTA: {pergunta}
RESPOSTA:"""
    return prompt


# ==============================
# FUNÇÃO: GERAR RESPOSTA (SEM STREAMING)
# ==============================
def gerar_resposta(contexto: str, pergunta: str, historico: List[str] = None) -> str:
    """
    Envia o prompt para o modelo via Ollama e retorna a resposta completa.
    """
    prompt = montar_prompt(contexto, pergunta, historico)

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.2,  # baixa criatividade → menos alucinação
                "top_p": 0.9,
                "num_ctx": 4096      # contexto suficiente para o RAG
            }
        }
    )

    response.raise_for_status()
    return response.json()["response"].strip()


# ==============================
# FUNÇÃO: GERAR RESPOSTA STREAM
# FIX: removido num_predict=100 (limitava a 100 tokens → respostas truncadas/ruins)
#      adicionado temperature e num_ctx iguais ao do professor
# ==============================
def gerar_resposta_stream(contexto, pergunta, historico=None):
    """
    Gera a resposta do LLM em modo streaming (token por token).
    """
    prompt = montar_prompt(contexto, pergunta, historico)

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": True,
            "options": {
                "temperature": 0.2,  # FIX: era 0.1, mantido baixo para precisão
                "top_p": 0.9,        # FIX: adicionado para controle de diversidade
                "num_ctx": 4096      # FIX: era ausente → modelo usava contexto padrão menor
                # FIX: REMOVIDO num_predict: 100 → limitava respostas a ~100 tokens
                #      causando respostas incompletas e comportamento estranho do modelo
            }
        },
        stream=True
    )

    for line in response.iter_lines():
        if line:
            try:
                chunk = json.loads(line)
                texto = chunk.get("response", "")
                if texto:
                    yield texto
            except json.JSONDecodeError:
                continue

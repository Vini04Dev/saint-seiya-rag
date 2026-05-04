# ==============================
# IMPORTAÇÕES
# ==============================
import os
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from pypdf import PdfReader

# ==============================
# CONFIGURAÇÕES DE CAMINHOS
# ==============================
DATA_PATH = "data/seiya_conhecimento.txt"
DOCS_FOLDER = "documentos"
INDEX_PATH = "rag/index.faiss"
DOCS_PATH = "rag/docs.npy"

# ==============================
# MODELO DE EMBEDDINGS
# ==============================
print("Carregando modelo de embeddings...")
model = SentenceTransformer("all-MiniLM-L6-v2")
print("Modelo carregado!")


# ==============================
# FUNÇÃO: DIVIDIR TEXTO EM BLOCOS
# FIX: tamanho era 300, sobreposição era 30 → contexto pobre e fragmentado
#      agora: tamanho=800, sobreposição=150 (igual ao professor e colega)
# ==============================
def dividir_em_blocos(texto, tamanho=800, sobreposicao=150):
    """
    Divide texto em blocos menores (chunks) com sobreposição.

    Por quê?
    - Modelos têm limite de tokens
    - Evita cortar contexto importante no meio de uma informação
    - Melhora qualidade da busca semântica (RAG)

    Parâmetros:
    - tamanho: tamanho de cada bloco em caracteres (FIX: era 300, agora 800)
    - sobreposicao: texto repetido entre blocos para preservar contexto (FIX: era 30, agora 150)
    """
    blocos = []
    passo = tamanho - sobreposicao

    for i in range(0, len(texto), passo):
        bloco = texto[i:i+tamanho]
        if bloco.strip():
            blocos.append(bloco.strip())

    return blocos


# ==============================
# FUNÇÃO: EXTRAIR TEXTO DE PDF
# ==============================
def extrair_texto_pdf(caminho):
    """
    Lê um arquivo PDF e extrai todo o texto.
    """
    try:
        reader = PdfReader(caminho)
        texto = ""
        for pagina in reader.pages:
            conteudo = pagina.extract_text()
            if conteudo:
                texto += conteudo + "\n"
        return texto
    except Exception as e:
        print(f"Erro ao ler PDF {caminho}: {e}")
        return ""


# ==============================
# CARREGAMENTO DE DOCUMENTOS TXT
# ==============================
def load_txt_documents():
    """
    Carrega documentos do arquivo TXT principal e divide em blocos.
    """
    docs = []
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            texto = f.read()
            docs.extend(dividir_em_blocos(texto))
        print(f"TXT carregado: {len(docs)} blocos")
    else:
        print(f"Arquivo TXT não encontrado: {DATA_PATH}")
    return docs


# ==============================
# CARREGAMENTO DE DOCUMENTOS PDF
# ==============================
def load_pdf_documents():
    """
    Lê todos os PDFs da pasta e transforma em blocos de texto.
    """
    docs = []
    if not os.path.exists(DOCS_FOLDER):
        os.makedirs(DOCS_FOLDER, exist_ok=True)
        print(f"Pasta '{DOCS_FOLDER}' criada (vazia).")
        return docs

    for arquivo in os.listdir(DOCS_FOLDER):
        if arquivo.endswith(".pdf"):
            caminho = os.path.join(DOCS_FOLDER, arquivo)
            print(f"Carregando PDF: {arquivo}")
            texto = extrair_texto_pdf(caminho)
            if texto:
                blocos = dividir_em_blocos(texto)
                docs.extend(blocos)
                print(f"  → {len(blocos)} blocos extraídos")

    return docs


# ==============================
# CRIAÇÃO DO VECTORSTORE (FAISS)
# ==============================
def create_vectorstore():
    """
    Cria ou carrega um índice vetorial FAISS.

    Fluxo:
    1. Verifica se já existe índice salvo em disco
    2. Se sim → carrega (mais rápido na inicialização)
    3. Se não → cria novo índice com os documentos
    """

    # ==============================
    # CARREGAMENTO DO ÍNDICE EXISTENTE
    # ==============================
    if os.path.exists(INDEX_PATH) and os.path.exists(DOCS_PATH):
        print("Carregando índice FAISS existente...")
        index = faiss.read_index(INDEX_PATH)
        docs = np.load(DOCS_PATH, allow_pickle=True).tolist()
        print(f"Índice carregado: {len(docs)} blocos")
        return index, docs

    # ==============================
    # CRIAÇÃO DE NOVO ÍNDICE
    # ==============================
    print("Criando novo índice vetorial...")
    docs = []
    docs.extend(load_txt_documents())
    docs.extend(load_pdf_documents())

    if not docs:
        raise ValueError(
            "Nenhum documento encontrado! "
            f"Verifique se '{DATA_PATH}' existe ou se há PDFs em '{DOCS_FOLDER}/'."
        )

    print(f"Total de blocos para indexar: {len(docs)}")

    # ==============================
    # GERAÇÃO DE EMBEDDINGS
    # ==============================
    embeddings = model.encode(
        docs,
        convert_to_numpy=True,
        show_progress_bar=True
    )

    dimension = embeddings.shape[1]

    # ==============================
    # CRIAÇÃO DO ÍNDICE FAISS
    # ==============================
    # IndexFlatL2 → distância euclidiana (L2), adequado para busca semântica
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings)

    # ==============================
    # SALVAMENTO EM DISCO
    # ==============================
    os.makedirs("rag", exist_ok=True)
    faiss.write_index(index, INDEX_PATH)
    np.save(DOCS_PATH, docs)
    print("Índice FAISS criado e salvo com sucesso!")

    return index, docs


# ==============================
# FUNÇÃO DE BUSCA (RETRIEVAL)
# FIX: top_k padrão era 3 (e chamado com top_k=1 no app.py)
#      agora o padrão é 4, igual ao professor e colega
# ==============================
def retrieve(query, index, docs, top_k=4):
    """
    Retorna os blocos mais relevantes para uma consulta.

    Parâmetros:
    - query: pergunta do usuário
    - index: índice FAISS
    - docs: lista de blocos de texto
    - top_k: quantidade de resultados a retornar (FIX: era 1 no app.py, agora 4)
    """
    if not docs or index.ntotal == 0:
        print("Aviso: índice vazio ou sem documentos.")
        return []

    # Gera embedding da pergunta
    query_embedding = model.encode([query], convert_to_numpy=True)

    # Busca os top_k mais próximos no índice
    distances, indices = index.search(query_embedding, min(top_k, len(docs)))

    # Retorna os textos correspondentes
    resultados = []
    for i in indices[0]:
        if i < len(docs):
            resultados.append(docs[i])

    return resultados

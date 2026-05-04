from flask import Flask, render_template, request, Response
from rag.vectorstore import create_vectorstore, retrieve
from rag.llm import gerar_resposta_stream

app = Flask(__name__)

print("\n" + "="*50)
print("🚀 SAINT SEIYA IA")
print("="*50)

index, docs = create_vectorstore()
print(f"✅ {len(docs)} documentos")
print("="*50 + "\n")

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json()
    question = data.get("question", "").strip()
    
    if not question:
        return Response("Pergunta vazia", status=400)
    
    print(f"\n📨 {question}")
    
    try:
        resultados = retrieve(question, index, docs, top_k=4)
        contexto = "\n\n---\n\n".join(resultados)
        print(f"✅ {len(resultados)} blocos")
    except Exception as e:
        print(f"Erro: {e}")
        contexto = ""
    
    def gerar():
        for chunk in gerar_resposta_stream(contexto, question):
            yield chunk
    
    return Response(gerar(), mimetype="text/plain")

if __name__ == "__main__":
    app.run(debug=True, port=5000)

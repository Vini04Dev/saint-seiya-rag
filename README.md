# Saint Seiya RAG

A question-answering assistant about *Saint Seiya (Knights of the Zodiac)*, the manga and anime by Masami Kurumada. It searches a knowledge base for the relevant passages, and a small language model running on your own computer writes the answer from them. No API key and no external AI service.

<img src="docs/preview.gif" width="800" alt="Scrolling the home page turns the five Bronze Saints into silhouettes of light that rise and disappear. Then the assistant answers why Shiryu went blind, with the consulted passages available below the answer">

The interface, the knowledge base and the answers are in Brazilian Portuguese.

**[Open the page](https://vini04dev.github.io/saint-seiya-rag/)** to browse it with answers recorded from the real RAG. To ask anything you want, run the project on your computer.

## How it works

```mermaid
flowchart TB
    Q[Question] --> B[BM25<br>exact words]
    Q --> E[multilingual-e5-small<br>meaning]
    K[(98 passages)] --> B
    K --> E
    B --> F[Reciprocal Rank Fusion]
    E --> F
    F -->|top 4 passages| L[Qwen2.5-1.5B-Instruct]
    L --> A[Answer, streamed<br>with its sources]
```

- **One subject per passage.** The knowledge base is written in Markdown, and each section becomes one passage, so no subject is cut in half.
- **Two searches, one ranking.** BM25, written from scratch, finds proper names such as *Mizar* or *Shiryu*. Embeddings find passages that say the same thing in other words. Reciprocal Rank Fusion combines the two by position, since their scores use different scales.
- **Answers only from the passages.** The model is told to use only what was retrieved and to say so when the answer is not there. Every answer lets you open the four passages it was based on.
- **GPU first, CPU as fallback.** The model runs on an NVIDIA GPU when there is one. The embeddings are saved to disk and recalculated only when a text changes.

## Results

Measured with the questions in [`testes/perguntas.json`](testes/perguntas.json), which come with the expected answers.

| Search | Right passage in 1st place | In the top 3 | In the top 4 |
|---|---|---|---|
| Words only | 17 of 24 | 22 | 23 |
| Meaning only | 19 of 24 | 23 | 23 |
| **Both combined** | **19 of 24** | **23** | **24** |

With the generated answers, **24 of 27** were correct, including three questions the knowledge base cannot answer, where the right reply is to admit it. The average time was 0.8 s on an RTX 5070 Laptop GPU. An answer counts as correct when it contains the expected term.

### Limitations

Search finds the right passage more often than the model reads it well. With 1.5 billion parameters, it sometimes swaps who did what in a fight, or gives up on a question whose answer was in the passages. Small changes in the wording also matter: with the first letter capitalized, the same questions score 23 of 27 instead of 24. That is why the sources are always one click away.

## Running

Tested with Python 3.14 on Windows 11. The first run downloads about 3.4 GB of models from Hugging Face; after that, the assistant works offline.

```bash
git clone https://github.com/Vini04Dev/saint-seiya-rag.git
cd saint-seiya-rag
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5000.

On Windows, `pip` installs the CPU version of PyTorch. To use an NVIDIA GPU, run this before installing the requirements:

```bash
pip install torch==2.16.0 --index-url https://download.pytorch.org/whl/cu132
```

| Command | Purpose |
|---|---|
| `python testes/avaliar_busca.py` | Measures the search |
| `python testes/avaliar_respostas.py` | Measures the answers and their time |

## Code

| Path | Contents |
|---|---|
| `conhecimento/` | Knowledge base, by saga, character, universe and work |
| `rag/palavras.py` | BM25 search |
| `rag/significado.py` | Embedding search and its index |
| `rag/busca.py` | Combines the two searches |
| `rag/llm.py` | Prompt and answer generation |
| `app.py` | Flask server, which streams the answer |
| `templates/`, `static/` | Page, in plain HTML, CSS and JavaScript |
| `testes/` | Questions and evaluation scripts |

## Background and credits

It started in May 2026 as an assignment for the Intelligent Systems Topics course, built on base code provided by the professor, with FAISS and Ollama. In December, the search, the knowledge base, the answer generation and the page were rewritten, and the evaluation was added.

- *Saint Seiya*, its characters and artwork: Masami Kurumada and Toei Animation
- Models: [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) and [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small)

Made by [Vinícius Santos](https://github.com/Vini04Dev).

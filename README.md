# ⚖️ Contract Ghostwriter (Local — No API Key)

AI contract risk analyser that runs **100% on your computer**.
No OpenAI. No API key. No internet needed after setup.

---

## How It Works

```
Your PDF/TXT
    ↓
Extract paragraphs (PyPDF2)
    ↓
Detect clauses (Ollama local LLM)
    ↓
Embed benchmarks → FAISS (sentence-transformers, local)
    ↓
Score each clause with RAG (Ollama local LLM)
    ↓
Rewrite top risky clauses (Ollama local LLM)
    ↓
Markdown report
```

---

## Step 1 — Install Ollama

Ollama runs AI models locally on your computer.

**Windows / Mac:**
1. Go to https://ollama.com
2. Click Download
3. Install it (like any normal app)

**Linux:**
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

---

## Step 2 — Download a Model

Open a terminal and run:

```bash
ollama pull mistral
```

This downloads the Mistral 7B model (~4 GB). One time only.

Other options (pick one):
```bash
ollama pull llama3       # Meta's LLaMA 3 — very capable
ollama pull phi3         # Microsoft Phi-3 — lightweight, fast
ollama pull gemma2       # Google Gemma 2
```

---

## Step 3 — Set Up the Project

```bash
# 1. Unzip and enter the folder
unzip contract_ghostwriter_local.zip
cd contract_ghostwriter_local

# 2. Create a virtual environment
python -m venv venv

# 3. Activate it
source venv/bin/activate       # Mac / Linux
venv\Scripts\activate          # Windows

# 4. Install dependencies
pip install -r requirements.txt
```

The first run downloads the embedding model (~90 MB). After that it's cached.

---

## Step 4 — Run It

### Web UI (recommended)
```bash
# In one terminal: make sure Ollama is running
ollama serve

# In another terminal (with venv activated):
streamlit run app.py
```
Open http://localhost:8501 in your browser.

### Command Line
```bash
python main.py --file my_contract.pdf
python main.py --file my_contract.pdf --model llama3 --rewrites 5
```

---

## CLI Options

| Flag | Default | Description |
|------|---------|-------------|
| `--file` | required | Path to .pdf or .txt |
| `--model` | mistral | Ollama model name |
| `--rewrites` | 3 | Top-N clauses to rewrite |
| `--output` | auto (.md) | Save report to path |

---

## System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| RAM | 8 GB | 16 GB |
| Storage | 6 GB (model) | 10 GB |
| CPU | Any modern | 8+ cores |
| GPU | Not needed | Speeds things up |

---

## Troubleshooting

**"Connection refused" error:**
→ Ollama isn't running. Open a terminal and run: `ollama serve`

**Very slow analysis:**
→ Normal on first run (model loading). Switch to `phi3` for faster speed.

**"model not found" error:**
→ Run `ollama pull mistral` first.

**Scanned PDF — no text extracted:**
→ The PDF is an image. Convert it with Adobe Acrobat or smallpdf.com first.

**`ModuleNotFoundError`:**
→ Make sure your venv is activated and you ran `pip install -r requirements.txt`

---

## Privacy

Everything runs on your machine. Your contract never leaves your computer.

# NSF Grant Advisor

Local AI feedback on grant proposals, grounded in real NSF award data.
Runs entirely on your machine — no cloud, no Docker.

**NEW**: Now deployable to the cloud for free! See [DEPLOYMENT.md](DEPLOYMENT.md)

---

## Quick Start (Local with Ollama)

### 1. Install Ollama and pull the model

Download from https://ollama.com, then:

```bash
ollama pull llama3
ollama pull nomic-embed-text
```

> You can also use `mistral` — just update `OLLAMA_MODEL` in `.env`.

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

> Requires Python 3.9+. Using a virtual environment is recommended:
> ```bash
> python -m venv .venv && source .venv/bin/activate
> pip install -r requirements.txt
> ```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env if needed (defaults work for local Ollama)
```

### 4. Start the app

```bash
./start.sh
```

The app will open automatically at `http://localhost:3000`

### 5. Ingest the dataset (first run only)

Click **"Ingest Dataset"** in the app. This embeds all NSF JSON files into
ChromaDB. It only needs to run once — subsequent runs skip already-ingested
records automatically.

### 6. Analyze a proposal

Drag and drop a grant proposal PDF onto the upload zone, then click
**"Analyze Proposal"**. The AI review will appear in 1–3 minutes depending
on your hardware.

---

## Cloud Deployment (Free)

Want to deploy this app to the cloud? See **[DEPLOYMENT.md](DEPLOYMENT.md)** for:

- ✅ Free deployment to Render.com
- ✅ Uses Groq API (free, faster than local Ollama)
- ✅ No credit card required
- ✅ Persistent ChromaDB storage
- ✅ Step-by-step instructions

---

## Configuration

Edit `.env` to change defaults:

| Variable      | Default                    | Description                        |
|---------------|----------------------------|------------------------------------|
| GROQ_API_KEY  | (none)                     | If set, uses Groq instead of Ollama|
| OLLAMA_URL    | http://localhost:11434     | Ollama server URL (local only)     |
| OLLAMA_MODEL  | llama3                     | Model name for local Ollama        |
| LLM_MODEL     | llama-3.3-70b-versatile    | Model name for Groq API            |
| EMBED_MODEL   | nomic-embed-text           | Embedding model                    |
| DATA_DIR      | 2026                       | Folder containing NSF JSON files   |
| CHROMA_DIR    | chroma_db                  | ChromaDB persistence directory     |

**Automatic Mode Detection:**
- If `GROQ_API_KEY` is set → uses Groq API (cloud)
- If `GROQ_API_KEY` is not set → uses local Ollama

---

## API Endpoints

| Method | Path       | Description                                      |
|--------|------------|--------------------------------------------------|
| GET    | /health    | LLM status + ChromaDB record count               |
| POST   | /ingest    | Embed and store all JSON files from DATA_DIR     |
| POST   | /analyze   | Upload PDF → get AI review + similar awards      |

Interactive docs: http://localhost:8000/docs

---

## Architecture

- **Backend**: FastAPI + ChromaDB + Groq/Ollama
- **Frontend**: Vanilla HTML/JS (no build step)
- **Data**: 1,076 NSF award JSON files (2026 cohort)
- **Embeddings**: Vector search for similar funded proposals
- **LLM**: Two-stage analysis (scoring + feedback)

---

## Development

### Run backend only:
```bash
uvicorn main:app --reload
```

### Run frontend only:
```bash
python3 -m http.server 3000 --directory frontend
```

### Test API:
```bash
curl http://localhost:8000/health
```

---

## Troubleshooting

### "Cannot connect to Ollama"
- Make sure Ollama is running: `ollama serve`
- Check the model is pulled: `ollama list`
- Verify `OLLAMA_URL` in `.env`

### "ChromaDB is empty"
- Click **"Ingest Dataset"** in the app
- Make sure `2026/` folder contains JSON files
- Check `DATA_DIR` path in `.env`

### "Could not parse PDF"
- Ensure the PDF contains extractable text (not scanned images)
- Try a different PDF viewer to verify the file isn't corrupted

### Slow analysis
- Local Ollama depends on your CPU/GPU
- Consider using Groq API for faster inference (see DEPLOYMENT.md)
- Reduce `max_chars` in `_extract_pdf_text()` to analyze fewer pages

---

## License

MIT

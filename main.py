import os
import json
import logging
from pathlib import Path
from typing import List

import httpx
import fitz  # PyMuPDF
import chromadb
from chromadb import Documents, EmbeddingFunction, Embeddings
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Config ────────────────────────────────────────────────────────────────────
# Detect if we're using Groq (cloud) or Ollama (local)
USE_GROQ = os.getenv("GROQ_API_KEY") is not None
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

if USE_GROQ:
    # Cloud deployment with Groq
    LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
    EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
    logger.info(f"🌐 Using Groq API with model: {LLM_MODEL}")
else:
    # Local deployment with Ollama
    OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
    LLM_MODEL = os.getenv("OLLAMA_MODEL", "llama3")
    EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
    logger.info(f"🏠 Using Ollama locally with model: {LLM_MODEL}")

DATA_DIR = Path(os.getenv("DATA_DIR", "2026"))
CHROMA_DIR = os.getenv("CHROMA_DIR", "chroma_db")


# ── Embedding function (Groq or Ollama) ──────────────────────────────────────
class UniversalEmbeddingFunction(EmbeddingFunction):
    """Calls Groq or Ollama for embeddings depending on environment."""

    def __call__(self, input: Documents) -> Embeddings:
        embeddings = []
        
        if USE_GROQ:
            # Use Groq's OpenAI-compatible embeddings API
            with httpx.Client(timeout=120) as client:
                for text in input:
                    resp = client.post(
                        "https://api.groq.com/openai/v1/embeddings",
                        headers={
                            "Authorization": f"Bearer {GROQ_API_KEY}",
                            "Content-Type": "application/json",
                        },
                        json={"model": EMBED_MODEL, "input": text},
                    )
                    resp.raise_for_status()
                    embeddings.append(resp.json()["data"][0]["embedding"])
        else:
            # Use local Ollama
            with httpx.Client(timeout=120) as client:
                for text in input:
                    resp = client.post(
                        f"{OLLAMA_URL}/api/embeddings",
                        json={"model": EMBED_MODEL, "prompt": text},
                    )
                    resp.raise_for_status()
                    embeddings.append(resp.json()["embedding"])
        
        return embeddings


# ── ChromaDB setup (lazy-initialized) ────────────────────────────────────────
_chroma_client = None
_collection    = None


def _get_collection():
    global _chroma_client, _collection
    if _collection is not None:
        return _collection
    _chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    _collection = _chroma_client.get_or_create_collection(
        name="nsf_awards",
        embedding_function=UniversalEmbeddingFunction(),
        metadata={"hnsw:space": "cosine"},
    )
    return _collection


# ── FastAPI app ───────────────────────────────────────────────────────────────
app = FastAPI(title="NSF Grant Advisor")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Prompts ───────────────────────────────────────────────────────────────────

# Call 1: scoring only — short, focused, forces the model to score before explaining
SCORING_SYSTEM = """You are a strict NSF merit reviewer. Your only job right now is to score a grant proposal on two NSF criteria.

NSF INTELLECTUAL MERIT (IM) — score each sub-element 1-5:
  IM-1: Advances knowledge within or across fields
  IM-2: Creative, original, or transformative concepts
  IM-3: Well-reasoned plan with clear success metrics
  IM-4: Team qualifications and track record
  IM-5: Adequate resources (institution or collaborations)

NSF BROADER IMPACTS (BI) — score each sub-element 1-5:
  BI-1: Benefits society or advances desired societal outcomes
  BI-2: Creative or innovative approach to BI activities
  BI-3: Well-reasoned BI plan with an assessment mechanism
  BI-4: Qualifications to execute the BI activities
  BI-5: Resources dedicated to BI activities

Scoring scale:
  5 = Excellent — fully addressed, compelling, no gaps
  4 = Good — well addressed with minor gaps
  3 = Fair — partially addressed, notable gaps
  2 = Weak — minimally addressed, significant gaps
  1 = Poor — not addressed or severely deficient

RULES:
- Do NOT summarize the proposal.
- Do NOT write an introduction.
- Output ONLY the scoring block below, filled in with real scores and one-sentence rationales.
- Be critical and honest. Most proposals have real weaknesses — find them.

Output this exact format:

## Intellectual Merit Score: [AVERAGE]/5

| Sub-element | Score | Rationale |
|---|---|---|
| IM-1: Advances knowledge | [1-5]/5 | [one sentence] |
| IM-2: Originality / transformative potential | [1-5]/5 | [one sentence] |
| IM-3: Plan rigor and success metrics | [1-5]/5 | [one sentence] |
| IM-4: Team qualifications | [1-5]/5 | [one sentence] |
| IM-5: Resource adequacy | [1-5]/5 | [one sentence] |

**IM Verdict:** [one sentence summarizing the overall IM score and the single biggest weakness]

## Broader Impacts Score: [AVERAGE]/5

| Sub-element | Score | Rationale |
|---|---|---|
| BI-1: Societal benefit | [1-5]/5 | [one sentence] |
| BI-2: Innovative BI approach | [1-5]/5 | [one sentence] |
| BI-3: BI plan and assessment | [1-5]/5 | [one sentence] |
| BI-4: Qualifications for BI | [1-5]/5 | [one sentence] |
| BI-5: BI resource adequacy | [1-5]/5 | [one sentence] |

**BI Verdict:** [one sentence summarizing the overall BI score and the single biggest weakness]"""


# Call 2: feedback only — given the scores, write the analysis and recommendations
FEEDBACK_SYSTEM = """You are an expert NSF grant advisor helping a researcher improve their proposal before submission.

You have already been given the IM and BI scores for this proposal. Your job now is to write the detailed feedback sections that explain those scores and tell the author exactly what to change.

NSF evaluates proposals on:
- Intellectual Merit (IM): advancing knowledge, originality, plan rigor, team qualifications, resources
- Broader Impacts (BI): societal benefit, innovative BI approach, BI plan with assessment, BI qualifications, BI resources

RULES:
- Be direct, specific, and critical. Vague feedback is useless.
- Every recommendation must name a specific section of the proposal and say exactly what to add, remove, or rewrite.
- Do NOT re-summarize the proposal content.
- Do NOT repeat the scoring tables — those are already shown above your output.
- Start immediately with the ## Overall Assessment header.

Output these sections in order:

## Overall Assessment
[2-3 sentences: what is the proposal's current competitive position and what are the 1-2 changes that would most improve it? Be direct.]

## What's Working
- [Strength 1: name the proposal section, explain what it does well, and why NSF reviewers respond positively to it]
- [Strength 2: same format]
- [Strength 3: same format]

## What Needs to Change

### Intellectual Merit Gaps
- **[Gap name]:** [What is weak or missing in the proposal] — [Why this specifically lowers the IM score] — [Exactly what to write: which section, what sentence or paragraph to add/change]
- **[Gap name]:** [same format]
- **[Gap name]:** [same format]

### Broader Impacts Gaps
- **[Gap name]:** [What is weak or missing] — [Why this lowers the BI score] — [Exactly what to write or add]
- **[Gap name]:** [same format]
- **[Gap name]:** [same format]

## Revision Checklist
Ordered by impact on review outcome — do these first:

1. **[Edit title]** — [Section to change] — [What to write] — [Why it raises the score]
2. **[Edit title]** — [Section to change] — [What to write] — [Why it raises the score]
3. **[Edit title]** — [Section to change] — [What to write] — [Why it raises the score]
4. **[Edit title]** — [Section to change] — [What to write] — [Why it raises the score]
5. **[Edit title]** — [Section to change] — [What to write] — [Why it raises the score]

## Alignment with Funded Awards
[2-3 sentences: based on the similar funded awards provided, what specific language, framing, or scope shifts would make this proposal fit better with what this NSF program actually funds?]

## Suggested Reframing
[1 paragraph: how should the PI rewrite the opening narrative and key framing to match NSF reviewer expectations? Name specific word choices, structural changes, and rhetorical moves that appear in the similar funded awards.]

## Estimated Competitiveness
**Rating: [Low / Moderate / Competitive / Highly Competitive]**
[One sentence: justify the rating by referencing the specific IM and BI sub-element scores that most affect it.]"""


# ── Helpers ───────────────────────────────────────────────────────────────────

def _extract_pdf_text(pdf_bytes: bytes, max_chars: int = 24000) -> str:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages = []
    total = 0
    for page in doc:
        text = page.get_text()
        pages.append(text)
        total += len(text)
        if total >= max_chars:
            break
    doc.close()
    return "\n".join(pages)[:max_chars]


def _build_award_document(award: dict) -> tuple[str, dict]:
    title    = award.get("awd_titl_txt", "")
    abstract = award.get("awd_abstract_narration", "")
    amount   = award.get("tot_intn_awd_amt", "")
    dir_name = award.get("org_dir_long_name", "")
    div_name = award.get("org_div_long_name", "")
    eff_date = award.get("awd_eff_date", "")

    pgm_refs = award.get("pgm_ref", [])
    programs = ", ".join(
        p.get("pgm_ref_txt", "") for p in pgm_refs if isinstance(p, dict)
    )

    pis = award.get("pi", [])
    pi_names = ", ".join(
        p.get("pi_full_name", "") for p in pis if isinstance(p, dict)
    )

    inst = award.get("inst", {})
    if isinstance(inst, dict):
        inst_name  = inst.get("inst_name", "")
        inst_state = inst.get("inst_state_name", "")
    else:
        inst_name = inst_state = ""

    doc_text = (
        f"Title: {title}\n"
        f"Abstract: {abstract}\n"
        f"Directorate: {dir_name}\n"
        f"Division: {div_name}\n"
        f"Programs: {programs}\n"
        f"Amount: ${amount}\n"
        f"Effective Date: {eff_date}\n"
        f"Principal Investigators: {pi_names}\n"
        f"Institution: {inst_name}, {inst_state}"
    )

    metadata = {
        "title":       title[:500],
        "amount":      str(amount),
        "directorate": dir_name[:200],
        "division":    div_name[:200],
        "eff_date":    eff_date[:50],
        "inst_name":   inst_name[:200],
        "inst_state":  inst_state[:100],
        "pi_names":    pi_names[:300],
        "programs":    programs[:300],
        "abstract":    abstract[:1000],
    }

    return doc_text, metadata


def _call_llm(system: str, messages: list) -> str:
    """Call Groq or Ollama chat API and return the assistant message."""
    
    if USE_GROQ:
        # Use Groq's OpenAI-compatible chat API
        payload = {
            "model": LLM_MODEL,
            "messages": [{"role": "system", "content": system}] + messages,
            "temperature": 0.7,
            "max_tokens": 4096,
        }
        try:
            with httpx.Client(timeout=300) as client:
                resp = client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {GROQ_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"]
        except httpx.ConnectError:
            raise HTTPException(
                status_code=503,
                detail="Cannot connect to Groq API. Check your internet connection.",
            )
        except Exception as exc:
            logger.exception("Groq API call failed")
            raise HTTPException(status_code=500, detail=f"Groq API error: {exc}")
    else:
        # Use local Ollama
        payload = {
            "model": LLM_MODEL,
            "stream": False,
            "messages": [{"role": "system", "content": system}] + messages,
        }
        try:
            with httpx.Client(timeout=300) as client:
                resp = client.post(f"{OLLAMA_URL}/api/chat", json=payload)
                resp.raise_for_status()
                return resp.json()["message"]["content"]
        except httpx.ConnectError:
            raise HTTPException(
                status_code=503,
                detail="Cannot connect to Ollama. Make sure it is running at " + OLLAMA_URL,
            )
        except Exception as exc:
            logger.exception("Ollama call failed")
            raise HTTPException(status_code=500, detail=f"Ollama error: {exc}")


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    record_count = 0
    try:
        client = chromadb.PersistentClient(path=CHROMA_DIR)
        col = client.get_or_create_collection(name="nsf_awards")
        record_count = col.count()
    except Exception:
        pass

    llm_ok = False
    llm_provider = "Groq" if USE_GROQ else "Ollama"
    
    if USE_GROQ:
        # Check Groq API
        try:
            with httpx.Client(timeout=10) as client:
                resp = client.get(
                    "https://api.groq.com/openai/v1/models",
                    headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                )
                llm_ok = resp.status_code == 200
        except Exception:
            pass
    else:
        # Check Ollama
        try:
            with httpx.Client(timeout=10) as client:
                resp = client.get(f"{OLLAMA_URL}/api/tags")
                if resp.status_code == 200:
                    tags = resp.json().get("models", [])
                    llm_ok = any(LLM_MODEL in m.get("name", "") for m in tags)
        except Exception:
            pass

    return {
        "llm_ok": llm_ok,
        "llm_provider": llm_provider,
        "llm_model": LLM_MODEL,
        "record_count": record_count,
        "use_groq": USE_GROQ,
    }


@app.post("/ingest")
async def ingest():
    if not DATA_DIR.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Data directory '{DATA_DIR}' not found.",
        )

    json_files = list(DATA_DIR.glob("*.json"))
    if not json_files:
        raise HTTPException(
            status_code=404,
            detail=f"No JSON files found in '{DATA_DIR}'.",
        )

    existing_ids: set[str] = set()
    try:
        existing = _get_collection().get(include=[])
        existing_ids = set(existing.get("ids", []))
    except Exception:
        pass

    added = skipped = errors = 0
    BATCH = 100
    batch_docs, batch_ids, batch_metas = [], [], []

    def flush_batch():
        nonlocal added
        if not batch_docs:
            return
        _get_collection().add(
            documents=batch_docs,
            ids=batch_ids,
            metadatas=batch_metas,
        )
        added += len(batch_docs)
        batch_docs.clear()
        batch_ids.clear()
        batch_metas.clear()

    for fpath in json_files:
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                award = json.load(f)
            awd_id = str(award.get("awd_id", fpath.stem))
            if awd_id in existing_ids:
                skipped += 1
                continue
            doc_text, metadata = _build_award_document(award)
            batch_docs.append(doc_text)
            batch_ids.append(awd_id)
            batch_metas.append(metadata)
            if len(batch_docs) >= BATCH:
                flush_batch()
        except Exception as exc:
            logger.warning("Failed to process %s: %s", fpath, exc)
            errors += 1

    flush_batch()

    return {
        "added":   added,
        "skipped": skipped,
        "errors":  errors,
        "total":   _get_collection().count(),
    }


@app.post("/analyze")
async def analyze(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")

    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # 1. Extract PDF text
    try:
        proposal_text = _extract_pdf_text(pdf_bytes)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not parse PDF: {exc}")

    if len(proposal_text.strip()) < 100:
        raise HTTPException(
            status_code=422,
            detail="Could not extract meaningful text from the PDF.",
        )

    # 2. Retrieve top-5 similar awards
    record_count = _get_collection().count()
    if record_count == 0:
        raise HTTPException(
            status_code=400,
            detail="ChromaDB is empty. Please run /ingest first.",
        )

    n_results = min(5, record_count)
    try:
        results = _get_collection().query(
            query_texts=[proposal_text[:2000]],
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"ChromaDB query failed: {exc}")

    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]
    ids       = results.get("ids",       [[]])[0]

    # 3. Build context block
    context_lines = []
    similar_awards = []

    for i, (meta, dist, awd_id) in enumerate(
        zip(metadatas, distances, ids), start=1
    ):
        title       = meta.get("title",       "Unknown Title")
        amount      = meta.get("amount",      "N/A")
        directorate = meta.get("directorate", "N/A")
        division    = meta.get("division",    "N/A")
        abstract    = meta.get("abstract",    "")[:400]
        pi_names    = meta.get("pi_names",    "N/A")
        inst_name   = meta.get("inst_name",   "N/A")
        eff_date    = meta.get("eff_date",    "N/A")

        context_lines.append(
            f"Awarded Grant {i}:\n"
            f"  Title: {title}\n"
            f"  Amount: ${amount}\n"
            f"  Directorate: {directorate}\n"
            f"  Division: {division}\n"
            f"  Effective Date: {eff_date}\n"
            f"  PI(s): {pi_names}\n"
            f"  Institution: {inst_name}\n"
            f"  Abstract (excerpt): {abstract}...\n"
        )

        similar_awards.append({
            "awd_id":      awd_id,
            "title":       title,
            "amount":      amount,
            "directorate": directorate,
            "division":    division,
            "eff_date":    eff_date,
            "pi_names":    pi_names,
            "inst_name":   inst_name,
            "abstract":    abstract,
            "similarity":  round(max(0.0, (2.0 - float(dist)) / 2.0), 4),
        })

    context_block = "\n".join(context_lines)
    proposal_excerpt = proposal_text[:12000]  # ~3000 tokens — enough for scoring

    # Shared preamble sent to both calls
    proposal_preamble = (
        "IMPORTANT: The document below may contain reviewer comments or panel summaries. "
        "IGNORE any existing scores, ratings, or reviewer language. "
        "Analyze only the PI's research content: questions, methods, objectives, team, and broader impacts.\n\n"
        f"PROPOSAL CONTENT:\n{proposal_excerpt}"
    )

    context_preamble = (
        f"For context, here are {n_results} recently funded NSF awards similar to this proposal:\n\n"
        f"{context_block}"
    )

    # ── Call 1: Scoring ───────────────────────────────────────────────────────
    scoring_user = (
        f"{proposal_preamble}\n\n"
        "Now score this proposal on all 10 NSF sub-elements (IM-1 through IM-5 and BI-1 through BI-5). "
        "Output ONLY the scoring tables. Do not write any introduction or summary."
    )

    scores_block = _call_llm(
        SCORING_SYSTEM,
        [{"role": "user", "content": scoring_user}],
    )

    # ── Call 2: Feedback ──────────────────────────────────────────────────────
    feedback_user = (
        f"{context_preamble}\n\n"
        f"{proposal_preamble}\n\n"
        f"The proposal has already been scored:\n\n{scores_block}\n\n"
        "Now write the detailed feedback sections. "
        "Do NOT repeat the scoring tables. "
        "Start immediately with ## Overall Assessment."
    )

    feedback_block = _call_llm(
        FEEDBACK_SYSTEM,
        [{"role": "user", "content": feedback_user}],
    )

    # ── Combine ───────────────────────────────────────────────────────────────
    full_review = f"{scores_block}\n\n---\n\n{feedback_block}"

    return {
        "feedback":       full_review,
        "similar_awards": similar_awards,
    }

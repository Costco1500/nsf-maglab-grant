# 🏗️ Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                          │
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │              frontend/index.html                          │ │
│  │  • Drag & drop PDF upload                                 │ │
│  │  • Dataset ingestion button                               │ │
│  │  • AI feedback display                                    │ │
│  │  • Similar awards viewer                                  │ │
│  └───────────────────────────────────────────────────────────┘ │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP/REST API
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                      BACKEND (main.py)                          │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    FastAPI Server                       │   │
│  │  • /health  - System status                             │   │
│  │  • /ingest  - Load NSF awards into vector DB            │   │
│  │  • /analyze - Analyze proposal PDF                      │   │
│  └─────────────────────────────────────────────────────────┘   │
│                             │                                   │
│  ┌──────────────────────────┼──────────────────────────────┐   │
│  │                          │                              │   │
│  ▼                          ▼                              ▼   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐    │
│  │ PDF Parser   │  │  ChromaDB    │  │  LLM Interface   │    │
│  │ (PyMuPDF)    │  │  (Vector DB) │  │  (Groq/Ollama)   │    │
│  └──────────────┘  └──────────────┘  └──────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                             │
                ┌────────────┼────────────┐
                │            │            │
                ▼            ▼            ▼
         ┌──────────┐ ┌──────────┐ ┌──────────┐
         │   NSF    │ │ ChromaDB │ │   LLM    │
         │   JSON   │ │  Persist │ │ Provider │
         │  Files   │ │  Storage │ │          │
         │ (2026/)  │ │(chroma_db)│ │ Groq or  │
         │          │ │          │ │ Ollama   │
         └──────────┘ └──────────┘ └──────────┘
```

---

## Data Flow

### 1. Dataset Ingestion Flow

```
User clicks "Ingest Dataset"
         │
         ▼
┌─────────────────────┐
│ Read JSON files     │
│ from 2026/ folder   │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Extract metadata:   │
│ • Title             │
│ • Abstract          │
│ • Amount            │
│ • PI names          │
│ • Institution       │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Generate embeddings │
│ via Groq/Ollama     │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Store in ChromaDB   │
│ (vector database)   │
└─────────────────────┘
```

### 2. Proposal Analysis Flow

```
User uploads PDF
         │
         ▼
┌─────────────────────┐
│ Extract text from   │
│ PDF (first 24k chars)│
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Generate embedding  │
│ of proposal text    │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Query ChromaDB for  │
│ top 5 similar awards│
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ LLM Call #1:        │
│ Score proposal on   │
│ 10 NSF criteria     │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ LLM Call #2:        │
│ Generate detailed   │
│ feedback & advice   │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Return combined     │
│ report to frontend  │
└─────────────────────┘
```

---

## Component Details

### Frontend (HTML/JS)
- **Technology:** Vanilla JavaScript + Tailwind CSS
- **Features:**
  - Drag & drop file upload
  - Real-time progress tracking
  - Markdown rendering (marked.js)
  - Responsive design
- **No build step required**

### Backend (FastAPI)
- **Technology:** Python 3.11 + FastAPI
- **Key Libraries:**
  - `fastapi` - Web framework
  - `chromadb` - Vector database
  - `pymupdf` - PDF parsing
  - `httpx` - HTTP client for LLM APIs
- **Endpoints:**
  - `GET /health` - System status
  - `POST /ingest` - Load dataset
  - `POST /analyze` - Analyze proposal

### Vector Database (ChromaDB)
- **Purpose:** Store and search NSF award embeddings
- **Storage:** Persistent disk (survives restarts)
- **Search:** Cosine similarity
- **Size:** ~1 GB for 1,076 awards

### LLM Provider (Groq or Ollama)
- **Groq (Cloud):**
  - Model: `llama-3.3-70b-versatile`
  - Speed: 300-500 tokens/sec
  - API: OpenAI-compatible
- **Ollama (Local):**
  - Model: `llama3`
  - Speed: 10-50 tokens/sec
  - Runs on your hardware

---

## Deployment Architectures

### Local Development

```
┌──────────────────────────────────────┐
│         Your Computer                │
│                                      │
│  ┌────────────┐    ┌──────────────┐ │
│  │  Browser   │───▶│   FastAPI    │ │
│  │ :3000      │    │   :8000      │ │
│  └────────────┘    └──────┬───────┘ │
│                           │         │
│                    ┌──────▼───────┐ │
│                    │   Ollama     │ │
│                    │   :11434     │ │
│                    └──────────────┘ │
└──────────────────────────────────────┘
```

### Cloud Deployment (Render.com)

```
┌─────────────────────────────────────────────────────┐
│                    Internet                         │
└────────────┬────────────────────────┬────────────────┘
             │                        │
    ┌────────▼────────┐      ┌────────▼────────┐
    │  Static Site    │      │   Web Service   │
    │  (Frontend)     │      │   (Backend)     │
    │                 │      │                 │
    │  Render.com     │      │  Render.com     │
    │  Free Tier      │      │  Free Tier      │
    └─────────────────┘      └────────┬────────┘
                                      │
                             ┌────────┼────────┐
                             │        │        │
                      ┌──────▼──┐ ┌──▼────┐ ┌─▼──────┐
                      │ChromaDB │ │ Groq  │ │  NSF   │
                      │ Disk    │ │ API   │ │ Data   │
                      │ (1 GB)  │ │(Free) │ │(Repo)  │
                      └─────────┘ └───────┘ └────────┘
```

---

## Technology Stack

### Frontend
- HTML5
- JavaScript (ES6+)
- Tailwind CSS (CDN)
- Marked.js (Markdown rendering)

### Backend
- Python 3.11
- FastAPI (web framework)
- Uvicorn (ASGI server)
- ChromaDB (vector database)
- PyMuPDF (PDF parsing)
- httpx (HTTP client)

### Infrastructure
- Render.com (hosting)
- Groq API (LLM inference)
- GitHub (version control)

---

## Security Architecture

```
┌─────────────────────────────────────────┐
│          Security Layers                │
│                                         │
│  1. Environment Variables               │
│     • API keys not in code              │
│     • .env excluded from git            │
│                                         │
│  2. CORS Configuration                  │
│     • Controlled origins                │
│     • Proper headers                    │
│                                         │
│  3. Input Validation                    │
│     • PDF file type check               │
│     • File size limits                  │
│     • Text extraction safety            │
│                                         │
│  4. API Rate Limiting                   │
│     • Groq: 30 req/min                  │
│     • Render: 750 hrs/month             │
│                                         │
│  5. Data Privacy                        │
│     • No user data stored               │
│     • Proposals not persisted           │
│     • Only embeddings stored            │
└─────────────────────────────────────────┘
```

---

## Scalability Considerations

### Current Limits (Free Tier)
- **Render.com:** 750 hours/month (enough for 24/7)
- **Groq API:** 14,400 requests/day
- **ChromaDB:** 1 GB storage (1,076 awards)
- **Concurrent users:** ~10-20 (free tier)

### Scaling Options
1. **Upgrade Render plan** → More resources, no sleep
2. **Add caching** → Redis for frequent queries
3. **Batch processing** → Queue system for multiple PDFs
4. **CDN** → CloudFlare for frontend
5. **Database** → PostgreSQL for user data

---

## Performance Metrics

### Typical Response Times

| Operation | Groq (Cloud) | Ollama (Local) |
|-----------|--------------|----------------|
| Health check | <100ms | <50ms |
| Ingest 1,076 awards | 3-5 min | 10-20 min |
| Embed proposal | 2-3 sec | 5-10 sec |
| LLM scoring | 10-15 sec | 30-60 sec |
| LLM feedback | 15-20 sec | 60-120 sec |
| **Total analysis** | **30-40 sec** | **2-3 min** |

### Resource Usage

| Resource | Local | Cloud |
|----------|-------|-------|
| CPU | 50-100% | <5% |
| RAM | 4-8 GB | 512 MB |
| Disk | 10 GB | 1 GB |
| Network | 0 | 100 MB/day |

---

## Error Handling

```
┌─────────────────────────────────────┐
│         Error Handling Flow         │
│                                     │
│  User Action                        │
│       │                             │
│       ▼                             │
│  ┌─────────────┐                    │
│  │ Try Request │                    │
│  └──────┬──────┘                    │
│         │                           │
│    ┌────┴────┐                      │
│    │ Success?│                      │
│    └────┬────┘                      │
│         │                           │
│    ┌────┴────┐                      │
│   Yes        No                     │
│    │          │                     │
│    ▼          ▼                     │
│ Return    ┌──────────┐              │
│ Result    │ Log Error│              │
│           └────┬─────┘              │
│                │                    │
│                ▼                    │
│           ┌──────────┐              │
│           │ Show User│              │
│           │ Friendly │              │
│           │ Message  │              │
│           └──────────┘              │
└─────────────────────────────────────┘
```

---

## Monitoring & Observability

### What to Monitor

1. **Backend Health**
   - `/health` endpoint status
   - Response times
   - Error rates

2. **LLM Provider**
   - API availability
   - Token usage
   - Rate limits

3. **Database**
   - Record count
   - Query performance
   - Disk usage

4. **Frontend**
   - Page load time
   - API connection status
   - User errors

### Logging

```python
# Backend logs show:
INFO:main:🌐 Using Groq API with model: llama-3.3-70b-versatile
INFO:main:Ingesting 1076 JSON files...
INFO:main:Added 1076 records to ChromaDB
INFO:main:Analyzing proposal: grant_proposal.pdf
INFO:main:Retrieved 5 similar awards
INFO:main:Generated feedback in 35.2 seconds
```

---

## Future Architecture Improvements

### Phase 1: Enhanced Features
- [ ] User authentication (Auth0)
- [ ] Proposal history (PostgreSQL)
- [ ] Batch processing (Celery + Redis)
- [ ] Email notifications (SendGrid)

### Phase 2: Scale
- [ ] Load balancer (Nginx)
- [ ] Caching layer (Redis)
- [ ] CDN (CloudFlare)
- [ ] Monitoring (Datadog/Sentry)

### Phase 3: Advanced
- [ ] Multi-tenant support
- [ ] Custom model fine-tuning
- [ ] Real-time collaboration
- [ ] Mobile app (React Native)

---

## Conclusion

This architecture provides:
- ✅ **Simplicity** - Easy to understand and deploy
- ✅ **Flexibility** - Works locally or in cloud
- ✅ **Scalability** - Can grow with demand
- ✅ **Cost-effectiveness** - Free tier sufficient for most users
- ✅ **Performance** - Fast response times with Groq
- ✅ **Reliability** - Persistent storage, error handling

**Ready to deploy?** Follow [DEPLOY-CHECKLIST.md](DEPLOY-CHECKLIST.md)!

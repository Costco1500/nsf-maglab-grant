# Deployment Guide

This app can be deployed to **Render.com** for free using Groq API.

---

## Prerequisites

1. **Groq API Key**: Sign up at https://console.groq.com (free, takes 30 seconds)
2. **GitHub Account**: To connect your repository to Render
3. **Render Account**: Sign up at https://render.com (free)

---

## Step 1: Prepare Your Repository

1. Push this code to GitHub:
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/YOUR_USERNAME/nsf-grant-advisor.git
   git push -u origin main
   ```

2. Make sure the `2026/` folder with JSON files is included (or upload them later)

---

## Step 2: Deploy to Render

### Option A: One-Click Deploy (Recommended)

1. Go to https://render.com/deploy
2. Connect your GitHub repository
3. Render will detect `render.yaml` and create both services automatically
4. Add your **Groq API key** in the environment variables:
   - Go to the backend service settings
   - Add environment variable: `GROQ_API_KEY` = `your_actual_key_here`
5. Click **Deploy**

### Option B: Manual Setup

#### Backend (API):
1. In Render dashboard, click **New +** → **Web Service**
2. Connect your GitHub repo
3. Configure:
   - **Name**: `nsf-grant-advisor-api`
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. Add environment variables:
   ```
   GROQ_API_KEY=your_groq_api_key_here
   LLM_MODEL=llama-3.3-70b-versatile
   EMBED_MODEL=nomic-embed-text
   DATA_DIR=2026
   CHROMA_DIR=chroma_db
   ```
5. Add a **Persistent Disk**:
   - Mount path: `/opt/render/project/src/chroma_db`
   - Size: 1 GB (free tier)
6. Click **Create Web Service**

#### Frontend (Static Site):
1. Click **New +** → **Static Site**
2. Connect the same GitHub repo
3. Configure:
   - **Name**: `nsf-grant-advisor-frontend`
   - **Publish Directory**: `frontend`
   - **Build Command**: (leave empty)
4. Update `frontend/index.html` line 1020:
   ```javascript
   const API = 'https://your-backend-url.onrender.com';
   ```
5. Click **Create Static Site**

---

## Step 3: Upload NSF Data

After deployment:

1. Open your frontend URL (e.g., `https://nsf-grant-advisor-frontend.onrender.com`)
2. Click **"Ingest Dataset"** to load the 1,076 NSF awards into ChromaDB
3. Wait 2-5 minutes for ingestion to complete

---

## Step 4: Test

1. Upload a grant proposal PDF
2. Click **"Analyze Proposal"**
3. Get AI feedback in 30-60 seconds (Groq is fast!)

---

## Free Tier Limits

### Render.com:
- ✅ 750 hours/month (enough for 24/7 uptime)
- ✅ 1 GB persistent disk (for ChromaDB)
- ⚠️ Spins down after 15 min of inactivity (first request takes ~30s to wake up)

### Groq API:
- ✅ 14,400 requests/day
- ✅ 30 requests/minute
- ✅ Fast inference (~500 tokens/sec)

---

## Alternative: Deploy Backend Only

If you want to keep the frontend local:

1. Deploy only the backend to Render
2. Update `frontend/index.html` line 1020:
   ```javascript
   const API = 'https://your-backend-url.onrender.com';
   ```
3. Open `frontend/index.html` locally in your browser

---

## Troubleshooting

### Backend won't start:
- Check environment variables are set correctly
- Verify `GROQ_API_KEY` is valid
- Check Render logs for errors

### Frontend can't connect to backend:
- Update the `API` constant in `frontend/index.html`
- Check CORS is enabled (already configured in `main.py`)
- Verify backend is running (check health endpoint)

### Ingestion fails:
- Make sure `2026/` folder is in your repository
- Check persistent disk is mounted correctly
- Verify Groq API key has embeddings access

---

## Cost Optimization

To stay 100% free:
- Use Groq's free tier (no credit card required)
- Keep Render services on free plan
- Persistent disk is free up to 1 GB

---

## Local Development

To run locally with Ollama (no Groq needed):

1. Remove or comment out `GROQ_API_KEY` in `.env`
2. Start Ollama: `ollama serve`
3. Pull models: `ollama pull llama3 && ollama pull nomic-embed-text`
4. Run: `./start.sh`

The app automatically detects whether to use Groq or Ollama based on the presence of `GROQ_API_KEY`.

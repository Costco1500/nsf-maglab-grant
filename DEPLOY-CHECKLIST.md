# Deployment Checklist

Use this checklist to deploy your NSF Grant Advisor to Render.com (100% free).

---

## ✅ Pre-Deployment

- [ ] Get Groq API key from https://console.groq.com (free, no credit card)
- [ ] Create GitHub account (if you don't have one)
- [ ] Create Render account at https://render.com (free)
- [ ] Ensure `2026/` folder with JSON files is in your repository

---

## ✅ Step 1: Prepare Repository

```bash
# Initialize git (if not already done)
git init

# Add all files
git add .

# Commit
git commit -m "Initial commit - NSF Grant Advisor"

# Create GitHub repo and push
# (Follow GitHub's instructions to create a new repository)
git remote add origin https://github.com/YOUR_USERNAME/nsf-grant-advisor.git
git branch -M main
git push -u origin main
```

**Checklist:**
- [ ] Code pushed to GitHub
- [ ] `2026/` folder included (or ready to upload separately)
- [ ] `.env` file is NOT pushed (it's in `.gitignore`)

---

## ✅ Step 2: Deploy Backend to Render

1. **Go to Render Dashboard**: https://dashboard.render.com

2. **Create New Web Service**:
   - [ ] Click **"New +"** → **"Web Service"**
   - [ ] Connect your GitHub repository
   - [ ] Select the repository you just pushed

3. **Configure Service**:
   - [ ] **Name**: `nsf-grant-advisor-api` (or your choice)
   - [ ] **Region**: Choose closest to you
   - [ ] **Branch**: `main`
   - [ ] **Runtime**: `Python 3`
   - [ ] **Build Command**: `pip install -r requirements.txt`
   - [ ] **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - [ ] **Instance Type**: `Free`

4. **Add Environment Variables**:
   - [ ] `GROQ_API_KEY` = `your_actual_groq_key_here`
   - [ ] `LLM_MODEL` = `llama-3.3-70b-versatile`
   - [ ] `EMBED_MODEL` = `nomic-embed-text`
   - [ ] `DATA_DIR` = `2026`
   - [ ] `CHROMA_DIR` = `chroma_db`

5. **Add Persistent Disk** (for ChromaDB):
   - [ ] Scroll to **"Disks"** section
   - [ ] Click **"Add Disk"**
   - [ ] **Name**: `chroma-data`
   - [ ] **Mount Path**: `/opt/render/project/src/chroma_db`
   - [ ] **Size**: `1 GB` (free tier)

6. **Deploy**:
   - [ ] Click **"Create Web Service"**
   - [ ] Wait 3-5 minutes for deployment
   - [ ] Check logs for errors
   - [ ] Copy your backend URL (e.g., `https://nsf-grant-advisor-api.onrender.com`)

---

## ✅ Step 3: Deploy Frontend to Render

1. **Create New Static Site**:
   - [ ] Click **"New +"** → **"Static Site"**
   - [ ] Connect the same GitHub repository

2. **Configure Static Site**:
   - [ ] **Name**: `nsf-grant-advisor-frontend` (or your choice)
   - [ ] **Branch**: `main`
   - [ ] **Build Command**: (leave empty)
   - [ ] **Publish Directory**: `frontend`

3. **Update Frontend API URL**:
   - [ ] Open `frontend/index.html` in your code editor
   - [ ] Find line ~1023: `const API = ...`
   - [ ] Replace with your backend URL:
     ```javascript
     const API = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
       ? 'http://localhost:8000'
       : 'https://YOUR-BACKEND-URL.onrender.com';  // ← Update this
     ```
   - [ ] Commit and push the change:
     ```bash
     git add frontend/index.html
     git commit -m "Update API URL for production"
     git push
     ```

4. **Deploy**:
   - [ ] Click **"Create Static Site"**
   - [ ] Wait 1-2 minutes for deployment
   - [ ] Copy your frontend URL (e.g., `https://nsf-grant-advisor-frontend.onrender.com`)

---

## ✅ Step 4: Test Deployment

1. **Check Backend Health**:
   - [ ] Visit `https://YOUR-BACKEND-URL.onrender.com/health`
   - [ ] Should see: `{"llm_ok": true, "llm_provider": "Groq", ...}`

2. **Check Frontend**:
   - [ ] Visit your frontend URL
   - [ ] Should see green status: `✓ Groq (llama-3.3-70b-versatile)`

3. **Ingest Dataset**:
   - [ ] Click **"Ingest Dataset"** button
   - [ ] Wait 2-5 minutes (watch the message for progress)
   - [ ] Should see: `Added 1076 · Skipped 0 · Errors 0 · Total 1076`

4. **Test Analysis**:
   - [ ] Upload a sample PDF grant proposal
   - [ ] Click **"Analyze Proposal"**
   - [ ] Wait 30-60 seconds
   - [ ] Should see AI review with scores and feedback

---

## ✅ Post-Deployment

- [ ] Bookmark your frontend URL
- [ ] Share with colleagues
- [ ] Monitor Render dashboard for usage
- [ ] Check Groq dashboard for API usage

---

## 🎉 Success Criteria

Your deployment is successful if:
- ✅ Backend health endpoint returns `llm_ok: true`
- ✅ Frontend loads and shows green Groq status
- ✅ Dataset ingestion completes without errors
- ✅ PDF analysis returns detailed feedback in <60 seconds

---

## 🆘 Troubleshooting

### Backend won't start
- Check Render logs for Python errors
- Verify all environment variables are set
- Ensure `requirements.txt` is in repository root

### "Cannot connect to Groq API"
- Verify `GROQ_API_KEY` is correct
- Check Groq dashboard for API status
- Try regenerating the API key

### Frontend shows "Backend offline"
- Check backend is deployed and running
- Verify API URL in `frontend/index.html` is correct
- Check browser console for CORS errors

### Ingestion fails
- Ensure `2026/` folder is in repository
- Check persistent disk is mounted correctly
- Verify Groq API key has embeddings access

### Analysis is slow
- First request after inactivity takes ~30s (cold start)
- Subsequent requests should be <60s
- Check Groq dashboard for rate limits

---

## 💰 Cost Tracking

**Render.com Free Tier:**
- 750 hours/month per service
- 1 GB disk storage
- Spins down after 15 min inactivity

**Groq Free Tier:**
- 14,400 requests/day
- 30 requests/minute
- No credit card required

**Total Monthly Cost: $0** 🎉

---

## 📝 Notes

- Backend URL format: `https://YOUR-SERVICE-NAME.onrender.com`
- Frontend URL format: `https://YOUR-SITE-NAME.onrender.com`
- Persistent disk survives redeployments
- Free tier services spin down after 15 min (first request takes ~30s to wake)
- You can upgrade to paid tier later for always-on service

---

## 🔄 Updating Your Deployment

To deploy updates:

```bash
git add .
git commit -m "Your update message"
git push
```

Render will automatically redeploy both services.

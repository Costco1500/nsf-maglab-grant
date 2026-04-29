# ⚡ Quick Start Guide

Choose your path:

---

## 🏠 Option 1: Local with Ollama (Original)

```bash
# 1. Install Ollama
# Download from https://ollama.com

# 2. Pull models
ollama pull llama3
ollama pull nomic-embed-text

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the app
./start.sh
```

**Time:** 10 minutes  
**Cost:** Free  
**Speed:** Depends on your hardware  
**Privacy:** 100% local

---

## ⚡ Option 2: Local with Groq (Faster)

```bash
# 1. Get Groq API key
# Sign up at https://console.groq.com (30 seconds)

# 2. Add to .env
echo "GROQ_API_KEY=your_key_here" >> .env

# 3. Install dependencies
pip install -r requirements.txt

# 4. Test it
./test-groq.sh
```

**Time:** 5 minutes  
**Cost:** Free  
**Speed:** 5-10x faster than Ollama  
**Privacy:** Data sent to Groq

---

## ☁️ Option 3: Deploy to Cloud (Accessible Anywhere)

```bash
# 1. Push to GitHub
git init
git add .
git commit -m "Initial commit"
git push

# 2. Deploy to Render
# Follow: DEPLOY-CHECKLIST.md

# 3. Add Groq API key in Render dashboard

# 4. Done!
```

**Time:** 15 minutes  
**Cost:** Free  
**Speed:** Very fast  
**Access:** From anywhere

---

## 🆘 Need Help?

- **Full guide:** [README.md](README.md)
- **Deployment:** [DEPLOY-CHECKLIST.md](DEPLOY-CHECKLIST.md)
- **What changed:** [CHANGES.md](CHANGES.md)
- **Summary:** [DEPLOYMENT-SUMMARY.md](DEPLOYMENT-SUMMARY.md)

---

## 🎯 Recommended Path

1. **Start local with Groq** (fastest to test)
2. **Deploy to cloud** (if you want to share)
3. **Keep Ollama** (for privacy-sensitive proposals)

---

## 📋 Commands Cheat Sheet

```bash
# Test with Groq locally
./test-groq.sh

# Test with Ollama locally
./start.sh

# Check health
curl http://localhost:8000/health

# View API docs
open http://localhost:8000/docs

# Setup for deployment
./deploy-setup.sh
```

---

## ✅ Success Criteria

You're ready when:
- ✅ Health endpoint returns `llm_ok: true`
- ✅ Frontend shows green status
- ✅ Dataset ingestion completes
- ✅ PDF analysis returns feedback

---

**Choose your option above and get started!** 🚀

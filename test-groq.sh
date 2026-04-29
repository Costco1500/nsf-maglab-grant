#!/usr/bin/env bash
# ── Quick Test with Groq API ──────────────────────────────────────────────────
set -e

echo "🧪 Testing NSF Grant Advisor with Groq API"
echo ""

# Check if GROQ_API_KEY is set in .env
if ! grep -q "^GROQ_API_KEY=" .env 2>/dev/null; then
  echo "❌ GROQ_API_KEY not found in .env"
  echo ""
  echo "Please add your Groq API key to .env:"
  echo "  echo 'GROQ_API_KEY=your_key_here' >> .env"
  echo ""
  echo "Get a free key from: https://console.groq.com"
  exit 1
fi

echo "✅ Found GROQ_API_KEY in .env"
echo ""

# Check if dependencies are installed
if ! python3 -c "import fastapi" 2>/dev/null; then
  echo "📦 Installing dependencies..."
  pip install -r requirements.txt
  echo ""
fi

echo "🚀 Starting backend with Groq API..."
echo ""
echo "   Backend will be at: http://localhost:8000"
echo "   Health check: http://localhost:8000/health"
echo "   API docs: http://localhost:8000/docs"
echo ""
echo "   Press Ctrl+C to stop"
echo ""

# Start the backend
uvicorn main:app --host 127.0.0.1 --port 8000

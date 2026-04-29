#!/usr/bin/env bash
# ── Deployment Setup Helper ──────────────────────────────────────────────────
set -e

echo "🚀 NSF Grant Advisor - Deployment Setup"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
  echo "📝 Creating .env file from template..."
  cp .env.example .env
  echo "✅ Created .env file"
else
  echo "✅ .env file already exists"
fi

# Prompt for Groq API key
echo ""
echo "🔑 Groq API Key Setup"
echo "   Get your free API key from: https://console.groq.com"
echo ""
read -p "Enter your Groq API key (or press Enter to skip): " GROQ_KEY

if [ -n "$GROQ_KEY" ]; then
  # Update .env file
  if grep -q "^GROQ_API_KEY=" .env; then
    # Replace existing key
    sed -i.bak "s|^GROQ_API_KEY=.*|GROQ_API_KEY=$GROQ_KEY|" .env
    rm .env.bak 2>/dev/null || true
  else
    # Add new key
    echo "" >> .env
    echo "# Groq API (for cloud deployment)" >> .env
    echo "GROQ_API_KEY=$GROQ_KEY" >> .env
  fi
  echo "✅ Groq API key saved to .env"
else
  echo "⏭️  Skipped - you can add it later to .env"
fi

echo ""
echo "📦 Installing Python dependencies..."
pip install -r requirements.txt

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Test locally: ./start.sh"
echo "  2. Deploy to cloud: See DEPLOYMENT.md"
echo ""

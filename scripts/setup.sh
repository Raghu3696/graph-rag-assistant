#!/usr/bin/env bash
# setup.sh — One-time local dev setup
set -e

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
echo "🚀 Setting up RAG Knowledge Graph Assistant"
echo "   Root: $ROOT"

# Backend venv
echo ""
echo "📦 Installing Python dependencies..."
cd "$ROOT/backend"
python3 -m venv venv
# shellcheck source=/dev/null
source venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "✅ Backend dependencies installed"

# Frontend
echo ""
echo "📦 Installing Node dependencies..."
cd "$ROOT/frontend"
npm install -q
echo "✅ Frontend dependencies installed"

# .env
if [ ! -f "$ROOT/.env" ]; then
  cp "$ROOT/.env.example" "$ROOT/.env"
  echo "✅ .env created — add your OPENAI_API_KEY"
else
  echo "ℹ  .env already exists"
fi

echo ""
echo "🎉 Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit .env — add OPENAI_API_KEY"
echo "  2. docker-compose up -d neo4j chromadb"
echo "  3. (backend) source backend/venv/bin/activate && uvicorn main:app --reload"
echo "  4. (frontend) cd frontend && npm run dev"
echo "  5. python scripts/ingest_sample_data.py"

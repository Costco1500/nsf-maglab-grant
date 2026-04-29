#!/usr/bin/env bash
# ── NSF Grant Advisor — local launcher ────────────────────────────────────────
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# ── Ports ─────────────────────────────────────────────────────────────────────
BACKEND_PORT=8000
FRONTEND_PORT=3000

# ── Cleanup on exit ───────────────────────────────────────────────────────────
cleanup() {
  echo ""
  echo "Shutting down..."
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null
  wait "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null
  echo "Done."
}
trap cleanup EXIT INT TERM

# ── Check Ollama ──────────────────────────────────────────────────────────────
if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
  echo "⚠️  Ollama doesn't appear to be running."
  echo "   Start it with: ollama serve"
  echo "   (continuing anyway — you can start Ollama separately)"
fi

# ── Start FastAPI backend ─────────────────────────────────────────────────────
echo "▶  Starting backend on http://localhost:${BACKEND_PORT} ..."
uvicorn main:app --host 127.0.0.1 --port "$BACKEND_PORT" &
BACKEND_PID=$!

# ── Start frontend static server ─────────────────────────────────────────────
echo "▶  Starting frontend on http://localhost:${FRONTEND_PORT} ..."
python3 -m http.server "$FRONTEND_PORT" --directory "$SCRIPT_DIR/frontend" > /dev/null 2>&1 &
FRONTEND_PID=$!

# ── Wait for backend to be ready ─────────────────────────────────────────────
echo -n "   Waiting for backend"
for i in $(seq 1 20); do
  if curl -s "http://localhost:${BACKEND_PORT}/health" > /dev/null 2>&1; then
    echo " ✓"
    break
  fi
  echo -n "."
  sleep 1
done

# ── Open browser ──────────────────────────────────────────────────────────────
echo ""
echo "✅  NSF Grant Advisor is running!"
echo "   Frontend : http://localhost:${FRONTEND_PORT}"
echo "   Backend  : http://localhost:${BACKEND_PORT}"
echo "   API docs : http://localhost:${BACKEND_PORT}/docs"
echo ""
echo "   Press Ctrl+C to stop everything."
echo ""

open "http://localhost:${FRONTEND_PORT}" 2>/dev/null || true

# ── Keep running until Ctrl+C ─────────────────────────────────────────────────
wait "$BACKEND_PID"

#!/usr/bin/env bash

# Exit script if any process fails or is terminated
set -e

# Store the root project directory absolute path
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# PORT="${PORT:-8000}"
PORT="${PORT:-8000}"


# Function to stop background processes when script exits or is killed (Ctrl+C)
cleanup() {
  echo -e "\nStopping background processes..."
  if [ -n "$FRONTEND_PID" ]; then
    kill "$FRONTEND_PID" 2>/dev/null || true
  fi
  if [ -n "$BROWSER_PID" ]; then
    kill "$BROWSER_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

# 1. Start Frontend in the background
echo "Starting Frontend..."
(
  cd "$PROJECT_ROOT/src/frontend" && npm start
) &
FRONTEND_PID=$!

# 2. Wait for FastAPI on port 8000, then open Firefox in the background
(
  echo "Waiting for Service on port $PORT..."
  while ! curl -s "http://localhost:$PORT/docs" >/dev/null; do
    sleep 0.5
  done
  echo "Opening documentation in Firefox..."
  open -a "Firefox" "http://localhost:$PORT/docs"
  open -a "Firefox" "http://localhost:$PORT/datastories"
) &
BROWSER_PID=$!

# 3. Start Service in the foreground (showing logs directly)
echo "Starting Service..."
cd "$PROJECT_ROOT"
source .venv/bin/activate
cd src/service
python main.py

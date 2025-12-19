#!/bin/bash

set -e

echo "========================================="
echo "Mock Interview Platform - Starting..."
echo "========================================="
echo ""

# Check if setup was run
if [ ! -d "backend/venv" ]; then
    echo "ERROR: Virtual environment not found. Please run ./setup.sh first."
    exit 1
fi

if [ ! -f "models/llm/orca-mini-3b-gguf2-q4_0.gguf" ]; then
    echo "ERROR: LLM model not found. Please run ./setup.sh first."
    exit 1
fi

if [ ! -f "models/whisper/whisper.cpp/main" ]; then
    echo "ERROR: whisper.cpp not built. Please run ./setup.sh first."
    exit 1
fi

# Function to cleanup background processes
cleanup() {
    echo ""
    echo "Shutting down..."
    kill $BACKEND_PID 2>/dev/null || true
    kill $FRONTEND_PID 2>/dev/null || true
    exit 0
}

trap cleanup SIGINT SIGTERM

# Start backend
echo "Starting Flask backend on port 5000..."
cd backend
source venv/bin/activate
python app.py &
BACKEND_PID=$!
cd ..

# Wait for backend to start
echo "Waiting for backend to initialize..."
sleep 5

# Check if backend is running
if ! kill -0 $BACKEND_PID 2>/dev/null; then
    echo "ERROR: Backend failed to start. Check the logs above."
    exit 1
fi

echo "Backend started successfully (PID: $BACKEND_PID)"

# Start frontend
echo ""
echo "Starting React frontend on port 3000..."
cd frontend
npm start &
FRONTEND_PID=$!
cd ..

echo ""
echo "========================================="
echo "Application started successfully!"
echo "========================================="
echo ""
echo "Backend:  http://localhost:5000"
echo "Frontend: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop both servers"
echo ""

# Wait for both processes
wait $BACKEND_PID $FRONTEND_PID
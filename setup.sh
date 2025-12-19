#!/bin/bash

set -e  # Exit on error

echo "========================================="
echo "Mock Interview Platform - Setup Script"
echo "========================================="
echo ""

# Check for required commands
command -v python3 >/dev/null 2>&1 || { echo "Python 3 is required but not installed. Aborting." >&2; exit 1; }
command -v npm >/dev/null 2>&1 || { echo "npm is required but not installed. Aborting." >&2; exit 1; }
command -v git >/dev/null 2>&1 || { echo "git is required but not installed. Aborting." >&2; exit 1; }

# Create directory structure
echo "Creating directory structure..."
mkdir -p models/llm models/whisper uploads

# Backend setup
echo ""
echo "Setting up backend..."
cd backend

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

cd ..

# Download GPT4All model
echo ""
echo "Downloading GPT4All model..."
cd models/llm
if [ ! -f "orca-mini-3b-gguf2-q4_0.gguf" ]; then
    echo "Downloading orca-mini-3b (~1.9GB)..."
    wget -c https://gpt4all.io/models/gguf/orca-mini-3b-gguf2-q4_0.gguf
    echo "Model downloaded successfully!"
else
    echo "Model already exists, skipping download."
fi
cd ../..

# Build whisper.cpp
echo ""
echo "Setting up whisper.cpp..."
cd models/whisper
if [ ! -d "whisper.cpp" ]; then
    echo "Cloning whisper.cpp..."
    git clone https://github.com/ggerganov/whisper.cpp.git
fi

cd whisper.cpp
echo "Building whisper.cpp..."
make

# Download whisper model
echo "Downloading whisper model..."
if [ ! -f "models/ggml-base.en.bin" ]; then
    bash ./models/download-ggml-model.sh base.en
    echo "Whisper model downloaded successfully!"
else
    echo "Whisper model already exists, skipping download."
fi

cd ../../..

# Pre-download sentence-transformers model
echo ""
echo "Pre-downloading sentence-transformers model..."
source backend/venv/bin/activate
python3 << EOF
from sentence_transformers import SentenceTransformer
print("Downloading sentence-transformers model...")
model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
print("Model downloaded successfully!")
EOF

# Frontend setup
echo ""
echo "Setting up frontend..."
cd frontend

if [ ! -d "node_modules" ]; then
    echo "Installing npm dependencies..."
    npm install
else
    echo "npm dependencies already installed."
fi

cd ..

# Create sample job description
echo ""
echo "Creating sample job description..."
cat > sample_jd.pdf << 'EOF'
This is a placeholder. In reality, you would place an actual PDF here.
For testing, users can create their own PDF or paste text directly.
EOF

# Initialize database
echo ""
echo "Initializing database..."
cd backend
source venv/bin/activate
python3 << EOF
from app import create_app
app = create_app()
print("Database initialized successfully!")
EOF
cd ..

# Create .gitignore
echo ""
echo "Creating .gitignore..."
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
*.egg-info/
dist/
build/

# Database
*.db
instance/

# Models
models/llm/*.gguf
models/whisper/whisper.cpp/
models/whisper/*.bin

# Uploads
uploads/*.webm
uploads/*.wav
uploads/*.mp3
uploads/*.pdf
uploads/*.json

# Node
node_modules/
npm-debug.log*
package-lock.json

# React
frontend/build/
frontend/.env

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Logs
*.log
EOF

echo ""
echo "========================================="
echo "Setup completed successfully!"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. Run './run.sh' to start the application"
echo "2. Open http://localhost:3000 in your browser"
echo "3. Create an account and start practicing!"
echo ""
echo "Models downloaded:"
echo "  - GPT4All (orca-mini-3b): $(du -h models/llm/orca-mini-3b-gguf2-q4_0.gguf 2>/dev/null | cut -f1 || echo 'Not found')"
echo "  - Whisper (base.en): $(du -h models/whisper/whisper.cpp/models/ggml-base.en.bin 2>/dev/null | cut -f1 || echo 'Not found')"
echo ""
echo "For troubleshooting, see README.md"
echo ""
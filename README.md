# Mock Interview Platform - Offline AI-Powered Interview Practice

A complete, fully offline mock interview platform that runs on a CPU-only laptop. Practice technical, HR, and behavioral interviews with AI-generated questions, automated transcription, and intelligent feedback—all without requiring internet connectivity after initial setup.

## 🎯 Features

- **Fully Offline Operation**: No internet required after initial model downloads
- **AI-Generated Questions**: Personalized interview questions based on job role and description
- **Automated Transcription**: Speech-to-text using whisper.cpp
- **Intelligent Evaluation**: Semantic similarity-based answer scoring
- **Detailed Feedback**: AI-generated suggestions for improvement
- **Performance Tracking**: View history and track progress over time
- **Export Results**: Download interviews as JSON or PDF reports

## 🖥️ System Requirements

**Minimum:**
- CPU: 4+ cores (Intel i5/AMD Ryzen 5 or better)
- RAM: 8GB
- Storage: 5GB free space
- OS: Ubuntu 22.04, Debian, or WSL2 on Windows

**Recommended:**
- CPU: 8+ cores (Intel i7/AMD Ryzen 7 or better)
- RAM: 16GB
- Storage: 10GB free space
- SSD for better model loading performance

## 📋 Prerequisites
```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y python3.10 python3-pip nodejs npm git build-essential cmake

# For whisper.cpp
sudo apt-get install -y ffmpeg
```

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone <your-repo-url>
cd mock-interview-platform
```

### 2. Run Setup Script
```bash
chmod +x setup.sh
./setup.sh
```

This will:
- Create Python virtual environment
- Install Python dependencies
- Download and build whisper.cpp
- Download whisper model (base.en)
- Download GPT4All model (orca-mini-3b)
- Install Node.js dependencies for frontend
- Set up the database

**Note:** Initial setup takes 10-30 minutes depending on internet speed.

### 3. Start the Application
```bash
chmod +x run.sh
./run.sh
```

This starts both the Flask backend (port 5000) and React frontend (port 3000).

### 4. Access the Application

Open your browser and navigate to:
```
http://localhost:3000
```

## 📁 Project Structure
```
mock-interview-platform/
├── backend/
│   ├── app.py                  # Flask application
│   ├── models.py               # Database models
│   ├── config.py               # Configuration
│   ├── routes/                 # API endpoints
│   ├── utils/                  # LLM, whisper, evaluator
│   ├── requirements.txt
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── components/         # React components
│   │   ├── utils/api.js        # API client
│   │   ├── App.js
│   │   └── index.js
│   ├── package.json
│   └── tailwind.config.js
├── models/
│   ├── llm/                    # GPT4All models
│   ├── whisper/                # Whisper.cpp and models
│   └── embeddings/             # Sentence-transformers cache
├── uploads/                    # Audio files and PDFs
├── setup.sh                    # Setup script
├── run.sh                      # Run script
├── sample_jd.pdf              # Sample job description
└── README.md
```

## 🔧 Manual Setup (Alternative)

If the automated script doesn't work, follow these manual steps:

### Backend Setup
```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Download models
mkdir -p ../models/llm ../models/whisper
```

### Download GPT4All Model
```bash
# Option 1: Using wget (no HuggingFace account needed)
cd ../models/llm
wget https://gpt4all.io/models/gguf/orca-mini-3b-gguf2-q4_0.gguf

# Option 2: From GPT4All GitHub releases
# Visit: https://github.com/nomic-ai/gpt4all/tree/main/gpt4all-chat
```

### Build whisper.cpp
```bash
cd ../models/whisper
git clone https://github.com/ggerganov/whisper.cpp.git
cd whisper.cpp
make

# Download whisper model
bash ./models/download-ggml-model.sh base.en
```

### Download Sentence Transformers Model
```bash
# This will auto-download on first run, or pre-download:
python3 -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"
```

### Frontend Setup
```bash
cd ../frontend
npm install
```

### Run Manually
```bash
# Terminal 1 - Backend
cd backend
source venv/bin/activate
python app.py

# Terminal 2 - Frontend
cd frontend
npm start
```

## 🎓 Usage Guide

### 1. Create an Account
- Sign up with email and password
- (Optional Google Sign-In button is a UI placeholder)

### 2. Start an Interview
- Click "Start New Interview"
- Select interview type (Technical/HR/Behavioral)
- Enter job role
- Optionally paste or upload job description PDF
- Click "Create Interview" - questions will be generated (10-20 seconds)

### 3. Answer Questions
- Your webcam will activate for practice
- Click "Start Recording" when ready
- Answer the question naturally
- Click "Stop Recording" when done
- Your answer is transcribed and evaluated automatically

### 4. View Results
- See your score for each question (0-100)
- Review your transcribed answer
- Compare with the ideal answer
- Read personalized improvement suggestions

### 5. Track Progress
- View interview history
- See performance trends over time
- Export results as JSON or PDF

## 🔧 Configuration & Customization

### Change LLM Model

Edit `backend/config.py`:
```python
LLM_MODEL_PATH = MODELS_DIR / 'llm' / 'your-model.gguf'
LLM_MAX_TOKENS = 512  # Adjust as needed
LLM_TEMPERATURE = 0.7  # 0.0-1.0, lower = more deterministic
```

### Change Whisper Model

Available models: `tiny.en`, `base.en`, `small.en`, `medium.en`
```python
WHISPER_MODEL_PATH = MODELS_DIR / 'whisper' / 'ggml-tiny.en.bin'  # Faster, less accurate
```

### Adjust Evaluation Settings
```python
SIMILARITY_THRESHOLD_EXCELLENT = 0.85  # Score >= 85
SIMILARITY_THRESHOLD_GOOD = 0.70       # Score >= 70
SIMILARITY_THRESHOLD_AVERAGE = 0.55     # Score >= 55
```

## 🐛 Troubleshooting

### Models Not Found
```bash
# Check model paths
ls -lh models/llm/
ls -lh models/whisper/

# Re-download if needed
cd models/llm
wget https://gpt4all.io/models/gguf/orca-mini-3b-gguf2-q4_0.gguf
```

### Whisper.cpp Not Building
```bash
# Install build dependencies
sudo apt-get install build-essential cmake

# Rebuild
cd models/whisper/whisper.cpp
make clean
make
```

### Slow Performance

**Solutions:**
1. Use smaller models (tiny/base for whisper, 3B for LLM)
2. Reduce `LLM_MAX_TOKENS` in config
3. Close other applications to free RAM
4. Generate fewer questions (modify in `llm_handler.py`)

### Transcription Fails
```bash
# Check whisper.cpp is built
ls models/whisper/whisper.cpp/main

# Test manually
./models/whisper/whisper.cpp/main -m models/whisper/ggml-base.en.bin -f test.wav
```

### Camera/Microphone Not Working

- Grant browser permissions
- Check device privacy settings
- Try a different browser (Chrome/Firefox recommended)

### Port Already in Use
```bash
# Change backend port in app.py
app.run(host='0.0.0.0', port=5001)  # Change to 5001

# Update frontend API URL in src/utils/api.js
const API_BASE_URL = 'http://localhost:5001/api';
```

## 📊 Performance Expectations

On a typical laptop (i5/Ryzen 5, 8GB RAM):

- **Question Generation**: 5-15 seconds for 10 questions
- **Transcription**: 1-3 seconds per minute of audio
- **Answer Evaluation**: < 1 second
- **Total per Question**: 10-20 seconds end-to-end

## 🔐 Security & Privacy

- All data stored locally in SQLite database
- No external API calls after model download
- Audio files saved in `uploads/` directory
- Passwords hashed with werkzeug security
- CORS enabled for development (restrict in production)

## 🧪 Running Tests
```bash
cd backend
source venv/bin/activate
python -m pytest tests/
```

## 📦 Model Information

### LLM (GPT4All - orca-mini-3b)
- **Size**: ~1.9GB (Q4_0 quantized)
- **Parameters**: 3 billion
- **Purpose**: Question generation, ideal answers, feedback
- **License**: Apache 2.0
- **No HuggingFace account required**

### STT (whisper.cpp - base.en)
- **Size**: ~142MB
- **Purpose**: Speech transcription
- **Languages**: English only
- **License**: MIT
- **Accuracy**: ~90% for clear speech

### Embeddings (sentence-transformers - all-MiniLM-L6-v2)
- **Size**: ~80MB
- **Purpose**: Semantic similarity evaluation
- **License**: Apache 2.0

## 🚀 Advanced Usage

### Use Larger Models (if you have 16GB+ RAM)
```bash
# Download Mistral 7B (better quality, slower)
cd models/llm
wget https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.1-GGUF/resolve/main/mistral-7b-instruct-v0.1.Q4_K_M.gguf

# Update config.py
LLM_MODEL_PATH = MODELS_DIR / 'llm' / 'mistral-7b-instruct-v0.1.Q4_K_M.gguf'
```

### Batch Processing

The backend can handle multiple users, but models are loaded once and shared.

### Production Deployment
```bash
# Use gunicorn for backend
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app

# Build frontend for production
cd frontend
npm run build
# Serve build/ directory with nginx or serve
```

## 📝 Sample Job Description

A sample job description PDF is provided at `sample_jd.pdf` for testing.

## 🤝 Contributing

This is an educational project. Feel free to modify and extend!

## 📄 License

MIT License - See LICENSE file for details

## ⚠️ Limitations

- **CPU-only**: No GPU acceleration
- **English-only**: Whisper model is English-specific
- **Model Quality**: Small models have limitations
- **No real-time feedback**: Processing happens after recording
- **Single-user**: Not designed for concurrent multi-user access

## 🆘 Support

For issues:
1. Check troubleshooting section
2. Verify all models are downloaded
3. Check logs in terminal output
4. Ensure system requirements are met

## 🎯 Future Enhancements

- Multi-language support
- GPU acceleration option
- Real-time transcription
- Video recording and analysis
- More evaluation metrics
- Mobile app version

---

**Happy interviewing! 🎤**
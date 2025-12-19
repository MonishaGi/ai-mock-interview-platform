# config.py
import os
from pathlib import Path
import multiprocessing

# Base directory (project root)
BASE_DIR = Path(__file__).parent.parent
BACKEND_DIR = Path(__file__).parent

# Database - ensure instance folder exists
INSTANCE_DIR = BACKEND_DIR / "instance"
INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
SQLALCHEMY_DATABASE_URI = f"sqlite:///{INSTANCE_DIR / 'interviews.db'}"
SQLALCHEMY_TRACK_MODIFICATIONS = False
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

# Upload settings
UPLOAD_FOLDER = BASE_DIR / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB

# Model paths (defaults - put your models here)
MODELS_DIR = BASE_DIR / "models"
LLM_MODEL_PATH = MODELS_DIR / "llm" / "orca-mini-3b-gguf2-q4_0.gguf"

WHISPER_MODEL_PATH = Path(r"C:\Users\MONISHA\OneDrive\Desktop\clude\mock-interview-platform\models\whisper\ggml-small.en-q5_1.bin")
EMBEDDINGS_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# LLM generation tuning
LLM_MAX_TOKENS = 320
LLM_TEMPERATURE = 0.25
LLM_TOP_P = 0.90
LLM_NUM_RETRIES = 1
LLM_RETRY_TEMPERATURE = 0.15
LLM_RETRY_TOP_P = 0.9

# Threads: use available CPU cores up to 8 by default
CPU_COUNT = multiprocessing.cpu_count()
LLM_NUM_THREADS = int(os.environ.get("LLM_NUM_THREADS", max(1, min(CPU_COUNT, 8))))

# Optional timeout (seconds)
LLM_REQUEST_TIMEOUT = int(os.environ.get("LLM_REQUEST_TIMEOUT", 60))

# Whisper / ASR settings
WHISPER_CPP_PATH = MODELS_DIR / "whisper" / "whisper.cpp"

if os.name == "nt":
    WHISPER_MAIN_PATH = WHISPER_CPP_PATH / "whisper-cli.exe"
else:
    WHISPER_MAIN_PATH = WHISPER_CPP_PATH / "whisper-cli"

WHISPER_BEAM_SIZE = int(os.environ.get("WHISPER_BEAM_SIZE", 1))
WHISPER_NO_SPEECH_THRESHOLD = float(os.environ.get("WHISPER_NO_SPEECH_THRESHOLD", 0.6))

# Evaluation thresholds
SIMILARITY_THRESHOLD_EXCELLENT = 0.85
SIMILARITY_THRESHOLD_GOOD = 0.70
SIMILARITY_THRESHOLD_AVERAGE = 0.55

# Create necessary directories (safe, idempotent)
MODELS_DIR.mkdir(parents=True, exist_ok=True)
(MODELS_DIR / "llm").mkdir(parents=True, exist_ok=True)
(MODELS_DIR / "whisper").mkdir(parents=True, exist_ok=True)













'''import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).parent.parent
BACKEND_DIR = Path(__file__).parent

# Database
SQLALCHEMY_DATABASE_URI = f'sqlite:///{BACKEND_DIR}/instance/interviews.db'
SQLALCHEMY_TRACK_MODIFICATIONS = False
SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# Upload settings
UPLOAD_FOLDER = BASE_DIR / 'uploads'
UPLOAD_FOLDER.mkdir(exist_ok=True)
MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB max file size

# Model paths
MODELS_DIR = BASE_DIR / 'models'
LLM_MODEL_PATH = MODELS_DIR / 'llm' / 'orca-mini-3b-gguf2-q4_0.gguf'
WHISPER_MODEL_PATH = MODELS_DIR / 'whisper' / 'whisper.cpp' / 'models' / 'ggml-small.en-q5_1.bin'
EMBEDDINGS_MODEL_NAME = 'sentence-transformers/all-MiniLM-L6-v2'

# LLM settings
LLM_MAX_TOKENS = 120
LLM_TEMPERATURE = 0.35
LLM_TOP_P = 0.85

# Whisper settings (for whisper.cpp)
WHISPER_CPP_PATH = MODELS_DIR / 'whisper' / 'whisper.cpp'
WHISPER_MAIN_PATH = WHISPER_CPP_PATH / 'main'

# Evaluation settings
SIMILARITY_THRESHOLD_EXCELLENT = 0.85
SIMILARITY_THRESHOLD_GOOD = 0.70
SIMILARITY_THRESHOLD_AVERAGE = 0.55

# Create necessary directories
MODELS_DIR.mkdir(exist_ok=True)
(MODELS_DIR / 'llm').mkdir(exist_ok=True)
(MODELS_DIR / 'whisper').mkdir(exist_ok=True)

'''
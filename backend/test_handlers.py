# test_handlers.py
import logging
from utils.llm_handler import get_llm_handler
from utils.whisper_handler import get_whisper_handler

logging.basicConfig(level=logging.INFO)

def test_llm():
    print("=== LLM handler test ===")
    handler = get_llm_handler()
    try:
        questions = handler.generate_questions(
            "Software Engineer",
            "Work on backend systems and APIs",
            "Technical",
            num_questions=5
        )
        print("Generated questions (or fallback):")
        for i, q in enumerate(questions, 1):
            print(f"{i}. {q}")
    except Exception as e:
        print("LLM test exception:", repr(e))

def test_whisper():
    print("\n=== Whisper handler test ===")
    wh = get_whisper_handler()
    # Use a non-existent file on purpose to verify fallback handling
    try:
        result = wh.transcribe("non_existent_file.wav")
        print("Transcription result:", result)
    except Exception as e:
        print("Whisper test exception:", repr(e))

if __name__ == "__main__":
    test_llm()
    test_whisper()

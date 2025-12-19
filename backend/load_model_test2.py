# load_model_test2.py
import traceback
from pathlib import Path
import config

p = Path(config.LLM_MODEL_PATH)
model_dir = str(p.parent)
model_name = str(p.name)

print("LLM_MODEL_PATH:", p)
print("Model dir:", model_dir)
print("Model name:", model_name)
print("Exists?:", p.exists(), "Is file?:", p.is_file())
print()

# Try three variants and show full tracebacks
attempts = []

# Attempt A: named args: model_name (filename) + model_path (directory)
def try_A():
    print("Attempt A: GPT4All(model_name=filename, model_path=directory, allow_download=False)")
    try:
        from gpt4all import GPT4All
        m = GPT4All(model_name=model_name, model_path=model_dir, allow_download=False)
        print("Attempt A SUCCESS: model object:", type(m))
        return True
    except Exception:
        print("Attempt A FAILED: traceback:")
        traceback.print_exc()
        return False

# Attempt B: pass file path as single positional argument (some bindings accept this)
def try_B():
    print("\nAttempt B: GPT4All(str(model_file_path), n_threads=...)")
    try:
        from gpt4all import GPT4All
        m = GPT4All(str(p))
        print("Attempt B SUCCESS: model object:", type(m))
        return True
    except Exception:
        print("Attempt B FAILED: traceback:")
        traceback.print_exc()
        return False

# Attempt C: same as A but allow_download=True (may auto-download compatible model)
def try_C():
    print("\nAttempt C: GPT4All(model_name=filename, model_path=directory, allow_download=True)")
    try:
        from gpt4all import GPT4All
        m = GPT4All(model_name=model_name, model_path=model_dir, allow_download=True)
        print("Attempt C SUCCESS: model object:", type(m))
        return True
    except Exception:
        print("Attempt C FAILED: traceback:")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    ok = try_A()
    if not ok:
        ok = try_B()
    if not ok:
        ok = try_C()
    print("\nFinal result: succeeded?" , ok)

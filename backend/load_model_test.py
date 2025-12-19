# load_model_test.py
import traceback
import config
from pathlib import Path

print("Config LLM_MODEL_PATH:", config.LLM_MODEL_PATH)
p = Path(config.LLM_MODEL_PATH)
print("Exists?:", p.exists())
print("Is file?:", p.is_file())
print("Absolute path:", p.resolve())

print("\nNow attempting to import and instantiate GPT4All (this may print a full traceback):\n")

try:
    from gpt4all import GPT4All
    print("Imported gpt4all.GPT4All OK — attempting to construct model object...")
    try:
        m = GPT4All(model_name=str(p.name), model_path=str(p), allow_download=False)
        print("SUCCESS: GPT4All model object:", type(m))
    except Exception as e:
        print("Model instantiation failed:")
        traceback.print_exc()
except Exception as e:
    print("Importing gpt4all failed:")
    traceback.print_exc()

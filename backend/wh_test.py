from pydub.generators import Sine
from pydub import AudioSegment

# generate 1 second tone (not speech, but test file for pipeline)
tone = Sine(440).to_audio_segment(duration=1000)  # 1s at 440Hz
tone = tone - 6  # reduce volume

out = "test_tone.wav"
tone.export(out, format="wav")
print("WAV written:", out)

# Try transcribing with whisper handler
from utils.whisper_handler import get_whisper_handler

wh = get_whisper_handler()

print("Calling transcribe()...")
print(wh.transcribe(out))

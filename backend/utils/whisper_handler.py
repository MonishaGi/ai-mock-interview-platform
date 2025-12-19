# whisper_handler.py
import subprocess
import os
import logging
import tempfile
import time
import shlex
from pathlib import Path

from pydub import AudioSegment, silence

import config

logger = logging.getLogger(__name__)

class WhisperHandler:
    def __init__(self):
        self.model_path = Path(config.WHISPER_MODEL_PATH)
        self.whisper_main = Path(getattr(config, "WHISPER_MAIN_PATH", config.WHISPER_CPP_PATH / "main"))

    def _find_whisper_executable(self):
        candidates = [
            self.whisper_main,
            self.whisper_main.with_suffix(".exe"),
            self.whisper_main.parent / "whisper-cli.exe",
            self.whisper_main.parent / "whisper-cli",
            self.whisper_main.parent / "main.exe",
            self.whisper_main.parent / "main"
        ]
        for p in candidates:
            if p and Path(p).exists():
                return str(p)
        return None

    def _trim_and_compact(self, input_path: str) -> str:
        audio = AudioSegment.from_file(input_path)

        def detect_leading_silence(sound, silence_thresh=-40.0, chunk_size=10):
            trim_ms = 0
            while trim_ms < len(sound):
                chunk = sound[trim_ms:trim_ms + chunk_size]
                if chunk.dBFS > silence_thresh:
                    break
                trim_ms += chunk_size
            return trim_ms

        silence_thresh = -40.0
        start_trim = detect_leading_silence(audio, silence_thresh=silence_thresh)
        end_trim = detect_leading_silence(audio.reverse(), silence_thresh=silence_thresh)
        trimmed = audio[start_trim:len(audio) - end_trim]

        # len() returns milliseconds
        if len(trimmed) < 250:
            return input_path

        min_silence_len = 500
        keep_silence = 120
        chunks = silence.split_on_silence(
            trimmed,
            min_silence_len=min_silence_len,
            silence_thresh=silence_thresh,
            keep_silence=keep_silence
        )

        tmp_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp_wav.close()
        out_path = tmp_wav.name

        if not chunks:
            trimmed.export(out_path, format="wav")
            return out_path

        combined = chunks[0]
        for c in chunks[1:]:
            combined += AudioSegment.silent(duration=keep_silence) + c

        combined.export(out_path, format="wav")
        return out_path

    def _run_subprocess_try_variants(self, exec_path: str, audio_path: str, threads: int, beam: int, timeout: int):
        audio_path = str(audio_path)
        model_path = str(self.model_path)

        cmds = []
        cmds.append([exec_path, "-m", model_path, "-f", audio_path, "-t", str(threads), "--beam-size", str(beam), "-otxt"])
        cmds.append([exec_path, "-m", model_path, "-f", audio_path, "-t", str(threads), "-bs", str(beam), "-otxt"])
        cmds.append([exec_path, "-m", model_path, "-f", audio_path, "-otxt"])

        last_err = None
        for cmd in cmds:
            try:
                logger.info("Running whisper command: " + " ".join(shlex.quote(x) for x in cmd))
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
                if proc.returncode != 0:
                    last_err = proc.stderr or proc.stdout or f"rc={proc.returncode}"
                    logger.warning(f"whisper returned {proc.returncode}. stderr (truncated): {str(proc.stderr)[:400]}")
                    continue
                return proc.returncode, proc.stdout, proc.stderr
            except subprocess.TimeoutExpired:
                logger.error("whisper subprocess timed out for command: " + " ".join(cmd))
                return -1, "", "timeout"
            except Exception as e:
                last_err = str(e)
                logger.warning(f"whisper invocation exception: {e}")

        return -1, "", last_err or "unknown error"

    def transcribe(self, audio_path):
        try:
            if not os.path.exists(audio_path):
                raise FileNotFoundError(f"Audio file not found: {audio_path}")

            exec_path = self._find_whisper_executable()
            if not exec_path:
                logger.error(f"whisper.cpp executable not found at {self.whisper_main}")
                return self._fallback_transcription()

            t0 = time.time()
            try:
                processed_audio = self._trim_and_compact(audio_path)
            except Exception as e:
                logger.warning(f"Audio preprocessing failed, using original file: {e}")
                processed_audio = audio_path
            t_pre = time.time() - t0
            logger.info(f"Audio preprocessing took {t_pre:.2f}s (input: {audio_path})")

            threads = getattr(config, "LLM_NUM_THREADS", 4)
            beam = getattr(config, "WHISPER_BEAM_SIZE", 1)
            timeout = getattr(config, "LLM_REQUEST_TIMEOUT", 60)

            t0 = time.time()
            rc, out, err = self._run_subprocess_try_variants(exec_path, processed_audio, threads, beam, timeout)
            t_asr = time.time() - t0
            logger.info(f"whisper.cpp subprocess took {t_asr:.2f}s (rc={rc})")

            txt_path = Path(processed_audio).with_suffix(".txt")
            transcription = None
            if txt_path.exists():
                try:
                    transcription = txt_path.read_text(encoding="utf-8").strip()
                finally:
                    try:
                        txt_path.unlink()
                    except Exception:
                        pass

            if not transcription:
                stdout_text = (out or "").strip()
                stderr_text = (err or "").strip()

                def _is_noise(s: str) -> bool:
                    if not s:
                        return True
                    lower = s.lower()
                    if 'usage:' in lower or 'unknown argument' in lower or 'deprecated' in lower or 'error:' in lower or 'warning:' in lower or 'options:' in lower:
                        return True
                    return False

                if stdout_text:
                    transcription = stdout_text
                elif stderr_text and not _is_noise(stderr_text):
                    transcription = stderr_text
                else:
                    logger.error("No usable transcription from whisper (no txt file, stdout empty or stderr is noise).")
                    return self._fallback_transcription()

            if processed_audio != audio_path and os.path.exists(processed_audio):
                try:
                    os.remove(processed_audio)
                except Exception:
                    pass

            transcription = transcription.strip()
            if not transcription:
                return self._fallback_transcription()
            return transcription

        except subprocess.TimeoutExpired:
            logger.error("Whisper transcription timed out")
            return self._fallback_transcription()
        except Exception as e:
            logger.error(f"Error transcribing audio: {e}")
            return self._fallback_transcription()

    def _fallback_transcription(self):
        return "[Transcription unavailable - please ensure whisper.cpp and model are properly installed]"

# Lazy factory
_whisper_handler = None

def get_whisper_handler():
    global _whisper_handler
    if _whisper_handler is None:
        _whisper_handler = WhisperHandler()
    return _whisper_handler


# Backwards-compatible lazy proxy named `whisper_handler`
# so old code that does `from utils.whisper_handler import whisper_handler` keeps working.
class _LazyWhisperProxy:
    def __init__(self):
        self._inst = None

    def _ensure(self):
        if self._inst is None:
            self._inst = get_whisper_handler()

    def __getattr__(self, name):
        self._ensure()
        return getattr(self._inst, name)

    def __repr__(self):
        if self._inst is None:
            return "<Lazy whisper_handler (not initialized)>"
        return repr(self._inst)

# Create the proxy instance that routes.imports expect
whisper_handler = _LazyWhisperProxy()









'''import subprocess
import os
import logging
from pathlib import Path
import config

logger = logging.getLogger(__name__)

class WhisperHandler:
    def __init__(self):
        self.model_path = config.WHISPER_MODEL_PATH
        self.whisper_main = config.WHISPER_MAIN_PATH
    
    def transcribe(self, audio_path):
        """Transcribe audio file using whisper.cpp"""
        try:
            # Ensure audio file exists
            if not os.path.exists(audio_path):
                raise FileNotFoundError(f"Audio file not found: {audio_path}")
            
            # Check if whisper.cpp is built
            if not os.path.exists(self.whisper_main):
                logger.error(f"whisper.cpp main executable not found at {self.whisper_main}")
                return self._fallback_transcription()
            
            # Run whisper.cpp
            output_file = audio_path.replace('.webm', '.txt').replace('.wav', '.txt')
            
            cmd = [
                str(self.whisper_main),
                '-m', str(self.model_path),
                '-f', audio_path,
                '-otxt',
                '-of', output_file.replace('.txt', '')
            ]
            
            logger.info(f"Running whisper.cpp: {' '.join(cmd)}")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                logger.error(f"whisper.cpp error: {result.stderr}")
                return self._fallback_transcription()
            
            # Read transcription
            if os.path.exists(output_file):
                with open(output_file, 'r') as f:
                    transcription = f.read().strip()
                os.remove(output_file)  # Clean up
                return transcription
            else:
                logger.error("Transcription file not created")
                return self._fallback_transcription()
                
        except subprocess.TimeoutExpired:
            logger.error("Whisper transcription timed out")
            return self._fallback_transcription()
        except Exception as e:
            logger.error(f"Error transcribing audio: {e}")
            return self._fallback_transcription()
    
    def _fallback_transcription(self):
        """Fallback when whisper.cpp fails"""
        return "[Transcription unavailable - please ensure whisper.cpp is properly installed]"

# Global instance
whisper_handler = WhisperHandler()'''
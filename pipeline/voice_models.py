"""Download the voice models with retries (Hugging Face sometimes answers 429 "too many requests"),
so that tts.py can then run with HF_HUB_OFFLINE=1. With a filled cache this only checks and returns.

Usage: python voice_models.py narration|others
"""
import sys
import time


def fetch(part):
    from huggingface_hub import snapshot_download
    snapshot_download("Systran/faster-whisper-small.en")
    if part == "narration":
        snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice")
    else:
        from chatterbox.tts import ChatterboxTTS
        ChatterboxTTS.from_pretrained(device="cpu")


if __name__ == "__main__":
    for i in range(1, 8):
        try:
            fetch(sys.argv[1])
            break
        except Exception as e:
            print(f"try {i}: {type(e).__name__}: {e}", flush=True)
            if i == 7:
                raise
            time.sleep(30 * i)

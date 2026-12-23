"""Install the multilingual speech model locally for offline transcription."""
from pathlib import Path
import requests

folder = Path(__file__).resolve().parents[1] / ".venv/whisper-base"
folder.mkdir(parents=True, exist_ok=True)
for name in ("config.json", "tokenizer.json", "vocabulary.txt", "model.bin"):
    target = folder / name
    if target.is_file():
        continue
    url = f"https://huggingface.co/Systran/faster-whisper-base/resolve/main/{name}"
    with requests.get(url, stream=True, timeout=90) as response:
        if not response.ok:
            raise RuntimeError(f"{name}: download failed ({response.status_code})")
        tmp = target.with_suffix(".partial")
        with tmp.open("wb") as file:
            for chunk in response.iter_content(1024 * 1024):
                file.write(chunk)
        tmp.replace(target)
    print(name, target.stat().st_size)

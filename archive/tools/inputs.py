"""Private, temporary input handles for PDF text and audio transcription."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from secrets import token_urlsafe
from threading import Lock, Timer
from pypdf import PdfReader


class InputError(Exception):
    pass


@dataclass
class Passage:
    start: float
    text: str


def pdf_text(data):
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise InputError("Unlock the PDF before importing it.")
        return page_text((page.extract_text() or "" for page in reader.pages))
    except InputError:
        raise
    except Exception as exc:
        raise InputError("Could not read the PDF. Check that it opens and is unlocked.") from exc


def page_text(pages):
    passages = []
    for number, page in enumerate(pages, 1):
        text = " ".join(page.split())
        if not text:
            continue
        while text:
            cut = len(text)
            if cut > 2800:
                cut = max(text.rfind(". ", 1400, 2800)+1, 0)
                if not cut:
                    cut = text.rfind(" ", 1500, 2800)
                if cut <= 0:
                    cut = 2800
            passages.append(Passage(number, text[:cut]))
            text = text[cut:].strip()
    if not passages:
        raise InputError("No readable text found. Use a PDF with selectable text or run OCR first.")
    return passages


@lru_cache(maxsize=1)
def speech_model():
    from faster_whisper import WhisperModel
    path = Path(__file__).resolve().parents[1] / ".venv/whisper-base"
    if not (path / "model.bin").exists():
        raise InputError("Speech model missing. Run tools/setup_audio.py on the Mac.")
    return WhisperModel(str(path), device="cpu", compute_type="int8", local_files_only=True)


def transcript(data):
    try:
        segments, _ = speech_model().transcribe(BytesIO(data), task="translate",
                                                 vad_filter=True, beam_size=3)
        lines = [Passage(s.start, s.text.strip()) for s in segments if s.text.strip()]
    except InputError:
        raise
    except Exception as exc:
        raise InputError("Could not transcribe this audio. Try an M4A, MP3, WAV or WebM recording.") from exc
    if not lines:
        raise InputError("No speech detected. Record a longer clip with clear speech.")
    return lines


worker = ThreadPoolExecutor(max_workers=1)
lock = Lock()
uploads = {}


def expire(key):
    with lock:
        uploads.pop(key, None)


def register(kind, title, data):
    key = kind + ":" + token_urlsafe(24)
    with lock:
        if len(uploads) >= 12:
            complete = [k for k, (_, f) in uploads.items() if f.done()]
            if not complete:
                raise InputError("Several files are processing. Try again shortly.")
            uploads.pop(complete[0])
        loader = page_text if isinstance(data, list) else pdf_text
        future = worker.submit(loader if kind == "pdf" else transcript, data)
        uploads[key] = (title, future)
    def cleanup(_):
        timer = Timer(3600, expire, args=(key,))
        timer.daemon = True
        timer.start()
    future.add_done_callback(cleanup)
    return key


def lookup(key):
    with lock:
        if key not in uploads:
            raise InputError("That import expired. Select the file again.")
        return uploads[key]

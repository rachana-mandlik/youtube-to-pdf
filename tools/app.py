import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from io import BytesIO
from pypdf import PdfReader
from functools import lru_cache
from time import monotonic
if __package__:
    from . import inputs, chapters
    from .notes import summary
else:
    import inputs, chapters
    from notes import summary
import re
from html import escape
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

import requests
from flask import Flask, request, Response, send_from_directory
from playwright.sync_api import sync_playwright
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, RequestBlocked

ROOT = Path(__file__).resolve().parent
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT.parent / ".venv/browsers"))
app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=8192, TRUSTED_HOSTS=["127.0.0.1", "localhost"])


def video_id(value):
    value = value.strip()
    if value.startswith("ttps://"):
        value = "h" + value
    url = urlsplit(value if "://" in value else "https://" + value)
    path = url.path.strip("/")
    if url.scheme not in ("http", "https"):
        return
    if url.hostname in ("youtu.be", "www.youtu.be"):
        key = path
    elif url.hostname in ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"):
        if path == "watch":
            key = parse_qs(url.query).get("v", [""])[0]
        elif path.partition("/")[0] in ("shorts", "embed", "live"):
            key = path.partition("/")[2]
        else:
            return
    else:
        return
    if re.fullmatch(r"[a-zA-Z0-9_-]{11}", key):
        return key


class Session(requests.Session):
    def request(self, *args, **kwargs):
        kwargs.setdefault("timeout", 15)
        response = super().request(*args, **kwargs)
        if urlsplit(response.url).path == "/watch" and response.ok:
            self.marks = chapters.chapter_marks(response.text)
        return response


class EnglishUnavailable(Exception):
    pass


def english_captions(tracks):
    ordered = sorted(tracks, key=lambda t: t.is_generated)
    for track in ordered:
        if track.language_code.lower().split("-")[0] == "en":
            captions = track.fetch()
            if any(line.text.strip() for line in captions):
                return captions
    for track in ordered:
        if any(lang.language_code == "en" for lang in track.translation_languages):
            captions = track.translate("en").fetch()
            if any(line.text.strip() for line in captions):
                return captions
    raise EnglishUnavailable


def fetch(key):
    with Session() as session:
        tracks = list(YouTubeTranscriptApi(http_client=session).list(key))
        if not tracks:
            raise TranscriptsDisabled(key)
        captions = english_captions(tracks)
        info = session.get("https://www.youtube.com/oembed", params={
            "url": "https://www.youtube.com/watch?v=" + key, "format": "json"})
        info.raise_for_status()
        return info.json()["title"], chapters.VideoCaptions(captions, getattr(session, "marks", []))


def render(title, key, captions):
    blocks = []
    for line in captions:
        if not line.text.strip():
            continue
        if not blocks or line.start - blocks[-1][0] >= 30:
            blocks.append((int(line.start), []))
        blocks[-1][1].append(line.text.strip())
    if not blocks:
        raise TranscriptsDisabled(key)
    html = f"""<!doctype html><meta charset=utf-8><title>{escape(title)}</title>
    <style>body{{font:12pt/1.6 Arial;color:#20283c;overflow-wrap:anywhere}}
    h1{{font: bold 24pt/1.2 Arial;margin:12px 0}}
    a,b{{color:#5145bc;font:bold 10pt Arial}}
    section{{display:flex;gap:22px;margin-top:22px;break-inside:avoid}}
    b{{padding-top:5px;min-width:50px}}</style>
    <b>ENGLISH TRANSCRIPT</b><h1 dir=auto>{escape(title)}</h1>
    <a href="https://youtu.be/{key}">youtu.be/{key}</a>"""
    if ":" in key:
        html = html.split('<a href=')[0]
    for start, lines in blocks:
        html += f'<section><b>{start//60:02}:{start%60:02}</b><div dir="auto">{escape(" ".join(lines))}</div></section>'
    return print_pdf(html)


def print_pdf(html, markdown=False):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(java_script_enabled=markdown)
        if markdown:
            page.route("**/*", lambda route: route.abort())
            page.set_content('<!doctype html><meta charset="utf-8"><title>Study notes</title>')
            page.add_style_tag(path=ROOT / 'print.css')
            for script in ('marked/lib/marked.umd.js', 'mermaid/dist/mermaid.min.js'):
                page.add_script_tag(path=ROOT.parent / 'node_modules' / script)
            page.evaluate((ROOT / "print.js").read_text(), html)
        else:
            page.set_content(html)
        def export():
            return page.pdf(format="A4", margin=dict.fromkeys(["top","bottom","left","right"], "20mm"),
                            display_header_footer=True, header_template="<span></span>",
                            footer_template='<div style="font:10px Arial;width:100%;text-align:center"><span class="pageNumber"></span> / <span class="totalPages"></span></div>')
        data = export()
        if markdown:
            count = len(PdfReader(BytesIO(data)).pages)
            for level in range(1, 9):
                if count <= 200:
                    break
                page.evaluate((ROOT / "fit.js").read_text(),
                              {"level": level, "budget": max(80, int(900 * 180 / count / max(1, level-3)))})
                data = export()
                count = len(PdfReader(BytesIO(data)).pages)
            if not 3 <= count <= 200:
                raise PageLimitError
        browser.close()
        return data


@app.get("/reader/<name>")
def reader_asset(name):
    if name not in ("pdf.min.mjs", "pdf.worker.min.mjs"):
        return "Not found", 404
    return send_from_directory(ROOT.parent / "node_modules/pdfjs-dist/legacy/build",
                               name, mimetype="text/javascript")


@app.post("/import/text")
def import_text():
    if not request.is_json or request.headers.get("X-Study-Upload") != "1":
        return "Invalid document.", 400
    request.max_content_length = 32 * 1024 * 1024
    payload = request.get_json(silent=True)
    pages = payload.get("pages") if isinstance(payload, dict) else None
    if not isinstance(pages, list) or not pages or not all(isinstance(s, str) for s in pages):
        return "No readable pages received.", 422
    title = Path(str(payload.get("name", ""))).stem[:180] or "Study notes"
    try:
        return {"source": inputs.register("pdf", title, pages)}
    except inputs.InputError as exc:
        return str(exc), 422


@app.post("/import/<kind>")
def upload(kind):
    if kind not in ("audio", "pdf") or request.headers.get("X-Study-Upload") != "1":
        return "Invalid upload.", 400
    request.max_content_length = 100 * 1024 * 1024
    file = request.files.get("file")
    if not file:
        return "Select a file first.", 400
    data = file.read()
    if not data:
        return "This file is empty.", 400
    title = Path(file.filename).stem[:180] or "Study notes"
    try:
        return {"source": inputs.register(kind, title, data)}
    except inputs.InputError as exc:
        return str(exc), 422


@app.get("/")
def index():
    return Response((ROOT.parent / "docs/index.html").read_text(), headers={"Cache-Control":"no-store"})


@lru_cache(maxsize=8)
def cached_video(key, period):
    return fetch(key)


class PageLimitError(Exception):
    pass


# Let mobile clients poll while the local model works through a long lecture.
pool = ThreadPoolExecutor(max_workers=1)
renderer = ThreadPoolExecutor(max_workers=1)
jobs_lock = Lock()
jobs = {}


def load_source(key):
    if ":" in key:
        title, future = inputs.lookup(key)
        return title, future.result()
    return cached_video(key, int(monotonic() // 900))


def prepare(key):
    with jobs_lock:
        jobs[key]["phase"] = "source"
    title, captions = load_source(key)
    def report(done, total):
        with jobs_lock:
            jobs[key].update(progress=(done, total), phase="writing")
    source = summary(title, key, captions, report)
    with jobs_lock:
        jobs[key].update(finished=monotonic(), phase="written")
    return title, source


def idle(job):
    return job["future"].done() and ("pdf" not in job or job["pdf"].done())


def get_job(key):
    with jobs_lock:
        now = monotonic()
        for video, entry in list(jobs.items()):
            if idle(entry) and now - entry["finished"] > 900:
                del jobs[video]
        if key not in jobs:
            if len(jobs) >= 8:
                completed = [k for k in jobs if idle(jobs[k])]
                if not completed:
                    return None
                del jobs[completed[0]]
            jobs[key] = dict(progress=(0, 0), finished=now, phase="queued",
                             token=secrets.token_urlsafe(24), future=pool.submit(prepare, key))
        return jobs[key]


def render_job(job, source):
    try:
        return print_pdf(source, markdown=True)
    finally:
        with jobs_lock:
            job["finished"] = monotonic()


def attachment(title, data, notes, markdown, inline=False):
    from urllib.parse import quote
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', '-', title).strip(' .')
    name = name.encode()[:230].decode(errors="ignore") or "Study notes"
    if notes:
        name += " - Summary"
    disposition = "inline" if inline else "attachment"
    return Response(data, mimetype="text/markdown" if markdown else "application/pdf", headers={
        "Content-Disposition": disposition + "; filename*=UTF-8''" + quote(name + (".md" if markdown else ".pdf")),
        "Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


@app.get("/ready/<token>")
def ready(token):
    with jobs_lock:
        job = next((item for item in jobs.values() if secrets.compare_digest(
            item["token"].encode(), token.encode())), None)
        if (not job or not idle(job) or "pdf" not in job or
                job["pdf"].exception() or monotonic()-job["finished"] > 900):
            return "This link expired. Return to Study Notes and tap Summary PDF again.", 410
    title, _ = job["future"].result()
    return attachment(title, job["pdf"].result(), True, False, request.args.get("view")=="1")


@app.post("/markdown")
@app.post("/summary")
@app.post("/pdf")
def pdf():
    if not request.is_json:
        return "Expected a YouTube link.", 400
    try:
        key = video_id(str(request.json.get("url","")).strip()) if isinstance(request.json, dict) else None
    except ValueError:
        key = None
    imported = request.json.get("source") if isinstance(request.json, dict) else None
    if isinstance(imported, str) and imported.startswith(("audio:", "pdf:")):
        key = imported
        try:
            _, future = inputs.lookup(key)
            if not future.done():
                return {"processing": True}, 202
            future.result()
        except inputs.InputError as exc:
            return str(exc), 422
    if not key:
        return "Paste a valid YouTube video link.", 400
    try:
        notes = request.path != "/pdf"
        markdown = request.path == "/markdown"
        if notes:
            job = get_job(key)
            if job is None:
                return "Several videos are being processed. Try again shortly.", 503
            if request.json.get("poll") and not job["future"].done():
                done, total = job["progress"]
                return {"done": done, "total": total, "phase": job["phase"]}, 202
            try:
                title, source = job["future"].result()
            except Exception:
                with jobs_lock:
                    if jobs.get(key) is job:
                        del jobs[key]
                raise
            if markdown:
                data = source.encode()
            else:
                with jobs_lock:
                    if "pdf" not in job:
                        job["pdf"] = renderer.submit(render_job, job, source)
                    future = job["pdf"]
                if request.json.get("poll") and not future.done():
                    return {"phase": "rendering"}, 202
                try:
                    data = future.result()
                except Exception:
                    with jobs_lock:
                        if job.get("pdf") is future:
                            job.pop("pdf")
                    raise
                if request.json.get("readyLink"):
                    return {"ready": "/ready/" + job["token"], "title": title}, 200, {"Cache-Control":"no-store"}
        else:
            title, captions = load_source(key)
            data = render(title, key, captions)
    except PageLimitError:
        return "Could not fit these notes within 3–200 pages. The full Markdown is available.", 422
    except EnglishUnavailable:
        return "YouTube has no English captions or English translation for this video.", 422
    except TranscriptsDisabled:
        return "This video has no accessible captions. Try another video.", 422
    except RequestBlocked:
        return "YouTube blocked this request. Please try again later.", 503
    except Exception:
        app.logger.exception("Transcript export failed")
        return "Couldn’t create the file. Check your input and try again.", 502
    return attachment(title, data, notes, markdown)


if __name__ == "__main__":
    app.run(port=5055)

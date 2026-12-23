import os
import re
from threading import BoundedSemaphore
from html import escape, unescape
from types import SimpleNamespace
from defusedxml.ElementTree import fromstring, ParseError
from defusedxml.common import DefusedXmlException
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

import requests
from flask import Flask, request, Response
from playwright.sync_api import sync_playwright
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, RequestBlocked

ROOT = Path(__file__).resolve().parent
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT.parent / ".venv/browsers"))
app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=2097152, TRUSTED_HOSTS=["127.0.0.1", "localhost"])


if os.getenv("RENDER_EXTERNAL_HOSTNAME"):
    app.config["TRUSTED_HOSTS"].append(os.environ["RENDER_EXTERNAL_HOSTNAME"])

export_slot = BoundedSemaphore(1)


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
        return super().request(*args, **kwargs)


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
        return info.json()["title"], captions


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
    for start, lines in blocks:
        html += f'<section><b>{start//60:02}:{start%60:02}</b><div dir="auto">{escape(" ".join(lines))}</div></section>'
    return print_pdf(html)


def print_pdf(html):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(java_script_enabled=False)
        page.set_content(html)
        def export():
            return page.pdf(format="A4", margin=dict.fromkeys(["top","bottom","left","right"], "20mm"),
                            display_header_footer=True, header_template="<span></span>",
                            footer_template='<div style="font:10px Arial;width:100%;text-align:center"><span class="pageNumber"></span> / <span class="totalPages"></span></div>')
        data = export()
        browser.close()
        return data


@app.get("/")
def index():
    return Response((ROOT.parent / "docs/index.html").read_text(), headers={"Cache-Control":"no-store"})


def phone_captions(payload):
    title, xml = payload.get("title"), payload["xml"]
    if not isinstance(title, str) or not 1 <= len(title) <= 200 or not isinstance(xml, str):
        raise ValueError
    root = fromstring(xml, forbid_dtd=True)
    if root.tag != "transcript" or not 1 <= len(root) <= 20000:
        raise ValueError
    captions = []
    total = 0
    for node in root:
        start = float(node.get("start", "-1"))
        text = unescape(node.text or "").strip()
        total += len(text)
        if node.tag != "text" or len(node) or not 0 <= start <= 604800 or total > 500000:
            raise ValueError
        captions.append(SimpleNamespace(start=start, text=text))
    return title, captions


@app.post("/pdf")
def pdf():
    if not request.is_json:
        return "Expected a YouTube link.", 400
    try:
        key = video_id(str(request.json.get("url","")).strip()) if isinstance(request.json, dict) else None
    except ValueError:
        key = None
    if not key:
        return "Paste a valid YouTube video link.", 400
    if not export_slot.acquire(blocking=False):
        return "Another PDF is being created. Please retry shortly.", 429
    try:
        if "xml" in request.json:
            try:
                title, captions = phone_captions(request.json)
            except (ParseError, DefusedXmlException, ValueError):
                return "Invalid caption data.", 400
        else:
            title, captions = fetch(key)
        data = render(title, key, captions)
    except EnglishUnavailable:
        return "YouTube has no English captions or English translation for this video.", 422
    except TranscriptsDisabled:
        return "This video has no accessible captions. Try another video.", 422
    except RequestBlocked:
        return "YouTube blocked this request. Please try again later.", 503
    except Exception:
        app.logger.exception("Transcript export failed")
        return "Couldn’t create the file. Check your input and try again.", 502
    finally:
        export_slot.release()
    from urllib.parse import quote
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', '-', title).strip(' .')
    name = name.encode()[:230].decode(errors="ignore") or key
    return Response(data, mimetype="application/pdf", headers={
        "Content-Disposition": "attachment; filename*=UTF-8''" + quote(name + ".pdf"),
        "Cache-Control": "no-store"})


if __name__ == "__main__":
    app.run(port=5055)

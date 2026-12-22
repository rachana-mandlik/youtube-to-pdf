from app import sync_playwright, video_id
from pathlib import Path
from pypdf import PdfReader
Path(".tmp").mkdir(exist_ok=True)

assert not video_id("https://fake.youtube.com/watch?v=aircAruvnKk")
assert video_id("youtube.com/shorts/aircAruvnKk") == "aircAruvnKk"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width":375,"height":680})
    page.goto("http://127.0.0.1:5055/")
    page.screenshot(path=".tmp/ui.png")
    page.fill("input","bad")
    page.click("button:first-of-type")
    page.get_by_text("Paste a valid YouTube video link.").wait_for(timeout=4000)
    page.fill("input","https://youtu.be/aircAruvnKk")
    with page.expect_download(timeout=45000) as event:
        page.click("button:first-of-type")
    file = event.value
    print(file.suggested_filename)
    assert file.path().read_bytes().startswith(b"%PDF")
    with page.expect_download(timeout=260000) as event:
        page.click("#summary")
    notes = event.value
    assert notes.suggested_filename.endswith(" - Summary.pdf")
    notes.save_as(".tmp/summary.pdf")
    assert notes.path().read_bytes().startswith(b"%PDF")
    assert 3 <= len(PdfReader(".tmp/summary.pdf").pages) <= 200
    with page.expect_download(timeout=30000) as event:
        page.click("#markdown")
    event.value.save_as(".tmp/summary.md")
    source = Path(".tmp/summary.md").read_text()
    assert "## Executive Summary" in source and "flowchart TD" in source
    assert "How the video unfolds" in source and "How it works" in source
    assert "xychart-beta" not in source
    browser.close()

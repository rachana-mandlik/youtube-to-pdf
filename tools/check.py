from app import sync_playwright, video_id
from pathlib import Path
import sys
Path(".tmp").mkdir(exist_ok=True)

assert not video_id("https://fake.youtube.com/watch?v=aircAruvnKk")
assert video_id("youtube.com/shorts/aircAruvnKk") == "aircAruvnKk"
with sync_playwright() as pw:
    mobile = len(sys.argv)>1
    browser = (pw.webkit if mobile else pw.chromium).launch()
    page = browser.new_page(viewport={"width":375,"height":680})
    page.goto(sys.argv[1] if mobile else "http://127.0.0.1:5055/")
    assert page.locator("button:visible").all_text_contents() == ["Transcript PDF"]
    assert page.locator("input:visible").count() == 1
    page.screenshot(path=".tmp/ui.png")
    page.fill("#url","bad")
    page.click("#download")
    page.get_by_text("Paste a valid YouTube video link.").wait_for(timeout=4000)
    page.fill("#url","https://youtu.be/aircAruvnKk")
    with page.expect_download(timeout=45000) as event:
        page.click("#download")
    file = event.value
    print(file.suggested_filename)
    assert file.path().read_bytes().startswith(b"%PDF")
    browser.close()

"""Smoke test imports and microphone controls with synthetic speech, never a live mic."""
from pathlib import Path
from time import sleep
import subprocess
import av
from app import sync_playwright
from pypdf import PdfReader

temp = Path(".tmp").resolve()
temp.mkdir(exist_ok=True)
if not (temp/"spoken.wav").exists():
    subprocess.run(["say", "-o", str(temp/"spoken.aiff"), "Today we are learning about water. The sun heats water and turns it into vapor. As the vapor cools, it forms clouds. Water returns to earth as rain."], check=True)
    with av.open(str(temp/"spoken.aiff")) as audio, av.open(str(temp/"spoken.wav"), "w") as out:
        stream = out.add_stream("pcm_s16le", rate=48000)
        for frame in audio.decode(audio=0):
            for packet in stream.encode(frame):
                out.mux(packet)
        for packet in stream.encode(None):
            out.mux(packet)
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=[
        '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
        '--use-file-for-fake-audio-capture='+str(temp/'spoken.wav')])
    page = browser.new_page(viewport={"width":375,"height":740})
    page.on("pageerror", lambda e: print(e, flush=True))
    page.goto("http://127.0.0.1:5055/")
    page.screenshot(path=temp/"newui.png",full_page=True)
    assert page.evaluate('document.body.scrollWidth <= innerWidth')

    def get(button, name):
        with page.expect_download(timeout=260000) as event:
            page.click(button)
        path=temp/name
        event.value.save_as(path)
        print(event.value.suggested_filename,flush=True)
        return path

    page.click('[data-tab=document]')
    sample=temp/'water.pdf'
    if not sample.exists():
        fixture=browser.new_page()
        fixture.set_content("<h1>The Water Cycle</h1><p>Sunlight heats water in lakes and oceans, turning liquid water into vapor. As the vapor cools, water condenses into droplets that form clouds. Water returns to the ground as rain.</p>")
        fixture.pdf(path=sample)
        fixture.close()
    page.set_input_files('#pdfFile',sample)
    page.screenshot(path=temp/'docui.png',full_page=True)
    assert get('#download','original.pdf').read_bytes()==sample.read_bytes()
    notes=PdfReader(get('#summary','document-notes.pdf'))
    assert len(notes.pages)>=3
    source=get('#markdown','doc.md').read_text()
    assert "Page 1" in source and "youtu.be" not in source
    page.click('[data-tab=audio]')
    page.click('#record')
    page.get_by_text("Stop recording",exact=False).wait_for(timeout=5000)
    sleep(8)
    page.click('#record')
    page.locator('#preview').wait_for()
    page.screenshot(path=temp/'micui.png',full_page=True)
    audio=PdfReader(get('#download','audio-transcript.pdf'))
    assert "water" in audio.pages[0].extract_text().lower()
    notes=PdfReader(get('#summary','audio-notes.pdf'))
    assert len(notes.pages)>=3
    source=get('#markdown','sound.md').read_text()
    assert 'Audio recording' in source and 'youtu.be' not in source
    browser.close()

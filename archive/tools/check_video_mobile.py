"""WebKit recovery check. Pass the server URL and a public YouTube URL."""
import sys
from pathlib import Path
from app import sync_playwright
from pypdf import PdfReader

temp=Path(".tmp")
temp.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser=pw.webkit.launch()
    page=browser.new_page(**pw.devices["iPhone 13"])
    page.on('pageerror', lambda e: print(e,flush=True))
    page.goto(sys.argv[1])
    page.fill('#url',sys.argv[2])
    page.click('#summary')
    page.wait_for_timeout(2000)
    if page.is_visible('#pause'):
        page.click('#pause')
        page.locator('#resume').wait_for(timeout=25000)
        page.reload()
        page.click('#resume')
        print("Resumed after reload",flush=True)
    last=''
    for i in range(150):
        status=page.inner_text('#status')
        if last!=status:
            print(status,flush=True)
            last=status
        if not page.is_disabled('#summary'):
            break
        page.wait_for_timeout(2000)
    assert page.is_visible('#ready'),last
    page.screenshot(path=temp/'ready.png',full_page=True)
    with page.expect_download(timeout=15000) as event:
        page.click('#savePdf')
    event.value.save_as(temp/'lesson.pdf')
    pdf=PdfReader(temp/'lesson.pdf')
    print(pdf.metadata.title,len(pdf.pages),flush=True)
    assert 3<=len(pdf.pages)<=200
    assert page.get_attribute('#viewPdf','href').endswith('?view=1')
    browser.close()

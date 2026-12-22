"""Run against the Mac Wi-Fi URL with Playwright WebKit and synthetic content."""
import json
import sys
from pathlib import Path
from app import sync_playwright
from pypdf import PdfReader

temp = Path(".tmp")
temp.mkdir(exist_ok=True)
with sync_playwright() as pw:
    fixture = pw.chromium.launch()
    page = fixture.new_page()
    page.set_content("<h1>The Water Cycle</h1><p>Sunlight heats water in lakes and oceans. Water evaporates and forms clouds. The water then returns to earth as rain.</p>")
    sample = page.pdf()
    fixture.close()
    browser = pw.webkit.launch()
    page = browser.new_page(**pw.devices["iPhone 13"])
    page.on('pageerror', lambda e: print(e, flush=True))
    page.on('console', lambda e: print(e.text[:180],flush=True) if e.type=='error' else None)
    page.goto(sys.argv[1])
    page.click('[data-tab=document]')
    page.set_input_files('#pdfFile',dict(name="Water cycle.pdf",mimeType="application/pdf",buffer=sample))
    uploads = []
    page.on('request',lambda r: uploads.append(r) if '/import/' in r.url else None)
    page.route('**/import/text',lambda route:route.abort())
    page.click('#summary')
    page.wait_for_function("!document.querySelector('#summary').disabled",timeout=55000)
    print(page.inner_text('#status'),flush=True)
    assert 'did not respond' in page.inner_text('#status')
    page.unroute('**/import/text')
    downloads=[]
    page.on("download",lambda file:downloads.append(file))
    page.click('#summary')
    page.wait_for_function("!document.querySelector('#summary').disabled",timeout=120000)
    print(page.inner_text('#status'),flush=True)
    page.wait_for_timeout(600)
    assert len(uploads)==2 and all(r.url.endswith('/import/text') for r in uploads)
    assert 'Sunlight' in json.loads(uploads[-1].post_data)['pages'][0]
    if not downloads:
        with page.expect_download(timeout=15000):
            page.click("#savePdf")
    assert downloads, "No PDF download received"
    downloads[0].save_as(temp/'phone.pdf')
    pdf=PdfReader(temp/'phone.pdf')
    assert len(pdf.pages)>=3 and 'Page 1' in pdf.pages[0].extract_text()
    print(len(pdf.pages), 'pages',len(sample),'PDF bytes',len(uploads[-1].post_data),'text payload bytes')
    browser.close()

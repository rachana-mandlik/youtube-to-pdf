"""Export the vector app mark at browser and iPhone icon sizes."""
from pathlib import Path
from app import sync_playwright

docs = Path(__file__).resolve().parents[1] / 'docs'
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page()
    page.set_content('<style>body{margin:0}svg{display:block;width:100%}</style>' + (docs/'logo.svg').read_text())
    for size in (32,180,512):
        page.set_viewport_size(dict(width=size,height=size))
        page.screenshot(path=docs/f'icon-{size}.png')
    browser.close()

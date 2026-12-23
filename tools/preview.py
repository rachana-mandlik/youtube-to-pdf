"""Capture the current phone layout for the GitHub README."""
from pathlib import Path
from app import sync_playwright

root = Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser = pw.webkit.launch()
    page = browser.new_page(viewport={"width": 390, "height": 510}, device_scale_factor=2)
    page.route("https://preview.github.io/**", lambda route: route.fulfill(path=root/"docs/index.html"))
    page.route("https://rachana-mandlik.github.io/**", lambda route: route.fulfill(path=root/"docs/icon-180.png"))
    page.goto("https://preview.github.io/#iphone")
    page.locator("summary").click()
    page.screenshot(path=root/".github/preview.png")
    browser.close()

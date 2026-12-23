# YouTube to PDF

Paste a public YouTube link and tap **Transcript PDF** to download a timestamped English transcript named after the video. The app prefers manual English captions, then automatic English captions, then YouTube's English translation. Videos without accessible English captions or translation cannot be exported.

## iPhone without a Mac

[Deploy to Render](https://render.com/deploy?repo=https://github.com/rachana-mandlik/youtube-to-pdf) using the included free web service blueprint. Open the resulting HTTPS service URL in Safari and bookmark it. GitHub Pages remains the local Wi-Fi launcher.

The hosted service is public. Anyone with its URL can request an export. It processes one export at a time and sends the video ID to YouTube. YouTube may block requests from hosting providers. Test a known captioned video before relying on this setup.

## Mac setup

Run these commands from the repository root with Python 3.10+.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
PLAYWRIGHT_BROWSERS_PATH=.venv/browsers .venv/bin/playwright install chromium --only-shell
.venv/bin/python tools/app.py
```

Open [YouTube to PDF](http://127.0.0.1:5055/). Test the running server with `.venv/bin/python tools/check.py`.

## Use an iPhone

Start the Wi-Fi server on your Mac. Replace `en0` if Wi-Fi uses another interface.

```sh
.venv/bin/python tools/lan.py "$(ipconfig getifaddr en0)/$(ipconfig getoption en0 subnet_mask)"
```

Open the printed URL in Safari. The [launcher](https://rachana-mandlik.github.io/youtube-to-pdf/) can remember the Mac's private IPv4 address. Recheck that address after changing networks. Stop the server with Control-C.

Use a trusted Wi-Fi network. The server uses plain HTTP and accepts connections from the local subnet. Keep your Mac awake during downloads.

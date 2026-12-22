# YouTube to PDF

Paste a public YouTube URL to download a timestamped PDF named after the video. Prefers human-written English captions, then automatic English captions, then YouTube translation into English. If none are available, no PDF is generated. YouTube may block requests from some networks.

## Mac setup

Run from the project directory with Python 3.10 or later.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
PLAYWRIGHT_BROWSERS_PATH=.venv/browsers .venv/bin/playwright install chromium --only-shell
.venv/bin/python tools/app.py
```

Open http://127.0.0.1:5055/ on the Mac. Run `.venv/bin/python tools/check.py` in another terminal for a live test.

## iPhone on trusted Wi-Fi

Run this instead of the Mac-only server, replacing en0 if needed.

```sh
.venv/bin/python tools/lan.py "$(ipconfig getifaddr en0)/$(ipconfig getoption en0 subnet_mask)"
```

Open the printed URL in Safari. Keep the Mac awake. Anyone on the same subnet can use this HTTP service until you stop it with Control-C. Use only on trusted networks.

GitHub Pages can publish the /docs directory on main. The Pages site remembers the Mac address in browser storage and opens the local app. Python and Chromium run on the Mac. The address can change when Wi-Fi reconnects.

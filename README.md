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

## English study notes

Use Summary PDF below Download PDF to generate a separate file with timestamped notes. The two buttons share a small in-memory caption cache (eight videos, refreshed at 15-minute boundaries).

For on-device summaries and diagrams, enable Apple Intelligence on a compatible Mac with macOS 26+ and the Swift command line tools. Run this from the project root after setup or whenever .tmp is cleared or Notes.swift changes.

```sh
mkdir -p .tmp
swiftc -parse-as-library tools/Notes.swift -o .tmp/notes
```

The Python server sends English captions to the local helper. Without it, or if generation fails, the PDF selects key excerpts. For very long videos (over 24 sections), it samples 24 sections across the video. Bar charts require an explicit percentage change such as “from 25% to 40%”. Generated notes and diagrams may contain errors. Use the linked timestamps to check the source.

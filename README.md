# Study Notes

Paste a public YouTube URL to download a timestamped PDF named after the video. Prefers human-written English captions, then automatic English captions, then YouTube translation into English. If none are available, no PDF is generated. YouTube may block requests from some networks.

## Input and output

- YouTube produces an English transcript and timestamped notes.
- Import PDF accepts documents with selectable text. Transcript PDF saves the original locally. Summary PDF and Markdown use extracted text and page numbers. Images and scanned pages require separate OCR.
- Record Audio records a microphone or accepts an audio file. Transcript PDF exports the English transcript. Summary PDF and Markdown use the transcription. The multilingual Whisper Base model runs on the Mac. Recognition and translation can be inaccurate.

Use files under 100 MB. PDF.js reads PDFs in your browser. The browser sends the filename and text by page to the Mac for notes, with a 32 MB text request limit. Audio files are sent to the Mac for transcription. Temporary input handles expire after an hour or earlier under load. Use trusted Wi-Fi only. The local network connection uses plain HTTP.

Microphone access requires a secure context. On the Mac use localhost. On iPhone, use the HTTPS recorder linked under Record Audio, save the file, then choose it in the local app. You can also save a Voice Memo to Files and select it. The standalone recorder does not upload audio.

## Mac setup

Run from the project directory with Python 3.10 or later.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python tools/setup_audio.py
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

## Study notes and Markdown

Use Node.js 22.13+ and run `npm ci --ignore-scripts` in the project root for the local Markdown and Mermaid renderers. For on-device generation enable Apple Intelligence on a compatible Mac with macOS 26+ and Swift command line tools. Run the following after setup, changes to Notes.swift or clearing .tmp.

```sh
mkdir -p .tmp
swiftc -parse-as-library tools/Notes.swift -o .tmp/notes-v3
```

Summary PDF renders the same GitHub-flavored Markdown available from Download Markdown source. The Markdown contains separate Mermaid fences. The two formats reuse generated notes within the same 15-minute cache window. YouTube notes use English captions only. The app does not inspect video frames. Generated text, diagrams and automatically detected data comparisons can contain errors. Verify them against linked timestamps.

The app processes all available English captions in chronological order, including the final section. The overview flowchart highlights up to 12 milestones. Every section gets a timestamped entry in the detailed notes. The page shows progress during generation. Keep the Mac awake and the browser page open. Large videos can take many minutes.

Study PDFs have 3–200 pages. The overview, concept explanations and review each start on a fresh page. For large documents the renderer first tightens spacing, then progressively reduces examples, diagrams, review questions and section length while retaining every topic heading. If these measures still cannot fit the document, the app offers the complete Markdown instead of silently cutting off the end. Markdown has no page limit. Transcript PDFs are unchanged.

When the model is unavailable it labels the affected sections and uses caption excerpts. The first flowchart follows timestamped topics in order. A second diagram may illustrate a multistep mechanism. Charts require explicit changes in a measured quantity with consistent units. Incidental numbers and simple ranges stay in the prose.

Run `.venv/bin/python tools/check_pages.py` to check the minimum and oversized documents with synthetic data. Run `.venv/bin/python -m unittest discover -s tools` for offline tests. The live browser test uses a public video and writes temporary downloads to .tmp.

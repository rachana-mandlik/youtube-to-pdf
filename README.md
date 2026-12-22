# Study Notes

Turn a YouTube video, a PDF or a recording into English study notes. Download a transcript, a formatted study PDF or editable Markdown. The app runs on a Mac and can serve an iPhone on the same trusted Wi-Fi network.

**Already set up?** Open the [Mac app](http://127.0.0.1:5055/) while the local server is running. On iPhone, use the address printed by the [Wi-Fi server](#use-an-iphone) or open the [GitHub Pages launcher](https://rachana-mandlik.github.io/youtube-to-pdf/). The Mac must stay awake during processing.

## Choose an input and output

| Input | Transcript PDF | Summary PDF and Markdown |
| --- | --- | --- |
| YouTube | English transcript named after the video | Study notes with links to approximate timestamps |
| Import PDF | Saves the original PDF unchanged on your device | Notes from selectable text with page references |
| Record Audio | English transcript of recorded or imported speech | Notes with approximate recording timestamps |

1. Select an option under **Input**. Paste a public video link, choose a PDF, or record or select audio.
2. Select **Transcript PDF**, **Summary PDF** or **Download Markdown source** under **Output**.
3. Keep the page open while the app processes the source. Long recordings and lectures can take several minutes.

On iPhone, tap **Open Summary PDF** to preview or **Download a copy** to save. If interrupted, return to the same tab and tap **Resume Summary PDF**. The Mac continues working while checking is paused. The result link expires after 15 minutes or earlier under load. Start a new request if the Mac server restarted.

Summary PDFs have **3–200 pages**. Very large PDFs may have condensed explanations. Download Markdown to keep the full generated notes. The page range applies only to Summary PDF.

## Set up the Mac

For the full experience use an Apple Intelligence-compatible Mac with macOS 26 or newer, Apple Intelligence enabled, Swift command line tools, Python 3.10+ and Node.js 22.13+ with npm. Internet access is needed for setup and YouTube. No paid API key is required.

From the repository root, install the Python packages, browser assets and local models before starting the server.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm ci --ignore-scripts
PLAYWRIGHT_BROWSERS_PATH=.venv/browsers .venv/bin/playwright install chromium --only-shell
mkdir -p .tmp
swiftc -parse-as-library tools/Notes.swift -o .tmp/notes-v4
.venv/bin/python tools/setup_audio.py
```

On Apple Silicon, install the local lesson editor in its own environment. The model download is about 2.3 GB. Skip this block to use the Swift fallback.

```sh
python3 -m venv .venv/teacher
.venv/teacher/bin/python -m pip install mlx-lm==0.31.3
.venv/bin/python tools/setup_teacher.py
```

The audio setup command downloads the multilingual Whisper Base model for audio. Skip it if you only use PDFs and YouTube. Rebuild the Swift helper after editing [Notes.swift](tools/Notes.swift) or clearing `.tmp/`. If neither local model is available, the app uses labelled excerpts for affected sections.

For Mac-only access, run the following command and open [Study Notes](http://127.0.0.1:5055/).

```sh
.venv/bin/python tools/app.py
```

## Use an iPhone

Start the Wi-Fi server on your Mac. Replace `en0` if Wi-Fi uses another interface.

```sh
.venv/bin/python tools/lan.py "$(ipconfig getifaddr en0)/$(ipconfig getoption en0 subnet_mask)"
```

Open the printed URL in Safari. The [launcher](https://rachana-mandlik.github.io/youtube-to-pdf/) can remember the Mac's private IPv4 address. Recheck that address after changing networks. Stop the server with Control-C.

For microphone access on iPhone, open the [HTTPS recorder](https://rachana-mandlik.github.io/youtube-to-pdf/#record), record, stop and save to Files. Return to the Wi-Fi app and select **Record Audio → Choose an audio file**. A saved Voice Memo also works. The standalone recorder saves audio on the device until you choose to import it.

## Privacy and troubleshooting

The Wi-Fi service uses plain HTTP and has no sign-in. Anyone on the same subnet can reach it. Use a trusted network and keep port 5055 off the public internet.

- **PDF import** reads the file on the device and sends the filename and text by page to the Mac. Use a file under 100 MB. The extracted request has a 32 MiB limit. Unlock protected files and run OCR on image-only scans first.
- **Audio** sends the recording to the Mac for local transcription. Use a file under 100 MB. Check names, terminology and translated speech against the original.
- **YouTube** requires accessible English captions or a YouTube English translation. The app prefers manual English captions, then automatic English captions. It cannot verify content visible only in video frames.
- **Stuck on sending** — reload the latest app, check the Mac's printed address and Wi-Fi, then retry. If the file itself cannot open, save it locally in Files before selecting it again. See the [mobile checklist](HANDOVER.md#iphone-checklist).

## Project documents

| File | When to use it |
| --- | --- |
| [SUMMARY.md](SUMMARY.md) | Understand features, limits and verification status |
| [MARKDOWN.md](MARKDOWN.md) | Edit or troubleshoot exported study notes and diagrams |
| [HANDOVER.md](HANDOVER.md) | Operate, test and release the app |
| [CONTEXT.md](CONTEXT.md) | Understand design decisions and continue development |

<p align="center"><img src="docs/icon-180.png" width="82" alt=""></p>
<h1 align="center">YouTube to PDF</h1>
<p align="center">Save English YouTube captions as a timestamped PDF named after the video.</p>
<p align="center"><a href="https://rachana-mandlik.github.io/youtube-to-pdf/"><strong>Open the app</strong></a> · <a href="#iphone-and-cloud-setup">iPhone and cloud setup</a> · <a href="HANDOVER.md">Troubleshooting</a></p>

<p align="center"><img src=".github/preview.png" width="320" alt="The iPhone interface with a YouTube link field, Transcript PDF button and setup instructions"></p>

## iPhone and cloud setup

Your iPhone retrieves captions from YouTube, and Render creates the PDF. You need an internet connection and the free Scriptable app. Your Mac can stay off.

1. Install [Scriptable](https://apps.apple.com/app/id1405459188) and open [YouTube to PDF](https://rachana-mandlik.github.io/youtube-to-pdf/) in Safari.
2. Expand **One-time iPhone setup** and tap **Copy the helper script**. You can also [review and copy the source](docs/Transcript.js).
3. In Scriptable, tap **+**, paste the script, name it **Transcript** and tap **Done**.
4. Return to Safari, paste a YouTube link and tap **Transcript PDF**. Allow Scriptable to open and choose a folder in Files.

For quicker access, use Safari’s **Share → Add to Home Screen**. Repeat the copy step when the helper changes.

**Privacy** — The phone contacts YouTube and sends the video URL, title and caption text to the public [Render service](https://youtube-to-pdf-lbdu.onrender.com/) for PDF creation. The app does not intentionally retain exports. Use public videos you have permission to process. The service accepts up to 2 MiB per request and handles one export at a time.

## What you get

Paste a public video link and select **Transcript PDF**. The app groups captions into roughly 30-second passages and includes the video title, source link and page numbers. It prefers human-written English captions, then automatic English captions, then an English translation from YouTube when available.

Videos need accessible captions. The app cannot transcribe audio from scratch. YouTube has blocked direct requests from the hosted server in testing. The iPhone helper retrieves captions directly on your phone. Desktop users can try the [hosted app](https://youtube-to-pdf-lbdu.onrender.com/), but downloads may fail if YouTube blocks the server.

## Optional local setup for developers

For development on macOS, run these commands from the repository root with Python 3.10+. This starts a server accessible only on your own computer.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
PLAYWRIGHT_BROWSERS_PATH=.venv/browsers .venv/bin/playwright install chromium --only-shell
.venv/bin/python tools/app.py
```

Open [YouTube to PDF](http://127.0.0.1:5055/) on the same computer. Test the running server from another terminal with `.venv/bin/python tools/check.py`. Press Control-C in the server terminal when finished.

## Project guide

| Location | Purpose |
| --- | --- |
| [docs](docs/) | GitHub Pages interface, Scriptable helper and app icons |
| [tools](tools/) | Python server, PDF renderer, checks and asset generators |
| [Summary](SUMMARY.md) | Features, supported links and limitations |
| [Context](CONTEXT.md) | Architecture and design decisions |
| [Handover](HANDOVER.md) | Deployment, tests and troubleshooting |
| [Markdown guide](MARKDOWN.md) | Documentation conventions |
| [Archive](archive/) | Retired study notes, audio and file import experiments |

To report a problem, [open an issue](https://github.com/rachana-mandlik/youtube-to-pdf/issues) with your device, browser, steps and error message. Leave out private video links, captions and credentials.

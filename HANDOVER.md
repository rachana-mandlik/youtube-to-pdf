> **Archived documentation.** The current app only accepts YouTube links and exports Transcript PDF. See the [current README](README.md).

# Maintainer handover

Start with the [setup instructions](README.md#set-up-the-mac). This document covers the running system, diagnostics and release checks. Read [CONTEXT.md](CONTEXT.md) before changing product behavior.

## Start and verify

Run commands from the repository root. Start the server you need in a dedicated terminal. To run both, use separate terminals. Each process has its own jobs and imported files.

| Target | Command |
| --- | --- |
| Mac loopback | `.venv/bin/python tools/app.py` |
| Trusted Wi-Fi | `.venv/bin/python tools/lan.py "$(ipconfig getifaddr en0)/$(ipconfig getoption en0 subnet_mask)"` |
| Check listeners | `lsof -nP -iTCP:5055 -sTCP:LISTEN` |
| Rebuild the notes helper | `mkdir -p .tmp && swiftc -parse-as-library tools/Notes.swift -o .tmp/notes-v4` |
| Restore the speech model | `.venv/bin/python tools/setup_audio.py` |

Stop a server with Control-C in its own terminal. Restart it after Python changes. Reload the browser after UI changes. A restart loses in-memory jobs and import handles, so finish active downloads first.

## Code map

| Location | Responsibility |
| --- | --- |
| [docs/index.html](docs/index.html) | UI, launcher, recorder, PDF.js extraction, upload progress, polling and downloads |
| [tools/app.py](tools/app.py) | Flask routes, YouTube captions, title lookup, job cache and Chromium PDF export |
| [tools/lan.py](tools/lan.py) | Waitress server bound to the selected private address with a subnet check |
| [tools/inputs.py](tools/inputs.py) | Page text splitting, PDF fallback, Whisper transcription and temporary input handles |
| [tools/setup_audio.py](tools/setup_audio.py) | Downloads model assets into `.venv/whisper-base` |
| [tools/chapters.py](tools/chapters.py) | Parse video description timestamps or chapter metadata and preserve caption order |
| [tools/teacher.py](tools/teacher.py) | Local MLX generation with the lesson outline in batches of up to nine sections. See [model setup](README.md#set-up-the-mac). |
| [tools/Notes.swift](tools/Notes.swift) | Apple Foundation Models instructions and structured generation |
| [tools/notes.py](tools/notes.py) | Section boundaries, evidence checks, fallback excerpts, diagrams and Markdown |
| [tools/print.js](tools/print.js), [tools/print.css](tools/print.css), [tools/fit.js](tools/fit.js) | Render diagrams, paginate and condense large study PDFs |

## Request lifecycle

1. YouTube requests provide a URL. For PDFs the browser loads PDF.js from `/reader/` and posts JSON containing `name` and `pages` to `/import/text`. Audio posts multipart field `file` to `/import/audio`. Imports require `X-Study-Upload: 1`. The legacy `/import/pdf` route still accepts a binary file.
2. An import returns a temporary `source` identifier. The browser sends the identifier or URL with `poll: true` to `/pdf`, `/summary` or `/markdown`. For imported PDFs the Transcript PDF button saves the original on the device.
3. HTTP 202 indicates ongoing processing. The browser polls roughly every two seconds. The Summary PDF UI requests a temporary result link with `readyLink`. Once rendered, the client can preview or save via `/ready/<token>`. Treat this link as private. Direct file requests still work. A failed request should display a useful message and re-enable the buttons.
4. A single import worker and a single notes worker run per server. There are up to 12 import handles and eight notes jobs. Import handles expire about an hour after processing. Completed jobs become eligible for removal after 15 minutes. Capacity pressure can evict completed items sooner. These intervals are cache behavior, not a deletion guarantee.

## iPhone checklist

1. Confirm the Mac is awake and both devices are on the same trusted Wi-Fi. Open the URL printed by the Wi-Fi server. A saved address can become stale.
2. Reload the page. Select **Import PDF** and choose a small unlocked PDF with selectable text from Files. Choose **Summary PDF**. Leave the browser open.
3. Look for page-reading progress, text transfer, job progress and the final download. Confirm page references and the final readable topic. Save Markdown and compare it with the PDF.
4. If the file cannot open, save it locally and reselect it. If the reader cannot load, verify `npm ci --ignore-scripts` completed and the server can serve both PDF.js modules.
5. If the app shows the old “Sending file to your Mac…” message for a PDF, check the page version and active server. The current text upload times out after 45 seconds. A completed upload can still require several minutes of generation.
6. If it fails again, collect the stage, exact error, iOS version, approximate file size and page count. Use a synthetic reproduction where possible. Do not commit the user's file or private network details.

## Verification

Run the offline checks first. The rendering check requires the local JavaScript dependencies and Chromium. It creates large synthetic PDFs in `.tmp/`.

```sh
.venv/bin/python -m unittest discover -s tools
.venv/bin/python tools/check_pages.py
```

With the Mac-only server running, use these browser tests. The first uses a live public video. The second uses a generated document and simulated microphone.

```sh
.venv/bin/python tools/check.py
.venv/bin/python tools/check_inputs.py
```

For the Wi-Fi regression, start the Wi-Fi server and run the following in a second terminal. The test deliberately interrupts one text upload, retries it and checks the downloaded PDF. It emulates an iPhone in WebKit. Confirm the result on a physical phone separately.

```sh
PLAYWRIGHT_BROWSERS_PATH=.venv/browsers .venv/bin/playwright install webkit
.venv/bin/python tools/check_mobile.py "http://$(ipconfig getifaddr en0):5055/"
```

For the YouTube mobile flow run `.venv/bin/python tools/check_video_mobile.py "$SERVER_URL" "$VIDEO_URL"` with the Wi-Fi server URL and a public video URL. This test pauses polling, reloads the same tab, resumes and verifies the PDF.

## Release and recovery

- Inspect `git status --short` and `git diff --check`. Commit only intended files. Keep recordings, test documents, models, tokens, credentials and generated notes out of Git.
- The [repository](https://github.com/rachana-mandlik/youtube-to-pdf) publishes GitHub Pages from `main` → `/docs`. After a UI release, verify the [launcher](https://rachana-mandlik.github.io/youtube-to-pdf/) and [recorder](https://rachana-mandlik.github.io/youtube-to-pdf/#record).
- Update the Mac checkout separately. Reinstall dependencies when manifests change, rebuild the Swift helper when needed and restart the appropriate server.
- For a regression, identify the offending commit, review a targeted revert, run the affected tests and redeploy. Preserve unrelated work and keep user files out of the rollback.

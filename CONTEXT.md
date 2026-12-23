# Project context

Keep the interface focused on one YouTube link and one PDF export. The current service uses existing captions. It has no account system, database or paid transcription API.

## Request paths

1. [GitHub Pages](docs/index.html) serves the iPhone interface. A user gesture opens the installed [Scriptable helper](docs/Transcript.js) with a validated video ID. The helper retrieves the title and English captions from YouTube. It submits JSON containing `url`, `title` and `xml` to Render and exports the response to Files.
2. Desktop Pages visitors redirect to Render. The local and hosted web forms submit only `url`. [Flask](tools/app.py) retrieves captions with youtube-transcript-api and the title with YouTube oEmbed. Hosting networks may be blocked.
3. The optional [LAN server](tools/lan.py) restricts requests to the configured subnet. The Pages fragment `#local` opens the address launcher.

## Shared rendering

The POST /pdf handler validates the YouTube ID. Phone uploads are untrusted. The server parses XML with defusedxml, rejects DTDs, limits caption count and text size, and escapes text before printing. Chromium runs the print page with JavaScript disabled. A semaphore limits each process to one export.

Keep language priority consistent across JavaScript and Python. Preserve the video title and source link, and test accented characters and long filenames. YouTube may change its caption interfaces. Recheck a real video when updating the helper.

## Deployment boundaries

GitHub Pages publishes everything in docs. Keep secrets, test output and logs outside it. Docker copies only the server, requirements and page. The header icons and helper are hosted by GitHub Pages. A fork must change the hard-coded hostnames before sharing its own deployment.

See the [maintainer guide](HANDOVER.md) for checks and release steps.

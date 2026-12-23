# Maintainer handover

[User setup](README.md) · [Request paths](CONTEXT.md) · [Public app](https://rachana-mandlik.github.io/youtube-to-pdf/)

## Verify a change

Follow [Mac setup](README.md#mac-setup) first. Run commands from the repository root.

```sh
.venv/bin/python -m unittest discover -s tools -p 'test_*.py'
git diff --check
```

With the local server running, use `.venv/bin/python tools/check.py` to test invalid input and a real YouTube download. This check needs network access and a captioned test video.

For branding changes, edit [logo.svg](docs/logo.svg) and regenerate the assets. The preview uses WebKit with the setup panel collapsed.

```sh
PLAYWRIGHT_BROWSERS_PATH=.venv/browsers .venv/bin/playwright install webkit
.venv/bin/python tools/icons.py
.venv/bin/python tools/preview.py
```

## Publish

1. Check the staged diff. Exclude credentials, virtual environments, generated transcripts and temporary files.
2. Push to main. GitHub Pages publishes the docs folder. Check the [live page](https://rachana-mandlik.github.io/youtube-to-pdf/) and the published Transcript.js.
3. For app changes, confirm the matching commit on Render. If necessary, choose **Manual Deploy → Deploy latest commit** on the existing service. Avoid creating a duplicate service.
4. Check the [hosted interface](https://youtube-to-pdf-lbdu.onrender.com/). On an iPhone, refresh the installed helper if changed, open a public captioned link and save the PDF. Check its filename, title, first timestamp and last paragraph.

For a new deployment, use [render.yaml](render.yaml) with [Dockerfile](Dockerfile). Update the Pages and Render URLs in docs/index.html and docs/Transcript.js for the new hosts, including the helper detection condition. Update the preview routes and documentation as well. Render supplies PORT and RENDER_EXTERNAL_HOSTNAME. Keep libatomic1 installed before Playwright starts its browser installer.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Scriptable does not open | Verify the script name is exactly Transcript and open the page in Safari. Copy the latest helper again. |
| First request is slow | Allow the free service to start. The client timeout is two minutes. |
| HTTP 400 or 413 | Check the video URL and XML format. Render accepts 2 MiB and the optional LAN server accepts 8 KiB. |
| HTTP 422 | Try a public video with English captions or an English translation. |
| HTTP 429 | Wait for the active export to finish before retrying. |
| YouTube blocks the hosted request | Try the iPhone helper or local Mac route. A successful homepage response alone does not verify captions. |
| HTTP 502 | Check Render logs for title lookup or browser startup failures. Avoid sharing raw captions or credentials. |

For a regression, revert the affected change in Git, republish and retest both hosts. Installed Scriptable copies must be updated separately.

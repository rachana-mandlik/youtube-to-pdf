# YouTube to PDF at a glance

[Open the app](https://rachana-mandlik.github.io/youtube-to-pdf/) · [Get started](README.md)

Turn a captioned YouTube video into a searchable English PDF for reading offline. Use the timestamps to return to a passage in the video.

| Input | Result |
| --- | --- |
| Public watch, youtu.be, Shorts, live or embed URL | One transcript PDF when captions are available |
| English caption tracks | Human-written captions take priority over automatic captions |
| Other languages | YouTube’s English translation if available |
| Missing or inaccessible captions | An error explaining why the export could not finish |

The PDF includes the title, a short video link, timestamped paragraphs and page numbers. The filename uses the video title with unsupported characters replaced and long names shortened.

## Choosing a device

- **iPhone** — The free Scriptable helper retrieves captions on the device. Render formats the PDF. An internet connection is required.
- **Desktop** — The hosted service may be blocked by YouTube. Running the Python app locally lets the computer request captions directly.
- **Shared Wi-Fi** — An optional local server can serve a phone while the Mac stays awake.

There is one output, **Transcript PDF**. Earlier notes, recording and document import features are [archived](archive/README.md).

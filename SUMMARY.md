> **Archived documentation.** The current app only accepts YouTube links and exports Transcript PDF. See the [current README](README.md).

# Study Notes — project summary

Study Notes helps learners turn long-form material into explanations they can revisit. A single interface accepts YouTube links, text-based PDFs and recordings. It produces source-referenced notes and preserves a separate way to download the transcript or original document.

[Open the launcher](https://rachana-mandlik.github.io/youtube-to-pdf/) · [Setup and usage](README.md) · [Technical handover](HANDOVER.md)

## What works today

| Capability | Current behavior |
| --- | --- |
| English transcripts | Uses available YouTube English captions or translations. Whisper processes audio on the Mac. |
| PDF study | The browser extracts text by page. Only the filename and extracted text travel to the Mac through the current UI. |
| Coverage | The app uses creator chapters where available and processes readable sections in order. Promotional segments may be listed separately. The overview highlights up to 12 milestones. |
| Explanation | Notes combine key concepts, mechanisms, examples, supporting excerpts and recall questions when supported by the source. |
| Visuals | A chronological flowchart shows the lesson. Additional process diagrams and quantitative charts are conditional. |
| Downloads | Transcript PDF, Summary PDF and editable GitHub-flavored Markdown. Summary PDF is limited to 3–200 pages. |
| Mobile access | The Mac serves the app over trusted Wi-Fi. GitHub Pages provides a launcher and a standalone HTTPS recorder. |

## Where processing happens

```mermaid
flowchart TD
    V["Video link"] --> C["English captions"]
    P["PDF on device"] --> T["Extract text by page"]
    A["Recording"] --> W["Whisper on Mac"]
    C --> N["Study notes on Mac"]
    T --> N
    W --> N
    N --> M["Editable Markdown"]
    M --> D["Rendered study PDF"]
```

The app has no hosted processing backend. The Mac must be running for summarisation. Remote access away from the local network would require a separate deployment and privacy decisions.

## Verification and limits

The offline suite has 12 tests. Previous browser checks exercised YouTube downloads, synthetic microphone input, imported PDFs and large-document pagination. A WebKit iPhone simulation recovered after an interrupted text upload and downloaded a three-page summary. Physical iPhone behavior with the originally reported file remains unconfirmed.

Generated statements are subject to transcription, translation and model errors. PDF figures and scanned pages are not interpreted. The summary describes the available text and can omit details. Markdown preserves more detail when a study PDF must be condensed.

**Next validation priority** — repeat the import on a physical iPhone using a non-sensitive PDF from Files, then confirm the first and last readable pages appear in the notes. Follow the [handover checklist](HANDOVER.md#iphone-checklist).

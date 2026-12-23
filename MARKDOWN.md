> **Archived documentation.** The current app only accepts YouTube links and exports Transcript PDF. See the [current README](README.md).

# Markdown export guide

Select **Download Markdown source** to save editable study notes as `<title> - Summary.md`. This is the source used to render **Summary PDF**. It preserves the full generated notes before PDF layout adjustments. To recover the original words, choose **Transcript PDF** instead.

[App guide](README.md) · [Generator](tools/notes.py) · [Renderer](tools/print.js)

## How to read the file

| Section | Purpose |
| --- | --- |
| Executive Summary | Three to five central points when the source provides enough distinct material |
| How the video, document or recording unfolds | A chronological overview with up to 12 milestones |
| Core Concepts & Definitions | Explanations in source order, with examples and supporting text where available |
| Step-by-Step Breakdown | Numbered entries within the concepts section. Complex mechanisms may have their own flowchart. |
| Common Pitfalls & Exam/Review Takeaways | Source-supported cautions and recall questions or prompts |

YouTube references link to an approximate playback position. Audio references use elapsed minutes and seconds. PDF references use the physical page order starting at 1, which may differ from printed page labels.

**[Inference]** marks an interpretation or learning aid. **[Unverified]** flags a limitation, gap or fallback. Check important claims against the source even when no label appears.

## Copyable example

This fictional example illustrates formatting. The diagram follows the order of the explanation.

````markdown
# The water cycle

## Executive Summary

- Sunlight warms surface water and promotes evaporation. Page 1
- Cooling water vapor forms droplets. Page 2
- Rain returns water to the ground. Page 3

## How the document unfolds

```mermaid
flowchart TD
    P0["Page 1: Evaporation"] --> P1["Page 2: Condensation"]
    P1 --> P2["Page 3: Rainfall"]
```

## Core Concepts & Definitions

### Step-by-Step Breakdown

### 1. Condensation · Page 2

Condensation is the change from water vapor to liquid water.

**How it works** — Water vapor cools and forms tiny droplets. A collection of these droplets can form a cloud.

## Common Pitfalls & Exam/Review Takeaways

- **Which change turns vapor into droplets?** Page 2
````

## Editing and rendering

- Keep each diagram in its own fenced `mermaid` block. Use short quoted labels and stable IDs such as `P0`. Keep explanations outside the nodes.
- Use a chart only for an explicit measured change with compatible units. Keep the table, values and source reference together. The generator can emit `xychart-beta` for qualifying changes.
- Open the file in a Mermaid-capable Markdown viewer. If a viewer shows diagram code, try the app's rendered PDF. Avoid uploading private notes to a public renderer.
- The app does not import edited Markdown. To print a revision, export it from your Markdown editor. Regenerating in the app uses the original input.

The PDF renderer uses [Marked and Mermaid](package.json), [print styles](tools/print.css) and [page fitting](tools/fit.js). For oversized notes it may shorten explanations or reduce visual and review detail. The Markdown file has no PDF page limit.

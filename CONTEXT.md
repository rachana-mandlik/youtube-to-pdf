> **Archived documentation.** The current app only accepts YouTube links and exports Transcript PDF. See the [current README](README.md).

# Project context for future contributors

**Project** — Study Notes, originally YouTube to PDF. The repository name remains `youtube-to-pdf`. The user wants one simple workflow on Mac and iPhone for learning from videos, PDFs and speech.

Read the [project summary](SUMMARY.md) for user-facing scope, the [handover](HANDOVER.md) for operations and the [Markdown guide](MARKDOWN.md) for output structure.

## Decisions to preserve

- Keep **Input** above **Output**. The input options are YouTube, Import PDF and Record Audio. Keep Transcript PDF and Summary PDF visible, with Markdown available as a secondary download.
- Preserve the original YouTube title in filenames wherever the filesystem permits. Use English captions or English translation. Report missing captions explicitly.
- Explain concepts in plain English. Connect definitions, mechanisms and examples to their source. Learners should be able to understand the lesson without constantly reopening the video.
- Cover the full available source in chronological order. Earlier versions sampled only 18 sections, which caused omissions. Limit the overview diagram independently from the detailed notes.
- Follow the video's progression in the main flowchart. Use additional diagrams only to clarify difficult mechanisms. Avoid graphs based only on shared units or incidental numbers.
- Treat generated diagrams and examples as claims to check. Preserve uncertainty, source references and the labels `[Inference]` and `[Unverified]`. Existing evidence checks are heuristic.
- Keep the 3–200 page constraint on Summary PDF only. Preserve every topic heading when condensing. Keep the uncondensed generated Markdown accessible.
- Keep processing local by default. A hosted backend, paid model, OCR service or external document storage would change privacy, cost or both. None is configured.

## Why the mobile path matters

An earlier issue was an iPhone stuck at “Sending file to your Mac…” during PDF import. The original cause on that phone was never confirmed. The current UI reads PDF text locally with PDF.js, sends text and filename to the Mac, and reports stages and timeouts. Avoid silently falling back to a binary PDF upload. The browser still needs the Mac for AI generation and rendering.

An interrupted-upload WebKit test passed on a synthetic PDF. The next useful evidence is a physical-device test with a representative file. Do not infer success on real iOS from the emulator alone.

The YouTube workflow now uses chapter markers when available. It groups up to nine sections per local MLX pass and uses Swift as a fallback. The PDF renders in a separate worker. The phone polls for a temporary result link and can resume in the same tab. Server restarts clear pending jobs.

## Working conventions

The owner uses the WAT framework. Review existing instructions and tools first. Use deterministic tools for execution and reserve model judgment for interpretation and writing. No `workflows/` directory existed at this documentation baseline. These five project files are reference material. Ask before creating or replacing workflow SOPs.

- Prefer existing scripts under [tools/](tools/). Check errors, fix the cause and retest. Ask before retrying a paid API call.
- Use `.tmp/` for disposable processing artifacts. It also contains the compiled notes helper, which needs rebuilding after cleanup. Keep model assets in the ignored virtual environment.
- Keep secrets in ignored `.env` files and OAuth credentials out of Git. The current app needs no paid API credentials.
- Deliver shared project documentation through the existing GitHub repository. Do not publish user input files or generated notes without explicit permission.
- Keep the Mac-only and Wi-Fi services distinct when testing. Public Pages serves a launcher and recorder. A successful Pages deployment does not restart Python.

## Starting the next change

1. Inspect the working tree and read the actual code for the affected input and output.
2. Reproduce the issue with non-sensitive data. Record whether failure occurs during selection, extraction, transfer, generation, rendering or download.
3. Run the relevant [verification steps](HANDOVER.md#verification). For note quality changes, compare the first, middle and last sections against the source and inspect rendered diagrams.
4. Update the smallest relevant reference file, report the test scope and identify any remaining uncertainty.

Implementation baseline for this documentation is [commit 4cbb755](https://github.com/rachana-mandlik/youtube-to-pdf/commit/4cbb755). Review subsequent changes before treating this snapshot as current.

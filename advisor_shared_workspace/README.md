# Advisor shared workspace

This folder is the shared research workspace Professor Sara Kingsley asked for: meeting notes, the papers folder, and
a reusable weekly slide template. It was built from the repository (commit `7debcfc`). Every number comes from
the repo's frozen result files.

I had no direct Google Drive access while building it, so it is a local folder you upload.

## What's here

| File | What it is | In Google Drive it becomes |
|---|---|---|
| `Weekly Research Notes.docx` | Running meeting notebook in plain language (no hyphens). Meeting 1 is filled in; an empty template is on the last page. | A Google Doc |
| `Independent Study Report.docx` | Full write-up of the whole study, like a short paper: problem, related work, data, system, every experiment (Phase 1 to Part 2) with 7 charts and metric tables, what we learned, limits, next steps. Plain language, no hyphens. | A Google Doc |
| `Weekly Research Notes.md` | The same content as Markdown, for the repo | (keep in the repo) |
| `Weekly Research Meeting Template.pptx` | 6-slide weekly deck, then 8 plain-language walkthrough slides (key words, the JSON data file and how a chat is replayed, storage, maintenance, asking the LLM, scoring, the code file by file, and how this compares to a real memory agent; all using the real Dyntheral example), then 6 optional backup slides. Speaker notes are removed for now. | Google Slides |
| `Weekly Research Meeting Template (preview).pdf` | PDF export of the deck, made with PowerPoint | A PDF, for quick viewing |
| `Papers/` | 19 arXiv PDFs and `Papers/README.md` (the manifest) | A "Papers" folder |
| `System Architecture (plain text).txt` | Exact pipeline, with which parts are ours, MEME's, AMU-inspired, or LLM backends | optional |
| `MEME Dataset Setup (plain text).txt` | Dataset version, counts, task examples, quirks | optional |
| `Deck Claims by Evidence Level.md` | Every deck statement tagged as established, exploratory, hypothesis or future work | optional |

Related file in the repo: `docs/top3_literature_candidates.md` (candidates for Slide 3; Guhan picks the final three).

## Uploading to Google Drive

1. In Google Drive, create a folder, e.g. **"Independent Study: LLM Agent Memory Revocation"**. Share it with
   Professor Kingsley (Share → add her email → Editor).
2. Drag in `Weekly Research Notes.docx`, `Weekly Research Meeting Template.pptx`, the preview PDF and the
   `Papers/` folder.
3. **Convert the notes to a Google Doc:** right-click the .docx → Open with → Google Docs. Then File → Save as
   Google Docs. Delete the .docx copy afterwards so there's only one version.
   - Tip: Settings (gear) → "Convert uploads to Google Docs editor format" makes this automatic for future uploads.
4. **Convert the deck to Google Slides:** right-click the .pptx → Open with → Google Slides → File → Save as Google
   Slides.
   - Check after converting: the charts on Slide 4 and Backups 1–2 usually come through as editable charts or
     images. Fonts are Calibri, which Google Slides supports.
   - If a chart turns into an image, edit its numbers in the .pptx (PowerPoint: right-click chart → Edit Data)
     and re-upload, or rebuild the chart in Slides from the numbers in `Deck Claims by Evidence Level.md`.
5. The `Papers/README.md` manifest uploads as a plain file. If you want it as a Google Doc, open it in a text
   editor, copy, and paste into a new Doc.

## Using the deck every week

* **Slides 1–3** change only when the research question or the literature position changes.
* **Slides 4–6** are the weekly part: replace the result (4), update the setup and history strip (5), and
  rewrite the three columns (6). Update the "Week of …" line on Slide 6.
* **Slide 3 is unfinished on purpose.** Replace "Paper A/B/C — to be selected by Guhan" with your own picks
  (candidates: `docs/top3_literature_candidates.md`), and remove the candidates line and the note at the bottom.
* Walkthrough slides (7–14) explain the system step by step for non-specialists; use them when needed.
* Backup slides are optional and come after the walkthrough. Delete or hide any you don't need that week.
* To regenerate the deck from code instead of editing by hand: the generator script was in the session scratchpad
  (`deck.js`, pptxgenjs 3.12). Ask Claude to recreate it in the repo if you want it version-controlled.

## Still open in this workspace

* **AMU paper PDF:** not downloaded. IEEE blocked automated access. Get it in a browser from
  https://doi.org/10.1109/ACCESS.2026.3730363 and put it in `Papers/`.
* **"Compaction Laundering":** I couldn't find a paper by this name in the repo docs or in arXiv/web searches.
  Add the citation, or drop it from Slide 3's candidate line.
* **Slide 3 picks:** yours to make.
* **Meeting date** in the notes doc: fill in on the day.
* The paper PDFs are git-ignored in the repo (`advisor_shared_workspace/Papers/*.pdf`), so they live in Drive, not git.

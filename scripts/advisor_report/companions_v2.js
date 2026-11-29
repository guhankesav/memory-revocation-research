// Speaker Notes Final v2 (.txt + .docx) and One-Page Research Map (.pptx, exported to PDF separately).
// Usage: node companions_v2.js notes.json numbers.json OUTDIR
const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, LevelFormat, PageBreak } = require("docx");
const pptxgen = require("pptxgenjs");
const [, , NOTES_JSON, NUM_JSON, OUTDIR] = process.argv;
const notes = JSON.parse(fs.readFileSync(NOTES_JSON, "utf8"));
const N = JSON.parse(fs.readFileSync(NUM_JSON, "utf8"));
const NAVY = "1F2A44", BLUE = "2F6FB0", GRAY = "555F6D";

// ---------- text
let txt = "SPEAKER NOTES · Weekly Research Meeting Final v2\nIndependent Study: LLM Agent Memory Security and Revocation\n"
  + "Slides 1-6 are the main talk. Backups 1-14 are for questions. Every number comes from the frozen result files.\n\n";
notes.forEach((n) => {
  txt += `${"=".repeat(78)}\n${n.title}\n${"=".repeat(78)}\n\n`;
  n.sections.forEach(([h, lines]) => { txt += `${h}\n${lines.map((l) => (lines.length > 1 ? `- ${l}` : l)).join("\n")}\n\n`; });
});
fs.writeFileSync(`${OUTDIR}/Speaker Notes Final v2.txt`, txt);

// ---------- docx
const styles = { default: { document: { run: { font: "Calibri", size: 22, color: "222222" } } }, paragraphStyles: [
  { id: "Title", name: "Title", basedOn: "Normal", run: { font: "Calibri", size: 40, bold: true, color: NAVY }, paragraph: { spacing: { before: 0, after: 120 } } },
  { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 30, bold: true, color: NAVY }, paragraph: { spacing: { before: 120, after: 120 }, keepNext: true, outlineLevel: 0 } },
  { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 21, bold: true, color: BLUE }, paragraph: { spacing: { before: 180, after: 60 }, keepNext: true, outlineLevel: 1 } }] };
const numbering = { config: [{ reference: "dots", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 220 } } } }] }] };
const P = (t, o = {}) => new Paragraph({ spacing: { after: 90, line: 290 }, ...o.p, children: [new TextRun({ text: t, size: o.size || 22, bold: o.bold, italics: o.it, color: o.color })] });
const Bu = (t) => new Paragraph({ numbering: { reference: "dots", level: 0 }, spacing: { after: 70, line: 280 }, children: [new TextRun({ text: t, size: 21 })] });
const kids = [new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun("Speaker Notes · Final Deck v2")] }),
  P("Independent Study: LLM Agent Memory Security and Revocation · weekly meeting with Professor Sara Kingsley", { color: GRAY }),
  P("How to use: Slides 1–6 are the talk (about 90 seconds each). Backups 1–14 answer questions. Every number comes from the frozen result files. "
    + "Main slides have eight sections (what to say, what came from prior work, what we built, the metric, what it means, caveat, likely questions, short answers). "
    + "Backups have five.", { it: true, color: GRAY, p: { spacing: { after: 200 } } }),
  new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun("Quick reference: the numbers you must know")] }),
  ...["65.5% (114/174) of still-valid facts lost by whole-note revocation vs 4.0% (7/174) with claim→fact provenance; 1/121 stale facts visible in both; ≈16× less collateral.",
      "One lost note→session link: +15 (Codex), +28 (Qwen), +26 (Llama) points of stale Absence answers.",
      "Lineage completeness 100 → 78.6 → 56.4 → 34.4 → 18.9 → 0% gives recall 1.000 → 0.707 → 0.481 → 0.225 → 0.119 → 0; 339/344 single-edge removals break a task; precision 1.0.",
      "Notes only: utility 0.042 (whole note) vs 0.917 (Qwen) / 0.792 (Llama) with claim→fact; security 1.00 for both.",
      "Fact-target collateral G1–G5: 0.040 / 0.201 / 0.483 / 0.626 / 1.000; session targets ≈0.60–0.66 for G1–G4.",
      "≈96% link recall needed to stay within the pre-registered tolerance; 50% spurious links: 0.207 vs 0.655 collateral.",
      "Equal noise: fine shows 52–63% of coarse's stale exposure from 5% to 50% (74% at 1%).",
      "AMU reproduction: leak 18.8% → 0%, reuse ≈82.6% (synthetic); TPC-H 25.5% → 0%, reuse ≈81.6%."].map(Bu)];
notes.forEach((n) => {
  kids.push(new Paragraph({ children: [new PageBreak()] }));
  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(n.title)] }));
  n.sections.forEach(([h, lines]) => {
    kids.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(h)] }));
    lines.forEach((l) => kids.push(lines.length > 1 ? Bu(l) : P(l)));
  });
});
const doc = new Document({ creator: "Guhan Kesavasamy", title: "Speaker Notes Final v2", numbering, styles,
  sections: [{ properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1080, bottom: 1080, left: 1260, right: 1260 } } }, children: kids }] });

// ---------- one-page research map (landscape letter)
const pres = new pptxgen();
pres.defineLayout({ name: "LETTER_L", width: 11, height: 8.5 });
pres.layout = "LETTER_L";
pres.title = "One-Page Research Map";
const s = pres.addSlide();
s.background = { color: "FFFFFF" };
let k = 0;
const LIGHT = "F2F4F7", LINE = "C9D3E0", PALE = "E8F0F9", GREEN = "2E7D4F", PALE_GREEN = "EAF4EE", RED = "A63D32", PALE_RED = "FBEDEB", ORANGE = "B26B00", PALE_ORANGE = "FDF3E3";
const t = (x, y, w, h, runs, o = {}) => s.addText(runs, { x, y, w, h, isTextBox: true, fontFace: "Calibri", fontSize: 10, color: "222222", margin: [3, 6, 3, 6], valign: "middle", objectName: `m${k++}`, ...o });
const card = (x, y, w, h, head, body, fill, line) => t(x, y, w, h, [{ text: head, options: { bold: true, color: line, breakLine: true, fontSize: 10.5 } }, { text: body, options: { fontSize: 9 } }],
  { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.05, fill: { color: fill }, line: { color: line, width: 1 }, align: "center" });
const down = (y) => s.addShape(pres.shapes.LINE, { x: 5.5, y, w: 0.001, h: 0.22, line: { color: GRAY, width: 1.5, endArrowType: "triangle" }, objectName: `d${k++}` });
const label = (y, txt_) => t(0.35, y, 1.45, 0.3, [{ text: txt_, options: { bold: true } }], { fontSize: 10.5, color: NAVY, valign: "middle", margin: 0 });
t(0.35, 0.2, 10.3, 0.5, [{ text: "One-Page Research Map", options: { bold: true, fontSize: 22, color: NAVY } }], { margin: 0 });
t(0.35, 0.68, 10.3, 0.32, [{ text: "Provenance granularity and the cost of revocation in persistent LLM memory · Independent Study, LLM Agent Memory Security and Revocation", options: { color: GRAY, fontSize: 10.5 } }], { margin: 0 });
// Foundation
label(1.1, "FOUNDATION");
card(0.35, 1.42, 3.3, 0.95, "MEME (Jung et al., 2026)", "evolving multi-session benchmark: gold facts, dependencies, change and deletion events, six tasks", LIGHT, GRAY);
card(3.85, 1.42, 3.3, 0.95, "AMU · Lineage-Aware Memory Governance", "gate derived information by recorded lineage (Sangaraju & Vissa, 2026); reproduced in Phase 1", LIGHT, GRAY);
card(7.35, 1.42, 3.3, 0.95, "MemoRepair (Zhao et al., 2026)", "derived memory must be repaired when its source is deleted or corrected; assumes complete provenance", LIGHT, GRAY);
down(2.42);
// System
label(2.62, "OUR SYSTEM");
card(0.35, 2.94, 3.3, 0.8, "Controlled fact store", "2,334 fact records, 344 dependency edges, 100 episodes", PALE, BLUE);
card(3.85, 2.94, 3.3, 0.8, "LLM-written notes", "80 Codex notes from 20 episodes, stored in summaries.jsonl", PALE, BLUE);
card(7.35, 2.94, 3.3, 0.8, "Provenance gate", "hide a memory unit if its provenance reaches a changed or deleted fact", PALE, BLUE);
down(3.79);
// Experiments
label(3.99, "OUR EXPERIMENTS");
const EXP = [["Lineage completeness", "1,664 edge masks"], ["Transformation-link loss", "3 answer models"], ["Revocation blast radius", "6 representations"],
             ["Granularity G1–G5", "session vs fact targets"], ["Behavioural validation", "24 paired cases"], ["Provenance noise", "FN / FP, 1,000 trials"]];
EXP.forEach(([h, b], i) => card(0.35 + i * 1.72, 4.31, 1.6, 0.72, h, b, PALE_ORANGE, ORANGE));
down(5.08);
// Findings
label(5.28, "MAIN FINDINGS");
const FD = [["Silent stale state", "recall 1.000 → 0.707 at 78.6% lineage; precision stays 1.0"],
            ["65.5% vs 4.0%", "valid facts lost: whole note vs claim → fact, same stale suppression (≈16×)"],
            ["Smaller chunks alone are not enough", "session targets ≈0.60–0.66 collateral from G1 to G4; fact targets 0.040 → 1.000"],
            ["75–88 point utility gap", "when notes are the only copy (0.042 vs 0.917 / 0.792); security 1.00 for both"],
            ["≈96% recall requirement", "in the controlled noise model; 50% spurious links still 0.207 vs 0.655"],
            ["Three redundancy effects", "dependency links protect (≈pᵏ); repeated stale content exposes; a second memory copy hides over-revocation"]];
FD.forEach(([h, b], i) => card(0.35 + (i % 3) * 3.5, 5.6 + Math.floor(i / 3) * 1.0, 3.3, 0.88, h, b, PALE_GREEN, GREEN));
t(0.35, 7.68, 10.3, 0.55, [{ text: "Takeaway: ", options: { bold: true, color: NAVY } },
  { text: "memory-unit size and provenance target are separate design choices. Coarse provenance is safe but over-deletes; fine provenance is precise but needs high recall of true dependencies. Controlled MEME-based setting; not official MEME results." }],
  { fontSize: 10, fill: { color: PALE }, margin: [3, 8, 3, 8] });

Packer.toBuffer(doc).then(async (buf) => {
  fs.writeFileSync(`${OUTDIR}/Speaker Notes Final v2.docx`, buf);
  await pres.writeFile({ fileName: `${OUTDIR}/One-Page Research Map.pptx` });
  console.log("ok");
});

// Speaker-notes text + docx (for PDF), and one-page summary docx + md.
const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, LevelFormat, PageBreak, BorderStyle } = require("docx");
const [, , NOTES_JSON, NUM_JSON, OUTDIR] = process.argv;
const notes = JSON.parse(fs.readFileSync(NOTES_JSON, "utf8"));
const N = JSON.parse(fs.readFileSync(NUM_JSON, "utf8"));
const NAVY = "1F2A44", BLUE = "2F6FB0", GRAY = "555F6D";
const HEADS = ["WHAT TO SAY", "WHAT THE FIGURE MEANS", "ONE-SENTENCE TAKEAWAY", "WHAT NOT TO CLAIM", "LIKELY PROFESSOR QUESTIONS AND SHORT ANSWERS"];

// ---------- plain text
let txt = "SPEAKER NOTES · Weekly Research Meeting (final results)\nIndependent Study: LLM Agent Memory Security and Revocation\n"
        + "Main slides 1-6 aim for 60-90 seconds each. Backups are for questions.\n\n";
notes.forEach((n, i) => { txt += `${"=".repeat(78)}\n${n.title}\n${"=".repeat(78)}\n\n${n.body}\n\n`; });
fs.writeFileSync(`${OUTDIR}/Speaker Notes (Final Deck).txt`, txt);

// ---------- docx helpers
const styles = { default: { document: { run: { font: "Calibri", size: 22, color: "222222" } } }, paragraphStyles: [
  { id: "Title", name: "Title", basedOn: "Normal", run: { font: "Calibri", size: 40, bold: true, color: NAVY }, paragraph: { spacing: { before: 0, after: 120 }, keepNext: true } },
  { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 30, bold: true, color: NAVY }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 0 } },
  { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 22, bold: true, color: BLUE }, paragraph: { spacing: { before: 160, after: 60 }, keepNext: true, outlineLevel: 1 } }] };
const numbering = { config: [{ reference: "dots", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 460, hanging: 230 } } } }] }] };
const page = { size: { width: 12240, height: 15840 }, margin: { top: 1080, bottom: 1080, left: 1260, right: 1260 } };
const P = (t, o = {}) => new Paragraph({ spacing: { after: 90, line: 290 }, ...o.p, children: [new TextRun({ text: t, size: o.size || 22, bold: o.bold, italics: o.it, color: o.color })] });
const B = (t) => new Paragraph({ numbering: { reference: "dots", level: 0 }, spacing: { after: 70, line: 280 }, children: [new TextRun({ text: t, size: 21 })] });

// ---------- speaker notes docx
const kids = [new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun("Speaker Notes · Final Weekly Deck")] }),
  P("Independent Study: LLM Agent Memory Security and Revocation · for Professor Sara Kingsley", { color: GRAY }),
  P("Main slides 1–6: roughly 60–90 seconds each. Backups 1–9: only if asked. Every number comes from the frozen result files.", { it: true, color: GRAY, p: { spacing: { after: 240 } } })];
notes.forEach((n, i) => {
  if (i > 0) kids.push(new Paragraph({ children: [new PageBreak()] }));
  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(n.title)] }));
  const parts = n.body.split(/\n\n(?=[A-Z][A-Z ,-]+\n)/);
  parts.forEach((part) => {
    const [head, ...lines] = part.split("\n");
    kids.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(head)] }));
    lines.filter((l) => l.trim()).forEach((l) => kids.push(lines.length > 1 ? B(l) : P(l)));
  });
});
const notesDoc = new Document({ creator: "Guhan Kesavasamy", title: "Speaker Notes", numbering, styles, sections: [{ properties: { page }, children: kids }] });

// ---------- one-page summary
const nf = N.p1_note_session, cf = N.p1_claim_bullets;
const S = [
  ["Main contribution", [
    "Revocation in persistent LLM memory depends on two separate design choices: how much information each memory unit consolidates, and what its provenance points to (the source session vs the specific facts).",
    "We characterize the resulting tradeoff among revocation precision, provenance recall, metadata cost, failure locality and redundancy, in a controlled MEME-based setting with 80 Codex-written notes and three answer models.",
  ]],
  ["Strongest result", [
    `Whole-note (session) revocation hides ${(nf.collateral * 100).toFixed(1)}% of still-valid co-located facts (${nf.val_hidden}/${nf.val}); claim-level fact provenance hides ${(cf.collateral * 100).toFixed(1)}% (${cf.val_hidden}/${cf.val}), with the same stale suppression (${nf.inv_visible}/${nf.inv} visible in both): about ${Math.round(nf.collateral / cf.collateral)}× less collateral.`,
    `When generated notes are the only memory, whole-note revocation answers the valid-fact question in 1 of 24 cases (utility ${N.p3["notes_only/qwen/whole_note"].uti.toFixed(3)}) versus ${N.p3["notes_only/qwen/claim_fact"].uti.toFixed(3)} (Qwen) and ${N.p3["notes_only/llama/claim_fact"].uti.toFixed(3)} (Llama) with claim-level provenance; security is 1.00 for both.`,
    `One lost note→session link raises stale Absence answers by +${Math.round(N.p7_codex.B_miss * 100)} (Codex), +${Math.round(N.p7_qwen.B_miss * 100)} (Qwen) and +${Math.round(N.p7_llama.B_miss * 100)} (Llama) points.`,
  ]],
  ["Robustness to imperfect provenance", [
    "Staying within a pre-registered 0.02 stale-rate tolerance of perfect coarse provenance requires roughly 96% provenance-link recall (crossing between 1% and 5% missing links).",
    `Even at 50% plausible same-episode spurious links, collateral is ${N.noise_fp_fine[N.noise_fp_fine.length - 1].toFixed(3)} versus 0.655: no utility crossover observed.`,
    "With equally imperfect links, fine provenance shows 52–63% of coarse provenance's stale exposure from 5% to 50% (74% at 1%).",
  ]],
  ["Strongest limitation", [
    "Fine-grained provenance links come from controlled value matching, not a real extractor, and the noise model is synthetic and independent. The 96% figure and the cheapness of spurious links are properties of this model. The generated-memory study uses 20 episodes and one note writer (Codex). Scoring is deterministic, so these are not official MEME results. Novelty claims wait for the full-text literature audit.",
  ]],
  ["Question for Professor Kingsley", [
    "Does this framing make sense as the central contribution: provenance granularity as a security–utility–robustness tradeoff, rather than simply “finer provenance is better”?",
  ]],
];
const sk = [new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun("One-Page Summary")] }),
  P("What Should Memory Remember It Came From? Provenance Granularity and the Cost of Revocation in Persistent LLM Memory", { bold: true, color: BLUE }),
  P("Independent Study · LLM Agent Memory Security and Revocation · November 2026", { color: GRAY, size: 20, p: { spacing: { after: 160 } } })];
let md = "# One-Page Summary\n\n**What Should Memory Remember It Came From? Provenance Granularity and the Cost of Revocation in Persistent LLM Memory**\n\n";
S.forEach(([h, items]) => {
  sk.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(h)] }));
  items.forEach((t) => sk.push(items.length > 1 ? B(t) : P(t, { size: 21 })));
  md += `## ${h}\n\n` + items.map((t) => (items.length > 1 ? `- ${t}` : t)).join("\n") + "\n\n";
});
const sumDoc = new Document({ creator: "Guhan Kesavasamy", title: "One-Page Summary", numbering, styles,
  sections: [{ properties: { page: { size: page.size, margin: { top: 900, bottom: 900, left: 1100, right: 1100 } } }, children: sk }] });
fs.writeFileSync(`${OUTDIR}/One-Page Summary.md`, md);
Promise.all([Packer.toBuffer(notesDoc), Packer.toBuffer(sumDoc)]).then(([a, b]) => {
  fs.writeFileSync(`${OUTDIR}/Speaker Notes (Final Deck).docx`, a);
  fs.writeFileSync(`${OUTDIR}/One-Page Summary.docx`, b);
  console.log("ok");
});

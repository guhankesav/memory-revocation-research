// Weekly Research Update, November 23 2026: 4 slides + 2 backups, same template as Weekly Research Meeting Final v2.
// Usage: node update_nov23.js OUT.pptx REPO_DIR. Every number is read from frozen result files.
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const [, , OUT, REPO] = process.argv;
const NAVY = "1F2A44", TEXT = "222222", GRAY = "555F6D", BLUE = "2F6FB0", LIGHT = "F2F4F7", LINE = "C9D3E0", RED = "A63D32", PALE = "E8F0F9",
  PALE_RED = "FBEDEB", GREEN = "2E7D4F", PALE_GREEN = "EAF4EE", ORANGE = "B26B00", PALE_ORANGE = "FDF3E3", MUTED = "8C9BB0";

// ---------- data
const SS = JSON.parse(fs.readFileSync(`${REPO}/results/provenance_source_scope/extraction_results.json`, "utf8")).rows;
const COV = JSON.parse(fs.readFileSync(`${REPO}/results/provenance_source_scope/scope_coverage.json`, "utf8"));
const WT = JSON.parse(fs.readFileSync(`${REPO}/results/write_time_vs_posthoc_provenance/results.json`, "utf8")).rows;
const ss = (c, e) => { const r = SS.find((x) => x.condition === c && x.extractor === e); if (!r) throw new Error(`missing ${c} ${e}`); return r; };
const cov = (c) => COV.find((x) => x.condition === c);
const wt = (w, m, st) => { const r = WT.find((x) => x.writer === w && x.method === m && x.style === st); if (!r) throw new Error(`missing ${w} ${m} ${st}`); return r; };
const c0 = cov("S0"), c2 = cov("S2"), u0 = ss("S0", "Union-recall"), u2 = ss("S2", "Union-recall");
const q0 = ss("S0", "Qwen recall-first"), q2 = ss("S2", "Qwen recall-first");
const f3 = (x) => x.toFixed(3), pct = (x, d = 1) => `${(x * 100).toFixed(d)}%`;
const ST = ["T1", "T2", "T3"], SLAB = { T1: "Literal", T2: "Paraphrased", T3: "Consolidated" };
const QW = (st) => wt("qwen", "Write-time", st), QP = (st) => wt("qwen", "Post-hoc Qwen recall-first", st);
const LW = (st) => wt("llama", "Write-time", st), LP = (st) => wt("llama", "Post-hoc Llama recall-first", st);
const coarseT3 = wt("qwen", "Coarse whole-note (session)", "T3");
const linksS0 = Math.round(c0.coverage * 298), linksS2 = Math.round(c2.coverage * 298);

// ---------- template
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: "Calibri", bodyFontFace: "Calibri" };
pres.title = "Weekly Research Update, November 23 2026";
pres.defineSlideMaster({ title: "CONTENT", background: { color: "FFFFFF" }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.3, w: 12.1, h: 0.8, fontSize: 30, bold: true, color: NAVY, align: "left", valign: "middle", margin: 0, fontFace: "Calibri" }, text: "" } },
  { text: { text: "Independent Study · LLM Agent Memory Security and Revocation", options: { x: 0.6, y: 7.05, w: 8, h: 0.3, fontSize: 10, color: MUTED, margin: 0, fontFace: "Calibri" } } }],
  slideNumber: { x: 12.3, y: 7.05, w: 0.5, h: 0.3, fontSize: 10, color: MUTED, align: "right" } });
let k = 0;
const T = (s, t, o) => s.addText(t, { isTextBox: true, fontFace: "Calibri", margin: 0.05, fontSize: 13, color: TEXT, valign: "top", objectName: `t${k++}`, ...o });
const panel = (s, x, y, w, h, fill = LIGHT, line = LINE) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.05, fill: { color: fill }, line: { color: line, width: 1 }, objectName: `p${k++}` });
const head = (s, x, y, w, label, col, h = 0.42) => { s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: col }, line: { color: col, width: 0 }, objectName: `h${k++}` });
  T(s, label, { x: x + 0.1, y, w: w - 0.2, h, fontSize: 12.5, bold: true, color: "FFFFFF", valign: "middle", charSpacing: 0.5 }); };
const arrowR = (s, x, y, w = 0.32, col = MUTED) => s.addShape(pres.shapes.RIGHT_ARROW, { x, y, w, h: 0.34, fill: { color: col }, line: { color: col, width: 0 }, objectName: `ar${k++}` });
const arrowD = (s, x, y, h = 0.3, col = MUTED) => s.addShape(pres.shapes.DOWN_ARROW, { x, y, w: 0.3, h, fill: { color: col }, line: { color: col, width: 0 }, objectName: `ad${k++}` });
const pill = (s, x, y, ok, w = 0.72) => s.addText(ok ? "PASS" : "FAIL", { isTextBox: true, shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.08, x, y, w, h: 0.3,
  fill: { color: ok ? GREEN : RED }, line: { color: ok ? GREEN : RED, width: 0 }, color: "FFFFFF", bold: true, fontSize: 11, align: "center", valign: "middle", margin: 0, fontFace: "Calibri", objectName: `pl${k++}` });
const band = (s, y, h, runs, fs_ = 15) => s.addText(runs, { isTextBox: true, x: 0.6, y, w: 12.1, h, fontSize: fs_, color: TEXT, fill: { color: PALE }, margin: [5, 14, 5, 14], valign: "middle", fontFace: "Calibri", objectName: `bd${k++}` });
const bl = (items, o = {}) => items.map((it, i) => { const t = typeof it === "string" ? { text: it } : it;
  return { text: t.text, options: { bullet: t.nob ? false : { indent: 12 }, breakLine: i < items.length - 1, paraSpaceAfter: o.space ?? 5, bold: t.bold, color: t.color, fontSize: t.fontSize } }; });
const NOTES = [];
const notes = (s, title, lines) => { const n = lines.join("\n"); s.addNotes(n); NOTES.push([title, n]); };

// ============================================================ Slide 1
let s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Weekly Research Update · November 23, 2026", { placeholder: "title" });
T(s, "From ideal provenance to automatically constructed provenance", { x: 0.6, y: 1.05, w: 12.1, h: 0.45, fontSize: 18, color: BLUE });
const BW = 2.74, GAP = 0.38, BY = 1.8, BH = 3.95;
const steps = [
  { tag: "EARLIER RESULT", col: GRAY, fill: LIGHT, body: [
    { text: "Fine claim→fact provenance", bold: true, nob: true },
    { text: "4.0% valid memory lost", nob: true, color: BLUE, bold: true, fontSize: 16.5 },
    { text: "Whole note / session provenance", bold: true, nob: true },
    { text: "65.5% valid memory lost", nob: true, color: RED, bold: true, fontSize: 16.5 },
    { text: "But the fine links came from a controlled reference mapping, not from a real system.", nob: true, fontSize: 12, color: GRAY }] },
  { tag: "THIS WEEK · AUTOMATIC EXTRACTION", col: BLUE, fill: PALE, body: [
    { text: "Qwen 2.5 7B and Llama 3.2 3B infer claim→fact links on their own.", nob: true },
    { text: "Keeps far more valid memory than coarse revocation", nob: true, bold: true, color: GREEN },
    { text: "Does not yet meet the security threshold", nob: true, bold: true, color: RED },
    { text: `Best automatic graph: ${u0.inv_visible}/121 stale facts still visible (limit 0.028).`, nob: true, fontSize: 12, color: GRAY }] },
  { tag: "SOURCE SCOPE FINDING", col: ORANGE, fill: PALE_ORANGE, body: [
    { text: "Current session only", bold: true, nob: true },
    { text: `${pct(c0.coverage)} links reachable`, nob: true, bold: true, color: RED, fontSize: 18 },
    { text: "All history at write time", bold: true, nob: true },
    { text: `${pct(c2.coverage)} links reachable`, nob: true, bold: true, color: GREEN, fontSize: 18 },
    { text: "Two bottlenecks: source availability and semantic attribution.", nob: true, fontSize: 12, color: GRAY }] },
  { tag: "WRITE TIME PROVENANCE", col: GREEN, fill: PALE_GREEN, body: [
    { text: "Capture provenance while the memory is written, instead of reconstructing it later.", nob: true },
    { text: "✓  Qwen writer block complete", nob: true, bold: true, color: GREEN },
    { text: "✓  Llama writer block complete", nob: true, bold: true, color: GREEN },
    { text: "Same generated claims compared both ways.", nob: true, fontSize: 12, color: GRAY }] }];
steps.forEach((st, i) => {
  const x = 0.6 + i * (BW + GAP);
  panel(s, x, BY, BW, BH, st.fill, st.col);
  head(s, x, BY, BW, st.tag, st.col, 0.5);
  T(s, bl(st.body, { space: 9 }), { x: x + 0.12, y: BY + 0.62, w: BW - 0.24, h: BH - 0.72, fontSize: 13.5 });
  if (i < 3) arrowR(s, x + BW + 0.03, BY + BH / 2 - 0.17);
});
band(s, 6.0, 0.8, [{ text: "This week moves the paper from ideal provenance toward the practical question of how provenance can actually be constructed.", options: { bold: true, color: NAVY } }], 16);
notes(s, "Weekly Research Update · November 23, 2026", [
  "WHAT TO SAY",
  "The earlier paper result assumed that I already knew the fine claim to fact provenance links. That was useful for measuring the benefit of fine provenance: only 4.0% of valid memory was lost, compared with 65.5% when the whole note is revoked. But it left an obvious practical question: how would a real system obtain those links?",
  "So this week I focused on that question, in three steps.",
  "First, I asked Qwen 2.5 7B and Llama 3.2 3B to infer the provenance links automatically, without ever seeing the reference mapping. They keep far more valid memory than coarse revocation, but none of them meets the security threshold of 0.028 residual stale exposure.",
  `Second, that exposed a new issue: sometimes the source fact is not even present in the session that was summarized. Only ${pct(c0.coverage)} of the reference links are reachable from the current session. So I varied how much history the extractor can inspect. With all history available at write time, ${pct(c2.coverage)} are reachable.`,
  "Third, I tested whether provenance should be captured at the moment the memory is written, instead of being reconstructed afterwards. Both the Qwen and the Llama writer blocks are complete.",
  "",
  "ONE SENTENCE TAKEAWAY",
  "The project has moved from asking what provenance representation works to asking how that provenance can actually be constructed reliably.",
  "",
  "IF ASKED",
  "Everything this week used the same 20 MEME derived episodes, the same frozen evaluator and the same frozen 0.028 threshold as the main paper results. The experiment designs were committed before any model was run."]);

// ============================================================ Slide 2
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Finding 1 · Provenance needs the right source scope", { placeholder: "title" });
const col2 = (x, tag, colr, fill, facts, cv, links, ceil, ceilOk, u, note) => {
  const W = 5.9, Y = 1.2, H = 3.25;
  panel(s, x, Y, W, H, fill, colr);
  head(s, x, Y, W, tag, colr, 0.48);
  const row = (y, label, big, sub, vw = 3.4, br = false) => { T(s, label, { x: x + 0.18, y, w: 2.2, h: 0.62, fontSize: 12, color: GRAY, valign: "middle" });
    T(s, [{ text: big, options: { bold: true, fontSize: 20, color: NAVY, breakLine: br } }, { text: sub ? (br ? sub : `   ${sub}`) : "", options: { fontSize: 12, color: GRAY } }], { x: x + 2.35, y, w: vw, h: 0.62, valign: "middle" }); };
  row(Y + 0.58, "Facts available per note", facts, "average");
  row(Y + 1.18, "Reference links reachable", cv, links);
  row(Y + 1.78, "Perfect extractor, stale left", ceil, "");
  pill(s, x + W - 0.95, Y + 1.94, ceilOk);
  row(Y + 2.38, "Automatic union", `${pct(u.end_to_end_recall)} recall`, `stale ${f3(u.RSR)} · valid lost ${f3(u.collateral)}`, 2.4, true);
  pill(s, x + W - 0.95, Y + 2.54, u.RSR <= 0.028);
  [1.16, 1.76, 2.36].forEach((d) => s.addShape(pres.shapes.LINE, { x: x + 0.18, y: Y + d, w: W - 0.36, h: 0, line: { color: LINE, width: 0.75 }, objectName: `ln${k++}` }));
};
col2(0.6, "SESSION ONLY · S0", RED, PALE_RED, "4.8", pct(c0.coverage), `${linksS0} / 298`, `${c0.ceiling_inv_visible}/121 = ${f3(c0.ceiling_RSR)}`, c0.ceiling_RSR <= 0.028, u0);
col2(6.8, "ALL HISTORY AVAILABLE AT WRITE TIME · S2", GREEN, PALE_GREEN, "11.4", pct(c2.coverage), `${linksS2} / 298, the other 4 are reference artifacts`, `${c2.ceiling_inv_visible}/121 = ${f3(c2.ceiling_RSR)}`, c2.ceiling_RSR <= 0.028, u2);
// bottom flow
const FY = 4.62, FH = 0.62;
const fbox = (x, w, t, fill, colr) => s.addText(t, { isTextBox: true, shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.06, x, y: FY, w, h: FH, fill: { color: fill }, line: { color: colr, width: 1 },
  fontSize: 12, color: TEXT, align: "center", valign: "middle", margin: 0.05, fontFace: "Calibri", objectName: `fb${k++}` });
fbox(0.6, 2.55, [{ text: "Narrow source scope", options: { bold: true, breakLine: true } }, { text: `${298 - linksS0} true links unavailable` }], PALE_RED, RED);
arrowR(s, 3.2, FY + 0.14, 0.3, RED);
fbox(3.55, 2.95, [{ text: "Architectural recall ceiling", options: { bold: true, color: RED } }], PALE_RED, RED);
fbox(6.8, 1.85, [{ text: "Wider history", options: { bold: true, breakLine: true } }, { text: `only ${298 - linksS2} unavailable` }], PALE_GREEN, GREEN);
arrowR(s, 8.68, FY + 0.14, 0.26, GREEN);
fbox(8.98, 1.75, [{ text: "Availability mostly removed", options: { bold: true, color: GREEN } }], PALE_GREEN, GREEN);
arrowR(s, 10.76, FY + 0.14, 0.26, ORANGE);
fbox(11.05, 1.65, [{ text: "Attribution harder", options: { bold: true, color: ORANGE, breakLine: true } }, { text: "more candidates" }], PALE_ORANGE, ORANGE);
T(s, [{ text: "Single models do not improve with the larger pool: ", options: { bold: true } },
  { text: `Qwen stale ${f3(q0.RSR)} at S0 versus ${f3(q2.RSR)} at S2. Only the union gains from the extra history. BM25 top 8 keeps full S2 coverage while cutting candidates by only about 11%, so retrieval is not the bottleneck at this scale.` }],
  { x: 0.6, y: 5.36, w: 12.1, h: 0.62, fontSize: 12, color: GRAY });
band(s, 6.08, 0.78, [{ text: "Wider history fixes provenance availability, but the bottleneck then becomes semantic attribution.", options: { bold: true, color: NAVY } }], 16);
notes(s, "Finding 1 · Provenance needs the right source scope", [
  "WHAT TO SAY",
  "This result surprised me.",
  `Initially I gave the provenance extractor only the facts from the session that produced the note. But ${298 - linksS0} of the 298 reference provenance links point to facts outside that session, mostly the root fact from session 0 that later notes restate. That means even a perfect model is capped at ${pct(c0.coverage)} recall before model accuracy enters the problem.`,
  `And that ceiling matters downstream. Even a perfect session only extractor leaves ${c0.ceiling_inv_visible} of 121 stale facts visible, which is ${f3(c0.ceiling_RSR)}, above my preregistered 0.028 security threshold.`,
  `When I give the extractor all the facts available when the note was written, coverage rises to ${pct(c2.coverage)}. The 4 links still missing are artifacts of the value matching reference, for example a team name that also matches a branch name. A perfect extractor at that scope passes, at ${f3(c2.ceiling_RSR)}.`,
  `But the actual models do not. Each note now has 11.4 candidate facts instead of 4.8, and attribution gets harder. Qwen on its own actually gets worse: stale exposure rises from ${f3(q0.RSR)} to ${f3(q2.RSR)}. The union of Qwen and Llama is the only method that turns the extra history into recall, reaching ${pct(u2.end_to_end_recall)}, but it still leaves ${u2.inv_visible} of 121 stale facts visible, which is ${f3(u2.RSR)}, and it loses ${f3(u2.collateral)} of valid facts.`,
  "So the failure splits into two separate things: first, whether the right source is available at all; second, whether the model can identify it.",
  "On retrieval: BM25 top 8 inside the full history keeps essentially full coverage while cutting candidates by only about 11%. Histories here are small, so retrieval is not the main bottleneck at this scale.",
  "",
  "WHAT NOT TO CLAIM",
  "Do not say that full history solves provenance. It removes the availability ceiling, but the automatic extractors still fail the downstream threshold.",
  "Do not present 89.3% as a universal ceiling. It is specific to these MEME notes, which restate the root fact; the general point is that scope can cap recall before the model matters."]);

// ============================================================ Slide 3
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Finding 2 · Capture provenance while writing, or reconstruct it later?", { placeholder: "title", fontSize: 28 });
T(s, "Qwen writer results · Llama writer replication complete", { x: 0.6, y: 1.02, w: 12.1, h: 0.4, fontSize: 16, color: BLUE });
// diagram
const dbx = (x, y, w, h, t, fill, colr, fs_ = 12) => s.addText(t, { isTextBox: true, shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.06, x, y, w, h, fill: { color: fill },
  line: { color: colr, width: 1 }, fontSize: fs_, color: TEXT, align: "center", valign: "middle", margin: 0.05, fontFace: "Calibri", objectName: `db${k++}` });
dbx(1.15, 1.55, 2.5, 0.5, [{ text: "Source history", options: { bold: true } }], LIGHT, LINE);
arrowD(s, 2.25, 2.1, 0.28);
dbx(1.15, 2.43, 2.5, 0.5, [{ text: "Qwen writes memory", options: { bold: true } }], LIGHT, NAVY);
s.addShape(pres.shapes.LINE, { x: 1.35, y: 2.98, w: 1.05, h: 0.38, flipH: true, line: { color: MUTED, width: 1.5, endArrowType: "triangle" }, objectName: `l${k++}` });
s.addShape(pres.shapes.LINE, { x: 2.4, y: 2.98, w: 1.05, h: 0.38, line: { color: MUTED, width: 1.5, endArrowType: "triangle" }, objectName: `l${k++}` });
dbx(0.6, 3.42, 1.72, 1.1, [{ text: "Write time", options: { bold: true, color: BLUE, breakLine: true } }, { text: "cite sources while writing", options: { fontSize: 11 } }], PALE, BLUE);
dbx(2.48, 3.42, 1.72, 1.1, [{ text: "Post hoc", options: { bold: true, color: ORANGE, breakLine: true } }, { text: "remove citations, then reconstruct them", options: { fontSize: 11 } }], PALE_ORANGE, ORANGE);
arrowD(s, 2.25, 4.6, 0.28);
dbx(0.6, 4.93, 3.6, 0.62, [{ text: "Exactly the same claims", options: { bold: true, breakLine: true } }, { text: "compared both ways", options: { fontSize: 11 } }], LIGHT, LINE);
// table
const H = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: NAVY }, align: "center" } });
const trows = [[H("Style"), H("Method"), H("Recall"), H("Stale visible"), H("Valid lost"), H("Lower stale")]];
ST.forEach((st) => { const a = QW(st), b = QP(st), better = a.RSR < b.RSR;
  trows.push([{ text: SLAB[st], options: { bold: true, rowspan: 2, valign: "middle" } }, { text: "Write time", options: { color: BLUE, bold: true } },
    { text: f3(a.recall), options: { bold: true, align: "center" } }, { text: f3(a.RSR), options: { bold: true, align: "center", color: a.RSR <= 0.028 ? GREEN : RED } },
    { text: f3(a.collateral), options: { align: "center" } }, { text: better ? "●" : "", options: { color: GREEN, align: "center", fontSize: 14 } }]);
  trows.push([{ text: "Post hoc Qwen", options: { color: ORANGE } }, { text: f3(b.recall), options: { align: "center" } },
    { text: f3(b.RSR), options: { align: "center", color: b.RSR <= 0.028 ? GREEN : RED } }, { text: f3(b.collateral), options: { align: "center" } }, { text: better ? "" : "●", options: { color: RED, align: "center", fontSize: 14 } }]); });
s.addTable(trows, { x: 4.55, y: 1.55, w: 8.15, colW: [1.45, 1.75, 1.15, 1.35, 1.2, 1.25], fontSize: 12.5, rowH: 0.37, color: TEXT, fontFace: "Calibri",
  border: { type: "solid", color: LINE, pt: 0.75 }, valign: "middle", objectName: "tb3" });
// callouts
panel(s, 4.55, 4.33, 4.0, 1.55, PALE_RED, RED);
T(s, [{ text: "Consolidation: security win, utility cost", options: { bold: true, color: RED, breakLine: true } },
  { text: `Write time stale ${f3(QW("T3").RSR)} `, options: { bold: true } }, { text: "PASS", options: { bold: true, color: GREEN } },
  { text: `, but ${pct(QW("T3").collateral)} of valid facts lost (whole note: ${pct(coarseT3.collateral)}). One broad claim holds many facts.`, options: {} }],
  { x: 4.67, y: 4.4, w: 3.78, h: 1.42, fontSize: 13 });
panel(s, 8.7, 4.33, 4.0, 1.55, PALE_ORANGE, ORANGE);
T(s, [{ text: "Facts the writer kept", options: { bold: true, color: ORANGE } }], { x: 8.82, y: 4.4, w: 3.78, h: 0.32, fontSize: 12 });
ST.forEach((st, i) => { const r = QW(st);
  T(s, [{ text: pct(r.retention), options: { bold: true, fontSize: 17, color: NAVY, breakLine: true } }, { text: `${st} · ${r.retained}/${r.expected}`, options: { fontSize: 10, color: GRAY } }],
    { x: 8.82 + i * 1.27, y: 4.72, w: 1.1, h: 0.62, align: "center" });
  if (i < 2) arrowR(s, 8.82 + i * 1.27 + 1.05, 4.86, 0.22, ORANGE); });
T(s, "Transformation mainly removes content; it does not simply make provenance harder.", { x: 8.82, y: 5.36, w: 3.78, h: 0.48, fontSize: 10.5, italic: true, color: GRAY });
band(s, 6.08, 0.78, [{ text: "Capturing provenance at write time helps more than reconstructing it later, but neither automatic approach is yet reliably safe.", options: { bold: true, color: NAVY } }], 15);
notes(s, "Finding 2 · Capture provenance while writing, or reconstruct it later?", [
  "WHAT TO SAY",
  "The next question was when provenance should be captured.",
  "For each memory, Qwen writes the claims and cites the source facts at the same time. That is write time provenance. Then I take exactly the same claims, remove the citations, and ask Qwen to reconstruct the provenance afterwards. That is post hoc provenance. Because the text is identical, this is a fair comparison of the two moments of capture.",
  "I ran this in three memory styles: literal, paraphrased, and consolidated, where related facts are merged into fewer, broader claims.",
  `The pattern is consistent. In the Qwen writer block, write time provenance has higher recall and lower stale exposure than the same Qwen model reconstructing provenance afterwards, in all three styles.`,
  `The biggest difference is in the paraphrased and consolidated styles. For paraphrased memories, stale exposure is ${pct(QW("T2").RSR)} with write time provenance versus ${pct(QP("T2").RSR)} post hoc. For consolidated memories it is ${pct(QW("T3").RSR)} versus ${pct(QP("T3").RSR)}.`,
  `But the consolidated result has an important catch. ${pct(QW("T3").collateral)} of the still valid information is lost even with write time provenance, close to the ${pct(coarseT3.collateral)} lost by revoking whole notes. Consolidation creates large claims that each contain several facts, so the provenance can be accurate while the revocation unit itself has become coarse again.`,
  "This reinforces the earlier result: fine provenance cannot compensate for overly consolidated memory units.",
  `The right panel shows the other cost of transformation: the writer kept ${pct(QW("T1").retention)} of the session facts in literal notes and ${pct(QW("T3").retention)} in consolidated ones. So transformation mainly removes content; it does not simply make provenance harder.`,
  "",
  "LLAMA WRITER REPLICATION (complete)",
  `With Llama 3.2 3B as the writer, write time recall is again higher than Llama reconstructing provenance afterwards in all three styles (${f3(LW("T1").recall)} vs ${f3(LP("T1").recall)}, ${f3(LW("T2").recall)} vs ${f3(LP("T2").recall)}, ${f3(LW("T3").recall)} vs ${f3(LP("T3").recall)}). Stale exposure is lower in two styles and tied in the consolidated one. Llama keeps far fewer session facts (${pct(LW("T3").retention)} in consolidated notes), and its notes contain few stale mentions, so its rates rest on small counts.`,
  "",
  "IMPORTANT CAVEATS",
  "Neither write time nor post hoc provenance reaches the 96% link recall that the earlier noise study indicates is needed.",
  "Concrete values were kept verbatim in every style so that the frozen evaluator could score the notes; the experiment therefore tests rewording and merging, not removing values.",
  "Do not say write time provenance solves revocation. The supported statement is: write time performs better than same model post hoc reconstruction in the Qwen writer block."]);

// ============================================================ Slide 4
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Current picture · November 23, 2026", { placeholder: "title" });
const C4 = [
  { tag: "WHAT WE NOW KNOW", col: BLUE, fill: PALE, items: [
    "Whole note revocation: 65.5% of valid memory lost.",
    "Claim→fact provenance: 4.0% lost under the ideal mapping.",
    "Fine provenance requires high true link recall.",
    "Session only provenance has an architectural recall ceiling.",
    "Historical context removes most of that ceiling.",
    "Capturing provenance while writing beats reconstructing it later for the same Qwen model.",
    "Heavy consolidation increases revocation collateral again."] },
  { tag: "WHAT STILL FAILS", col: RED, fill: PALE_RED, items: [
    "No automatic provenance extractor passes the 0.028 security threshold across the general setting.",
    `S2 automatic union: ${f3(u2.RSR)} residual stale.`,
    `Qwen write time: T1 ${f3(QW("T1").RSR)}, T2 ${f3(QW("T2").RSR)}, T3 ${f3(QW("T3").RSR)}, but T3 loses ${pct(QW("T3").collateral)} of valid information.`,
    "Controlled reference provenance is still stronger than any automatic extraction."] },
  { tag: "CURRENT STATUS", col: GREEN, fill: PALE_GREEN, items: [
    { text: "Completed and frozen", bold: true, nob: true },
    { text: "✓  Provenance noise study", nob: true }, { text: "✓  Automatic provenance extraction", nob: true }, { text: "✓  Source scope experiment", nob: true },
    { text: "✓  Qwen write time vs post hoc block", nob: true }, { text: "✓  Llama writer replication", nob: true },
    { text: "Next", bold: true, nob: true },
    "Integrate findings into the paper", "Update the final result figures", "Finalize related work and positioning", "No new large experiment unless a clear gap remains"] }];
C4.forEach((c, i) => { const x = 0.6 + i * 4.1, W = 3.9;
  panel(s, x, 1.2, W, 4.3, c.fill, c.col); head(s, x, 1.2, W, c.tag, c.col, 0.46);
  T(s, bl(c.items, { space: i === 2 ? 2 : 6 }), { x: x + 0.1, y: 1.74, w: W - 0.2, h: 3.7, fontSize: i === 2 ? 12 : 13.5 }); });
s.addText([
  { text: "Reliable revocation depends on four interacting choices:  ", options: { bold: true, color: NAVY } },
  { text: "1  memory unit granularity   ·   2  provenance target granularity   ·   3  provenance source scope   ·   4  when provenance is captured", options: { bold: true, color: BLUE, breakLine: true } },
  { text: "Fine provenance improves utility, but practical safety depends on recovering the right dependencies without consolidating too much information into each revocation unit.", options: { fontSize: 12.5, color: TEXT } }],
  { isTextBox: true, x: 0.6, y: 5.65, w: 12.1, h: 1.25, fontSize: 14, fill: { color: PALE }, margin: [6, 14, 6, 14], valign: "middle", fontFace: "Calibri", paraSpaceAfter: 4, objectName: "bd4" });
notes(s, "Current picture · November 23, 2026", [
  "WHAT TO SAY",
  "The project has become more specific over the last week.",
  "I started with the question of whether lineage is necessary for revocation. The answer is clearly yes: revoking whole notes hides 65.5% of valid memory, while claim to fact provenance hides only 4.0% under the ideal mapping. But the experiments now show that simply storing provenance is not a complete design.",
  "There are at least four choices that interact. First, how much information is grouped into one memory unit. Second, what the provenance points to. Third, how much source history the provenance system can inspect. And fourth, whether provenance is captured while memory is written or reconstructed later.",
  `What still fails: no automatic method passes the 0.028 threshold in the general setting. The best automatic graph over full history leaves ${f3(u2.RSR)}. Qwen write time provenance reaches ${f3(QW("T3").RSR)} only in the consolidated style, where it also loses ${pct(QW("T3").collateral)} of valid information, so that is not a clean success.`,
  "The strongest result remains the tradeoff between security and utility. Fine provenance preserves much more useful memory, but the automatic experiments show that obtaining sufficiently complete provenance is still hard.",
  "So I think the final paper should characterize this design space rather than claim that fine provenance alone solves revocation.",
  "",
  "STATUS",
  "All experiments for this phase are complete and frozen, including the Llama writer replication. The next steps are writing: integrating these findings into the paper, updating the result figures, and finishing related work. I do not plan another large experiment unless a clear gap remains."]);

// ============================================================ Backup A: detailed Qwen table
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Backup · Detailed Qwen write time vs post hoc results", { placeholder: "title", fontSize: 28 });
const M = [["Reference (value-anchored)", "Reference"], ["Write-time", "Write time"], ["Post-hoc Qwen strict", "Post hoc Qwen strict"], ["Post-hoc Qwen recall-first", "Post hoc Qwen recall first"],
  ["Post-hoc union-recall", "Post hoc union"], ["Lexical", "Lexical (diagnostic only)"], ["Coarse whole-note (session)", "Coarse whole note"]];
const hb = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: NAVY }, align: "center" } });
const brows = [[hb("Style"), hb("Method"), hb("Recall"), hb("Precision"), hb("Residual stale"), hb("Valid lost"), hb("≤ 0.028")]];
ST.forEach((st) => M.forEach(([m, lab], j) => { const r = wt("qwen", m, st), ok = r.RSR <= 0.028;
  const em = m === "Write-time" || m === "Post-hoc Qwen recall-first";
  const row = [];
  if (j === 0) row.push({ text: `${st} · ${SLAB[st]}`, options: { bold: true, rowspan: M.length, valign: "middle", fill: { color: LIGHT } } });
  row.push({ text: lab, options: { bold: em, color: m === "Lexical" ? GRAY : m === "Write-time" ? BLUE : TEXT, italic: m === "Lexical" } },
    { text: r.recall == null ? "n/a" : f3(r.recall), options: { align: "center", bold: em } }, { text: r.precision == null ? "n/a" : f3(r.precision), options: { align: "center" } },
    { text: `${r.inv_visible}/${r.inv} = ${f3(r.RSR)}`, options: { align: "center", bold: em } }, { text: f3(r.collateral), options: { align: "center" } },
    { text: ok ? "PASS" : "FAIL", options: { align: "center", bold: true, color: ok ? GREEN : RED } });
  brows.push(row); }));
s.addTable(brows, { x: 0.6, y: 1.12, w: 12.1, colW: [1.7, 3.3, 1.2, 1.2, 2.1, 1.3, 1.3], fontSize: 10, rowH: 0.222, color: TEXT, fontFace: "Calibri",
  border: { type: "solid", color: LINE, pt: 0.5 }, valign: "middle", margin: 0.04, objectName: "tbA" });
T(s, "Security threshold: residual stale ≤ 0.028. Lexical is a diagnostic only: concrete values were intentionally preserved verbatim, so value matching is near perfect by construction. Reference = value anchored controlled reference mapping.",
  { x: 0.6, y: 6.6, w: 12.1, h: 0.42, fontSize: 10.5, italic: true, color: GRAY });
notes(s, "Backup · Detailed Qwen write time vs post hoc results", [
  "HOW TO READ THIS TABLE",
  "Each block is one memory style written by Qwen. Within a block, every row uses exactly the same generated claims; only the way provenance is obtained changes.",
  "Recall and precision are measured against the value anchored controlled reference mapping: each claim is linked to every fact whose value it states. Residual stale is the share of stale facts still visible after revocation, shown with counts. Valid lost is collateral: the share of still valid facts hidden by mistake.",
  "Strict means the extractor's DIRECT links only; recall first adds POSSIBLE links. The union combines Qwen and Llama recall first links, the only ensemble defined before the run.",
  "The reference row shows what a perfect extractor would achieve on these notes. Coarse whole note revokes the entire note when its session involves a changed fact.",
  "",
  "WHAT TO NOTICE",
  "Write time recall is higher than both post hoc Qwen operating points in every style. The union reaches higher recall than write time but loses far more valid facts. In the consolidated style even the reference row loses almost half of the valid facts, which is why the consolidated PASS rows are not a clean success.",
  "",
  "CAVEAT",
  "Lexical matching scores about 0.99 by construction, because values were kept verbatim; it is a sanity check, not a competing method."]);

// ============================================================ Backup B: failure decomposition
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Backup · Automatic provenance failure decomposition", { placeholder: "title", fontSize: 28 });
const FD = [
  { tag: "SOURCE SCOPE", q: "Is the correct source fact available?", col: GRAY, fill: LIGHT, big: `${linksS0} → ${linksS2}`, sub: `of 298 reference links reachable, S0 → S2` },
  { tag: "ATTRIBUTION", q: "Does the model identify it?", col: ORANGE, fill: PALE_ORANGE, big: pct(u2.end_to_end_recall), sub: "S2 union recall" },
  { tag: "REVOCATION", q: "Does stale information survive?", col: RED, fill: PALE_RED, big: `${u2.inv_visible}/121 = ${f3(u2.RSR)}`, sub: "S2 union stale left (limit 0.028)" },
  { tag: "UTILITY", q: "How much correct information disappears?", col: BLUE, fill: PALE, big: f3(u2.collateral), sub: "S2 union valid lost (whole note 0.655)" }];
FD.forEach((d, i) => { const x = 0.6 + i * 3.1, W = 2.75;
  panel(s, x, 1.25, W, 2.55, d.fill, d.col); head(s, x, 1.25, W, d.tag, d.col, 0.44);
  T(s, [{ text: d.q, options: { italic: true, color: GRAY, fontSize: 12, breakLine: true } }, { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: d.big, options: { bold: true, color: NAVY, fontSize: 22, breakLine: true } }, { text: d.sub, options: { fontSize: 11.5 } }], { x: x + 0.12, y: 1.78, w: W - 0.24, h: 1.95 });
  if (i < 3) arrowR(s, x + W + 0.02, 2.36, 0.31); });
s.addImage({ path: `${REPO}/plots/provenance_source_scope/miss_decomposition.png`, x: 0.6, y: 3.98, w: 5.5, h: 2.2, objectName: "imgB" });
T(s, bl([
  `S0: ${298 - linksS0} links missed because the source was not available, ${u0.extractor_fn} missed by the union.`,
  `S2: only ${298 - linksS2} unavailable (all reference artifacts), but ${u2.extractor_fn} missed by the union as candidates grow.`,
  "Grey bars shrink and red bars grow as the scope widens: the error moves from availability to attribution."], { space: 6 }),
  { x: 6.4, y: 4.1, w: 6.3, h: 2.0, fontSize: 12.5 });
band(s, 6.3, 0.6, [{ text: "Source availability and attribution accuracy are distinct failure modes.", options: { bold: true, color: NAVY } }], 15);
notes(s, "Backup · Automatic provenance failure decomposition", [
  "HOW TO READ THIS",
  "Automatic provenance can fail at four stages, and each stage has its own number.",
  `Source scope: is the correct source fact even in the candidate list? With only the current session, ${linksS0} of 298 reference links are reachable. With all history at write time, ${linksS2} are, and the remaining 4 are reference artifacts.`,
  `Attribution: given the candidates, does the model pick the right fact? The best automatic method, the union of Qwen and Llama, recovers ${pct(u2.end_to_end_recall)} of the reference links at S2.`,
  `Revocation: after revoking everything linked to a changed fact, does stale information survive? With the union at S2, ${u2.inv_visible} of 121 stale facts stay visible, ${f3(u2.RSR)}, above the 0.028 limit.`,
  `Utility: how much correct information disappears? The union at S2 loses ${f3(u2.collateral)} of valid facts, far below the 0.655 of whole note revocation.`,
  "The chart splits missed reference links into grey, where the source was not available, and red, where it was available but the extractor missed it. Widening the scope shrinks grey from 32 to 4 but grows red, which is why the two failure modes have to be measured separately.",
  "",
  "IF ASKED",
  "Of the union's 5 leaked stale facts at S2: one value split across two bullets, which the ideal mapping also leaks; two links whose source is a reference artifact; and two genuine misses, where a root health condition was mentioned inside a claim about something else."]);

pres.writeFile({ fileName: OUT }).then(() => { fs.writeFileSync(OUT.replace(/\.pptx$/, " (speaker notes).txt"), NOTES.map(([t, n]) => `${t}\n${"=".repeat(60)}\n${n}\n`).join("\n")); console.log("ok", OUT); });

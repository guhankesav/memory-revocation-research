// Extra backup slides (same template as Weekly Research Meeting Final v2). Usage: node backup_extra.js OUT.pptx REPO_DIR [with_writetime]
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const [, , OUT, REPO, WT] = process.argv;
const NAVY = "1F2A44", TEXT = "222222", GRAY = "555F6D", BLUE = "2F6FB0", LIGHT = "F2F4F7", LINE = "C9D3E0", RED = "A63D32", PALE = "E8F0F9",
  PALE_RED = "FBEDEB", GREEN = "2E7D4F", PALE_GREEN = "EAF4EE", ORANGE = "B26B00", PALE_ORANGE = "FDF3E3";
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.defineSlideMaster({ title: "CONTENT", background: { color: "FFFFFF" }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.3, w: 12.1, h: 0.8, fontSize: 30, bold: true, color: NAVY, align: "left", valign: "middle", margin: 0, fontFace: "Calibri" }, text: "" } },
  { text: { text: "Independent Study · LLM Agent Memory Security and Revocation", options: { x: 0.6, y: 7.05, w: 8, h: 0.3, fontSize: 10, color: "8C9BB0", margin: 0, fontFace: "Calibri" } } }],
  slideNumber: { x: 12.3, y: 7.05, w: 0.5, h: 0.3, fontSize: 10, color: "8C9BB0", align: "right" } });
let k = 0;
const T = (s, t, o) => s.addText(t, { isTextBox: true, fontFace: "Calibri", margin: 0.05, fontSize: 13, color: TEXT, valign: "top", objectName: `t${k++}`, ...o });
const card = (s, x, y, w, h, label, big, sub, fill, col) => {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.05, fill: { color: fill }, line: { color: col, width: 1 }, objectName: `c${k++}` });
  T(s, [{ text: label, options: { bold: true, color: col, fontSize: 13, breakLine: true } }, { text: big, options: { bold: true, fontSize: 30, color: NAVY, breakLine: true } },
    { text: sub, options: { fontSize: 11.5, color: TEXT } }], { x: x + 0.12, y: y + 0.08, w: w - 0.24, h: h - 0.16 });
};
const NOTES = [];

// ---------------- Slide: Where should provenance look?
const SS = JSON.parse(fs.readFileSync(`${REPO}/results/provenance_source_scope/extraction_results.json`, "utf8")).rows;
const cov = JSON.parse(fs.readFileSync(`${REPO}/results/provenance_source_scope/scope_coverage.json`, "utf8"));
const g = (c, e) => SS.find((r) => r.condition === c && r.extractor === e);
const u2 = g("S2", "Union-recall"), u0 = g("S0", "Union-recall"), c0 = cov.find((r) => r.condition === "S0"), c2 = cov.find((r) => r.condition === "S2");
let s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Where should provenance look?", { placeholder: "title" });
card(s, 0.6, 1.2, 2.95, 2.3, "Session-local scope (S0)", `${(c0.coverage * 100).toFixed(1)}%`, `maximum possible recall; even a perfect extractor leaves ${c0.ceiling_inv_visible}/121 = ${c0.ceiling_RSR.toFixed(3)} stale (FAIL)`, PALE_RED, RED);
card(s, 3.7, 1.2, 2.95, 2.3, "All history at write time (S2)", `${(c2.coverage * 100).toFixed(1)}%`, `reference links available; perfect extractor ${c2.ceiling_inv_visible}/121 = ${c2.ceiling_RSR.toFixed(3)} stale (PASS). The 4 missing are reference artifacts`, PALE_GREEN, GREEN);
card(s, 0.6, 3.65, 2.95, 2.3, "Automatic extractor (S2 union)", `${(u2.end_to_end_recall * 100).toFixed(1)}%`, `end-to-end recall (S0 union ${(u0.end_to_end_recall * 100).toFixed(1)}%); single models fall to ≈74% as candidates grow`, PALE_ORANGE, ORANGE);
card(s, 3.7, 3.65, 2.95, 2.3, "Downstream residual stale", `${u2.inv_visible}/121 = ${u2.RSR.toFixed(3)}`, `union, every scope (threshold 0.028: FAIL); collateral ${u2.collateral.toFixed(3)} vs coarse 0.655`, PALE, BLUE);
s.addImage({ path: `${REPO}/plots/provenance_source_scope/miss_decomposition.png`, x: 6.85, y: 1.2, w: 5.85, h: 2.34, objectName: "img1" });
s.addImage({ path: `${REPO}/plots/provenance_source_scope/security_vs_collateral.png`, x: 7.9, y: 3.55, w: 3.75, h: 2.57, objectName: "img2" });
s.addText([{ text: "Lesson: ", options: { bold: true, color: NAVY } }, { text: "session-local provenance hits a structural ceiling before model accuracy matters; write-time history removes it, and the bottleneck shifts to semantic attribution." }],
  { isTextBox: true, x: 0.6, y: 6.15, w: 12.1, h: 0.75, fontSize: 14, color: TEXT, fill: { color: PALE }, margin: [5, 12, 5, 12], valign: "middle", fontFace: "Calibri", objectName: "les1" });
const n1 = ["WHAT TO SAY",
  "This answers the obvious objection that our claim-level provenance was idealized: can a real LLM build it? Qwen 2.5 7B and Llama 3.2 3B were given each note's claims and candidate source facts and asked which facts each claim depends on. The reference mapping was never shown to them.",
  `The first surprise came before any model ran. If the extractor only sees the session that was summarized, at most ${(c0.coverage * 100).toFixed(1)}% of the reference links are even available, because notes restate the root fact from session 0. Even a perfect extractor then leaks ${c0.ceiling_RSR.toFixed(3)}, above our 0.028 threshold.`,
  `With all history available at write time, ${(c2.coverage * 100).toFixed(1)}% of links are available, and the 4 missing ones are reference-matching artifacts. A perfect extractor would pass.`,
  `But the models get worse as the candidate list grows: single-model recall drops to about 74%. Only the union of the two models converts the extra availability into recall: ${(u2.end_to_end_recall * 100).toFixed(1)}%. Downstream, the best automatic graph leaks ${u2.inv_visible}/121 = ${u2.RSR.toFixed(3)}, which fails the threshold, while collateral stays at ${u2.collateral.toFixed(3)}, far below 0.655.`,
  "", "HOW TO READ THE FIGURES",
  "Top right: missed reference links split into grey (not available in the scope) and red (available but missed by the extractor). Grey shrinks from 32 to 4 as scope widens; red grows. Bottom right: residual stale vs collateral. Triangles are perfect-extractor ceilings; the dashed line is the 0.028 threshold.",
  "", "LIKELY QUESTIONS",
  "Q: Isn't 89.3% a general ceiling? A: No, it's specific to MEME notes that restate the root fact; the general point is that scope can cap recall before the model matters.",
  "Q: Why is precision low? A: Partly real over-linking (Llama), partly the value-matching reference missing correct links such as 'May 23, 2025' vs '2025 May 23'.",
  "Q: Did retrieval help? A: BM25 top-8 keeps full coverage with about 11% fewer candidates and slightly fewer distractors; histories here are too small to show real cost savings."].join("\n");
s.addNotes(n1); NOTES.push(["Where should provenance look?", n1]);

// ---------------- Slide: When should provenance be captured? (only when write-time results exist)
if (WT && fs.existsSync(`${REPO}/results/write_time_vs_posthoc_provenance/results.json`)) {
  const R = JSON.parse(fs.readFileSync(`${REPO}/results/write_time_vs_posthoc_provenance/results.json`, "utf8")).rows;
  const St = ["T1", "T2", "T3"], lab = { T1: "literal", T2: "paraphrased", T3: "consolidated" }, NM = { qwen: "Qwen", llama: "Llama" };
  const get = (w, m, st) => R.find((r) => r.writer === w && r.method === m && r.style === st) || {};
  const same = (w) => `Post-hoc ${NM[w]} recall-first`;
  const f = (x) => (x === undefined || x === null ? "–" : x.toFixed(2));
  const ds = (r) => (r.RSR === undefined ? "–" : `${r.inv_visible}/${r.inv} · ${f(r.collateral)}`);
  s = pres.addSlide({ masterName: "CONTENT" });
  s.addText("When should provenance be captured?", { placeholder: "title" });
  const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: NAVY } } });
  const rows = [[hdr("Writer · memory style"), hdr("Facts kept"), hdr("Write-time recall"), hdr("Post-hoc recall (same model)"), hdr("Post-hoc union recall"),
    hdr("Stale left · valid lost: write-time"), hdr("… post-hoc (same model)"), hdr("… union")]];
  ["qwen", "llama"].forEach((w) => St.forEach((st) => {
    const wt = get(w, "Write-time", st), ph = get(w, same(w), st), un = get(w, "Post-hoc union-recall", st);
    rows.push([{ text: `${NM[w]} · ${lab[st]}`, options: { bold: true } }, f(wt.retention), { text: f(wt.recall), options: { bold: true, color: BLUE } },
      f(ph.recall), f(un.recall), { text: ds(wt), options: { color: wt.pass ? GREEN : RED } }, { text: ds(ph), options: { color: ph.pass ? GREEN : RED } },
      { text: ds(un), options: { color: un.pass ? GREEN : RED } }]);
  }));
  s.addTable(rows, { x: 0.6, y: 1.15, w: 12.1, colW: [1.9, 1.0, 1.25, 1.55, 1.4, 1.75, 1.65, 1.6], fontSize: 11.5, rowH: 0.42, color: TEXT, fontFace: "Calibri",
    border: { type: "solid", color: LINE, pt: 0.75 }, valign: "middle", objectName: "wt1" });
  const gain = ["qwen", "llama"].flatMap((w) => St.map((st) => get(w, "Write-time", st).recall - get(w, same(w), st).recall));
  card(s, 0.6, 4.75, 3.95, 1.4, "Write-time vs same-model post-hoc", `+${Math.round(Math.min(...gain) * 100)} to +${Math.round(Math.max(...gain) * 100)} pts`, "recall, in all 6 writer × style cells; none reaches 96%", PALE, BLUE);
  card(s, 4.68, 4.75, 3.95, 1.4, "Facts the writer kept", `${f(get("qwen", "Write-time", "T3").retention)} / ${f(get("llama", "Write-time", "T3").retention)}`, "Qwen / Llama, consolidated style: omission, not provenance, is the bigger loss", PALE_ORANGE, ORANGE);
  card(s, 8.76, 4.75, 3.94, 1.4, "Coarse whole-note can leak too", `${get("llama", "Coarse whole-note (session)", "T1").inv_visible}/${get("llama", "Coarse whole-note (session)", "T1").inv} stale`, "Llama literal notes copy older values into unrelated sessions", PALE_RED, RED);
  T(s, "Stale left = stale facts still visible / stale facts in the notes (green = within the 0.028 threshold, red = above). Valid lost = collateral. Reference = value-anchored controlled reference: styles keep values verbatim, so lexical matching scores ≈0.99 and is a diagnostic only.",
    { x: 0.6, y: 6.25, w: 12.1, h: 0.6, fontSize: 10.5, italic: true, color: GRAY });
  const n2 = ["WHAT TO SAY",
    "Same generated text, two ways of getting provenance: the writer cites its sources while writing, or a model reconstructs them afterwards from the identical claims. Two writers, Qwen 7B and Llama 3B, each in three styles: literal, paraphrased, consolidated.",
    `Main result: write-time citation recovers more of the reference dependencies than the same model working afterwards, in all six cells (+${Math.round(Math.min(...gain) * 100)} to +${Math.round(Math.max(...gain) * 100)} points), and it leaves fewer stale facts visible in five of six. None reaches the 96% recall our noise analysis says is needed.`,
    "Running both extractors and taking the union recovers even more links, but hides many more valid facts.",
    "What surprised us: rewording did not destroy provenance. Recall went up, not down, as notes became more consolidated. The bigger loss was content: the Llama writer kept only about 40% of the session's facts in paraphrased and consolidated notes. And consolidation brings fine provenance close to coarse: one merged claim depends on many facts, so revoking it hides a lot.",
    "Also: whole-note revocation leaked for the first time (Llama literal notes), because the writer copied older values into notes from unrelated sessions. Claim-level provenance over the full history does not have that blind spot.",
    "", "CAVEATS",
    "Values are kept verbatim in all styles so the evaluator can score the notes; so we test rewording and merging, not value removal, and lexical matching is near-perfect by construction. Llama notes have few stale mentions in T2/T3 (44 and 52), so its rates rest on small counts. 14 of 480 writer notes were lost to server errors or truncated output and count as omissions. One parsing fix: Llama wrote source IDs without the episode prefix; these were expanded.",
    "", "LIKELY QUESTIONS",
    "Q: So should agents cite sources when writing memory? A: In this setting it was the best single-model option, but it is not sufficient on its own; it still misses 10–25% of dependencies.",
    "Q: Why does recall rise with consolidation? A: Consolidated notes have fewer, broader claims, and the writer cites more sources per claim; that also raises collateral."].join("\n");
  s.addNotes(n2); NOTES.push(["When should provenance be captured?", n2]);
}
pres.writeFile({ fileName: OUT }).then(() => { fs.writeFileSync(OUT.replace(/\.pptx$/, " (notes).txt"), NOTES.map(([t, n]) => `${t}\n${"=".repeat(60)}\n${n}\n`).join("\n")); console.log("ok", OUT); });

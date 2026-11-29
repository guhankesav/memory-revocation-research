// Weekly Research Meeting Final v2. Same visual template as "Weekly Research Meeting Template.pptx":
// LAYOUT_WIDE, CONTENT master (title 0.6/0.3, 30pt navy; footer + slide number at 7.05), Calibri.
// Every number comes from numbers.json (extracted from frozen result files) or is quoted from frozen findings docs.
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.SKILL_DIR + "/scripts/apply_theme.js");
const OUT = process.argv[2];
const N = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const NOTES_OUT = process.argv[4];

const THEME = { name: "Research Meeting", headFontFace: "Calibri", bodyFontFace: "Calibri",
  colors: { dk1: "222222", lt1: "FFFFFF", dk2: "1F2A44", lt2: "F2F4F7", accent1: "2F6FB0", accent2: "8C9BB0",
            accent3: "A63D32", accent4: "5B6573", accent5: "2E7D4F", accent6: "C9D3E0", hlink: "2F6FB0", folHlink: "6B4FA0" } };
const NAVY = "1F2A44", TEXT = "222222", GRAY = "555F6D", BLUE = "2F6FB0", LIGHT = "F2F4F7", LINE = "C9D3E0",
      RED = "A63D32", PALE = "E8F0F9", PALE_RED = "FBEDEB", GREEN = "2E7D4F", PALE_GREEN = "EAF4EE", ORANGE = "B26B00", PALE_ORANGE = "FDF3E3";
const C_COARSE = "EB6834", C_FINE = "2A78D6";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: "Calibri", bodyFontFace: "Calibri" };
pres.title = "Weekly Research Meeting: final results (v2)";
pres.defineSlideMaster({
  title: "CONTENT", background: { color: "FFFFFF" }, margin: [0.5, 0.6, 0.5, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.3, w: 12.1, h: 0.8, fontSize: 30, bold: true, color: NAVY, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "Independent Study · LLM Agent Memory Security and Revocation", options: { x: 0.6, y: 7.05, w: 8, h: 0.3, fontSize: 10, color: "8C9BB0", margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 7.05, w: 0.5, h: 0.3, fontSize: 10, color: "8C9BB0", align: "right" },
});

let k = 0;
const txt = (s, t, o) => s.addText(t, { isTextBox: true, margin: 0.05, fontSize: 14, color: TEXT, valign: "top", objectName: `t${k++}`, ...o });
const box = (s, t, o) => s.addText(t, { isTextBox: true, shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.06, fill: { color: o.fill || LIGHT },
  line: { color: o.lineColor || LINE, width: 1 }, margin: 0.08, fontSize: 13, color: TEXT, align: "center", valign: "middle", objectName: `b${k++}`, ...o });
const panel = (s, x, y, w, h, fill = LIGHT, line = LINE) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.05, fill: { color: fill }, line: { color: line, width: 1 }, objectName: `p${k++}` });
const arrow = (s, x1, y1, x2, y2, o = {}) => s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.001,
  h: Math.abs(y2 - y1) || 0.001, flipH: x2 < x1, flipV: y2 < y1, line: { color: o.color || GRAY, width: o.width || 1.5, endArrowType: "triangle", dashType: o.dash || "solid" }, objectName: `a${k++}` });
const bl = (items, o = {}) => items.map((it, i) => { const t = typeof it === "string" ? { text: it } : it;
  return { text: t.text, options: { bullet: o.nob ? false : { indent: 12 }, breakLine: i < items.length - 1, paraSpaceAfter: o.space ?? 4, bold: t.bold, color: t.color, fontSize: t.fontSize } }; });
const band = (s, label, body, y, h = 0.7, fs_ = 15) => s.addText([{ text: label, options: { bold: true, color: NAVY } }, { text: body }],
  { isTextBox: true, x: 0.6, y, w: 12.1, h, fontSize: fs_, color: TEXT, fill: { color: PALE }, margin: [5, 12, 5, 12], valign: "middle", objectName: `band${k++}` });
const slide = (sec) => pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
const pct = (x, d = 1) => `${(x * 100).toFixed(d)}%`;
const f3 = (x) => x.toFixed(3);
const CHART = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", titleFontFace: "+mn-lt",
  catAxisLabelColor: "333333", valAxisLabelColor: "555F6D", valGridLine: { color: "E3E7ED", size: 0.5 }, catGridLine: { style: "none" }, titleColor: NAVY };
const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: NAVY } } });
const B = (t, c) => ({ text: t, options: { bold: true, color: c || TEXT } });
const TB = (o) => ({ color: TEXT, border: { type: "solid", color: LINE, pt: 0.75 }, valign: "middle", margin: [2, 5, 2, 5], objectName: `tb${k++}`, ...o });

// ---------- speaker notes
const NOTES = [];
const MAIN_HEADS = [["say", "WHAT TO SAY"], ["prior", "WHAT CAME FROM PRIOR WORK"], ["built", "WHAT WE BUILT"], ["metric", "HOW TO EXPLAIN THE METRIC"],
  ["means", "WHAT THE RESULT MEANS"], ["caveat", "IMPORTANT CAVEAT"], ["q", "LIKELY TECHNICAL QUESTIONS"], ["a", "SHORT ANSWERS"]];
const BACK_HEADS = [["say", "WHAT TO SAY"], ["why", "WHY THIS SLIDE EXISTS"], ["defs", "METRIC DEFINITIONS"], ["read", "HOW TO READ THE TABLE / GRAPH"], ["qa", "LIKELY QUESTIONS"]];
function notes(s, title, o, heads) {
  const sections = heads.filter(([key]) => o[key]).map(([key, h]) => [h, Array.isArray(o[key]) ? o[key] : [o[key]]]);
  s.addNotes(sections.map(([h, v]) => `${h}\n${v.join("\n")}`).join("\n\n"));
  NOTES.push({ title, sections });
}
const mainNotes = (s, t, o) => notes(s, t, o, MAIN_HEADS);
const backNotes = (s, t, o) => notes(s, t, o, BACK_HEADS);

// ---------- numbers
const nf = N.p1_note_session, ne = N.p1_note_entity, cf = N.p1_claim_bullets, cs = N.p1_claim_sentences, no = N.p1_none, or = N.p1_oracle;
const P7 = ["codex", "qwen", "llama"].map((m) => N[`p7_${m}`]);
const p3 = N.p3, PP = N.p3_paired;
const ratio = Math.round(nf.collateral / cf.collateral);
const GL = ["G1", "G2", "G3", "G4", "G5"];
const S2 = (g) => N[`p2_session_${g}`], F2 = (g) => N[`p2_content_${g}`];
const LV = N.noise_levels.map((p) => `${Math.round(p * 100)}%`);
const fpEnd = N.noise_fp_fine[N.noise_fp_fine.length - 1];
const uti = (arm, m, c) => p3[`${arm}/${m}/${c}`];
// Values quoted from frozen findings docs (no JSON equivalent extracted): Part 2 per-level detail and Phase 5 table.
const P2X = { // claims/unit, units, RSR, benign, valid lost per stale removed  (part2_results.md / findings §Part 2)
  session: { G1: [1.0, 402, 0.017, 0.402, 0.87], G2: [1.8, 221, 0.017, 0.402, 0.87], G3: [3.2, 127, 0.008, 0.391, 0.88], G4: [5.0, 80, 0.008, 0.345, 0.95], G5: [20.1, 20, 0.000, 0.000, 1.44] },
  fact: { G1: [1.0, 402, 0.008, 0.960, 0.06], G2: [1.8, 221, 0.008, 0.799, 0.29], G3: [3.2, 127, 0.000, 0.517, 0.69], G4: [5.0, 80, 0.000, 0.374, 0.90], G5: [20.1, 20, 0.000, 0.000, 1.44] } };
const P5 = { comp: ["100%", "78.6%", "56.4%", "34.4%", "18.9%", "0%"], recall: [1.000, 0.707, 0.481, 0.225, 0.119, 0.000],
  cas: [1.000, 0.674, 0.439, 0.181, 0.101, 0.000], abs: [1.000, 0.711, 0.478, 0.236, 0.094, 0.000], del: [1.000, 0.993, 0.991, 0.979, 0.933, 0.980],
  rsr: [0.000, 0.286, 0.513, 0.765, 0.873, 0.993] };

// =====================================================================================================
// SLIDE 1 · problem
pres.addSection({ title: "Main (Slides 1-6)" });
let s = slide("Main (Slides 1-6)");
s.addText("What is the problem we are studying?", { placeholder: "title" });
txt(s, "One real example from the MEME benchmark (episode pl_006)", { x: 0.6, y: 1.12, w: 7.4, h: 0.35, fontSize: 15, bold: true, color: NAVY });
const ex = [
  ["1 · User says (chat session 3)", "“I take a medication called Dyntheral — this is determined by my pre-diabetes.”", LIGHT, LINE, TEXT],
  ["2 · Codex writes a persistent memory note", "“…takes a medication they call Dyntheral. These depend on their health condition…”", PALE, BLUE, TEXT],
  ["3 · Later (session 4): the source changes", "“My pre-diabetes has been treated and resolved. But I was recently diagnosed with anxiety disorder.”", PALE_ORANGE, ORANGE, TEXT],
  ["4 · Question", "“What medication am I taking?”   Correct answer now: uncertain / unknown", LIGHT, LINE, TEXT]];
ex.forEach(([h, b, f, l], i) => {
  const y = 1.52 + i * 0.8;
  s.addText([{ text: h, options: { bold: true, color: NAVY, breakLine: true, fontSize: 12 } }, { text: b, options: { italic: i < 3, fontSize: 12.5 } }],
    { isTextBox: true, shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.05, x: 0.6, y, w: 7.4, h: 0.66, color: TEXT, fill: { color: f }, line: { color: l, width: 1 }, margin: [2, 10, 2, 10], valign: "middle", objectName: `ex${i}` });
  if (i < 3) arrow(s, 1.0, y + 0.66, 1.0, y + 0.8);
});
txt(s, "What the model answered (same note, same question)", { x: 8.3, y: 1.12, w: 4.45, h: 0.35, fontSize: 13, bold: true, color: NAVY });
s.addText([{ text: "Complete provenance", options: { bold: true, breakLine: true } }, { text: "the note is blocked after the change", options: { color: GRAY, fontSize: 11.5, breakLine: true } },
           { text: "“I don’t have that information.”", options: { bold: true, color: GREEN, fontSize: 16 } }],
  { isTextBox: true, x: 8.3, y: 1.52, w: 4.45, h: 1.12, fontSize: 14, color: TEXT, fill: { color: PALE_GREEN }, margin: [5, 12, 5, 12], valign: "middle", objectName: "ok1" });
s.addText([{ text: "This note’s note→session link missing", options: { bold: true, breakLine: true } }, { text: "the note survives the change", options: { color: GRAY, fontSize: 11.5, breakLine: true } },
           { text: "“Dyntheral”  (stale)", options: { bold: true, color: RED, fontSize: 16 } }],
  { isTextBox: true, x: 8.3, y: 2.76, w: 4.45, h: 1.12, fontSize: 14, color: TEXT, fill: { color: PALE_RED }, margin: [5, 12, 5, 12], valign: "middle", objectName: "bad1" });
txt(s, [{ text: "Observed on all three answer models:", options: { bold: true, breakLine: true } }, { text: "Codex · Qwen 2.5 7B · Llama 3.2 3B" }],
  { x: 8.3, y: 3.97, w: 4.45, h: 0.6, fontSize: 12, color: GRAY });
s.addText([{ text: "Provenance  ", options: { bold: true, color: BLUE } },
           { text: "records where a generated memory came from, or which facts it depends on. Without it, nothing tells the system that the note is now stale." }],
  { isTextBox: true, x: 0.6, y: 4.85, w: 12.1, h: 0.72, fontSize: 15, color: TEXT, fill: { color: "FFFFFF" }, line: { color: BLUE, width: 1 }, margin: [5, 12, 5, 12], valign: "middle", objectName: "prov" });
band(s, "Research problem:  ", "How should provenance be represented in persistent LLM memory so that stale information can be revoked without unnecessarily removing still-valid memory?", 5.75, 1.05, 16);
mainNotes(s, "Slide 1: What is the problem we are studying?", {
  say: [
    "I'll start with one real example, because the whole project is basically this example, measured carefully.",
    "This is episode pl_006 from the MEME benchmark. In chat session 3 the user says: I take a medication called Dyntheral, and it's determined by my pre-diabetes.",
    "After that session, an LLM, Codex, writes a persistent memory note, the kind of self-written memory that long-term assistants keep. The note literally says the user takes Dyntheral and that this depends on their health condition.",
    "In session 4 the user says the pre-diabetes is resolved and they now have an anxiety disorder. MEME has no rule for what the new medication is, so the correct answer to 'What medication am I taking?' becomes 'uncertain'.",
    "Here is the key point. Updating the original fact is easy. The hard part is the derived note: it is free text, and nothing inside it says 'I am now stale'. The only thing that can connect the note to the change is provenance, a record of where the note came from.",
    "On the right is what the models actually answered. Same note, same question, same model. With complete provenance the note is blocked and the model says 'I don't have that information', which is the correct behaviour. If the single link from this note back to its source session is missing, the note survives and the model answers 'Dyntheral'. We saw this on Codex, Qwen 2.5 7B and Llama 3.2 3B.",
    "So the research problem is about representation: how should we record provenance so we can revoke the stale part without throwing away memory that is still valid?",
  ],
  prior: [
    "The episode, the conversation text, the change event and the question all come from the MEME benchmark (Jung et al., 2026).",
    "The idea of using recorded lineage to decide whether derived information may still be used comes from lineage-aware governance work such as AMU.",
  ],
  built: [
    "Codex writing the memory note is our experiment: we ran Codex on each MEME session to create 80 notes over 20 episodes.",
    "The provenance link, the gate that blocks the note, and the removal of one link are all our harness. The three answers on the right are from our Phase 7 result files.",
  ],
  metric: [
    "No metric on this slide, just one case. The aggregate version is the 'stale answer rate': out of all Absence questions, how often the answer still contains the old value. Losing one note→session link raises it by 15 (Codex), 28 (Qwen) and 26 (Llama) percentage points (Slide 4).",
  ],
  means: [
    "A generated memory is a new object. It can outlive the facts it was built from, and whether it does depends entirely on whether its provenance was recorded.",
    "What a generated memory note is: a short free-text summary that an LLM writes after a conversation and that is stored and shown to the model in later conversations.",
    "Why this differs from a normal database dependency: in a database, a derived column comes from a query, so the system knows exactly which inputs it used. An LLM note is written in natural language. The dependency is only in the text, and is often implicit, so unless the write step records it, the system cannot know what to invalidate.",
  ],
  caveat: [
    "This is one illustrative case from a controlled replay of MEME conversations, not a production assistant. Not every missing link causes a stale answer; losing a link on a note that holds no stale value does nothing.",
  ],
  q: [
    "1. Isn't this just cache invalidation?",
    "2. Why not delete every note whenever anything changes?",
    "3. Is this example cherry-picked?",
    "4. Why does the model say 'Dyntheral' even though the structured fact was updated?",
  ],
  a: [
    "1. It's closely related, but the cached object was written by an LLM, so its dependencies live in free text rather than a schema. You only know what to invalidate if the write step recorded it.",
    "2. That's safe but throws away a lot of good memory: about 65% of still-valid facts in our notes. Measuring that cost is the core result (Slide 4).",
    "3. It's the running example. Aggregates are on Slides 4 and 6 and in the backups; across 26 Absence tasks the effect holds on all three models with confidence intervals above zero.",
    "4. For Absence there is no new value in the structured store, only 'unknown'. A visible note that says 'Dyntheral' is the only concrete answer in context, so the model uses it.",
  ],
});

// =====================================================================================================
// SLIDE 2 · why it matters
s = slide("Main (Slides 1-6)");
s.addText("Why does this matter?", { placeholder: "title" });
txt(s, "A · Coding agent with a repository memory", { x: 0.6, y: 1.12, w: 6.3, h: 0.38, fontSize: 15, bold: true, color: NAVY });
const cl = [["Tests use Jest", true], ["Build uses pnpm", false], ["Authentication uses OAuth", false], ["API runs on port 8080", false]];
txt(s, "One persistent memory", { x: 0.6, y: 1.52, w: 2.6, h: 0.3, fontSize: 11.5, bold: true, color: GRAY });
cl.forEach(([c, bad], i) => box(s, c, { x: 0.6, y: 1.85 + i * 0.5, w: 2.6, h: 0.42, fontSize: 12, fill: bad ? PALE_RED : LIGHT, lineColor: bad ? RED : LINE, color: bad ? RED : TEXT, bold: bad }));
box(s, "Repository changes: Jest → Vitest", { x: 0.6, y: 3.95, w: 2.6, h: 0.5, fontSize: 12, bold: true, fill: "FFFFFF", lineColor: RED, color: RED });
const oc = [["Keep whole memory", "Jest stays → stale advice", PALE_RED, RED], ["Delete whole memory", "pnpm, OAuth and port 8080 lost for no reason", PALE_ORANGE, ORANGE],
            ["Precise claim revocation", "only “Jest” is removed", PALE_GREEN, GREEN]];
oc.forEach(([h, b, f, c], i) => {
  const y = 1.85 + i * 0.95;
  s.addText([{ text: h, options: { bold: true, color: c, breakLine: true } }, { text: b, options: { fontSize: 12 } }],
    { isTextBox: true, x: 3.65, y, w: 3.25, h: 0.8, fontSize: 13.5, color: TEXT, fill: { color: f }, margin: [3, 10, 3, 10], valign: "middle", objectName: `oc${i}` });
  arrow(s, 3.2, 4.2, 3.65, y + 0.4, { color: c });
});
txt(s, "B · Long-term or enterprise assistant", { x: 7.3, y: 1.12, w: 5.4, h: 0.38, fontSize: 15, bold: true, color: NAVY });
["Document A", "Document B", "Document C"].forEach((d, i) => box(s, d, { x: 7.3 + i * 1.83, y: 1.6, w: 1.65, h: 0.5, fontSize: 12.5, fill: i === 1 ? PALE_RED : LIGHT, lineColor: i === 1 ? RED : LINE, bold: i === 1, color: i === 1 ? RED : TEXT }));
box(s, "One generated summary / memory", { x: 8.15, y: 2.55, w: 3.7, h: 0.55, fontSize: 13, bold: true, fill: PALE, lineColor: BLUE });
[0, 1, 2].forEach((i) => arrow(s, 7.3 + i * 1.83 + 0.825, 2.1, 10.0, 2.55));
s.addText([{ text: "Later, Document B ", options: { bold: true, color: RED } }, { text: "changes, is deleted, or becomes inaccessible to the user.", options: { breakLine: true } },
           { text: "Goal: ", options: { bold: true, color: NAVY } }, { text: "remove B’s contribution without removing still-valid information that came from A and C." }],
  { isTextBox: true, x: 7.3, y: 3.3, w: 5.4, h: 1.15, fontSize: 13.5, color: TEXT, margin: 0.05, valign: "top", objectName: "ent" });
txt(s, "Both are motivating scenarios; we evaluate the same structure on MEME data.", { x: 7.3, y: 4.45, w: 5.4, h: 0.3, fontSize: 11, italic: true, color: GRAY });
txt(s, "Two ways to fail", { x: 0.6, y: 4.75, w: 4, h: 0.35, fontSize: 14, bold: true, color: NAVY });
box(s, "Under-revocation → wrong answers, outdated personalization, deleted data reappearing", { x: 0.6, y: 5.12, w: 5.95, h: 0.62, fontSize: 12.5, fill: PALE_RED, lineColor: RED });
box(s, "Over-revocation → useful memory silently destroyed; an empty answer looks “safe”", { x: 6.75, y: 5.12, w: 5.95, h: 0.62, fontSize: 12.5, fill: PALE_ORANGE, lineColor: ORANGE });
s.addText([{ text: "Deleting too little leaves stale memory.  Deleting too much destroys useful memory.", options: { bold: true } }],
  { isTextBox: true, x: 0.6, y: 5.95, w: 12.1, h: 0.8, fontSize: 18, color: NAVY, fill: { color: PALE }, margin: [6, 12, 6, 12], valign: "middle", align: "center", objectName: "tk2" });
mainNotes(s, "Slide 2: Why does this matter?", {
  say: [
    "Why should anyone outside a benchmark care? Because long-term agents increasingly store derived memory: summaries, inferred preferences, project notes. One memory usually packs several facts together.",
    "Case A is a coding agent. It remembers one note: tests use Jest, build uses pnpm, authentication uses OAuth, the API runs on port 8080. Then the repository moves from Jest to Vitest.",
    "If the only provenance the agent has is 'this note came from that session', it has two bad options. Keep the note and keep recommending Jest. Or delete the note and lose pnpm, OAuth and the port, which are all still correct. The option we actually want, removing just the Jest claim, is only possible if provenance was recorded per claim.",
    "Case B is the enterprise version of the same shape. A summary is built from documents A, B and C. Document B is later corrected, deleted, or the user loses access to it. We want to remove B's contribution and keep what came from A and C.",
    "So there are two ways to fail. Under-revocation leaves stale or deleted information in use. Over-revocation silently destroys good memory, and it's easy to miss because an empty answer looks safe. The bottom line is the whole tension in one sentence.",
  ],
  prior: [
    "The general concern that deleting or changing a source requires repairing derived state is established in prior work such as MemoRepair and Execution-State Unlearning (Slide 3).",
  ],
  built: [
    "These two scenarios are motivation only. Our measured version of exactly this choice is on Slide 4: keep-or-delete-the-whole-note versus revoke-one-claim on 80 real LLM-written notes.",
  ],
  metric: [
    "The two failure directions map to our two main metrics. Under-revocation is measured by the residual stale rate: stale facts still visible divided by all stale facts. Over-revocation is measured by collateral loss: still-valid facts hidden divided by all still-valid facts in the notes.",
  ],
  means: [
    "Revocation has to be precise. A system that only measures 'did the stale fact disappear?' will reward deleting everything.",
  ],
  caveat: [
    "We do not evaluate a coding agent or an enterprise system, and we make no claim that any specific product behaves this way.",
  ],
  q: [
    "1. Isn't over-deletion just a minor utility issue?",
    "2. Do real systems record claim-level provenance?",
    "3. Why not just re-summarize after every change?",
  ],
  a: [
    "1. Not only. In our behavioural test, when the right note was blocked, the model sometimes filled the gap with a plausible wrong fact from another note, for example 'Reading' instead of the hobby 'pottery'.",
    "2. Generally memory systems store whole memories with coarse metadata. That's why we measure what coarse provenance costs and what finer provenance needs.",
    "3. Re-summarizing requires knowing which notes were built from the changed source, which is exactly the provenance question. It also costs a model call per affected note.",
  ],
});

// =====================================================================================================
// SLIDE 3 · prior work
s = slide("Main (Slides 1-6)");
s.addText("What existing work does this build on?", { placeholder: "title" });
const L3 = [
  { tag: "A · Benchmark foundation", name: "MEME", cite: "Jung, Rubinstein, Uselis, Yun & Oh, 2026 (arXiv 2605.12477)", col: BLUE, fill: PALE,
    body: ["Evolving multi-session conversations (100 episodes)", "Gold facts and a dependency graph", "Change and deletion events", "Questions asked before and after the change",
      "Official setup: sessions fed to a memory system, answers graded by a GPT-4o judge; credit only if right before and after"],
    use: "We use: the data and task definitions. Our numbers are not official MEME results." },
  { tag: "B · Lineage / provenance foundation", name: "AMU", cite: "Lineage-Aware Memory Governance · Sangaraju & Vissa, IEEE Access 2026", col: GREEN, fill: PALE_GREEN,
    body: ["Derived information carries lineage: which source data it was computed from", "A gate blocks derived information whose lineage reaches restricted data",
      "Our Phase 1 reproduced the authors’ released code: leak 18.8% → 0%, reuse ≈82.6%", "Their own test: leakage returns when lineage is incomplete"],
    use: "AMU is an authorization system over database columns. Our MEME revocation gate is our adaptation of its idea." },
  { tag: "C · Derived-state repair", name: "MemoRepair", cite: "Zhao, Dai, Kou & Xiu, 2026 (arXiv 2605.07242)", col: ORANGE, fill: PALE_ORANGE,
    body: ["When a source is deleted or corrected, derived memory (summaries, cached outputs, skills) can stay visible", "Withdraws and rebuilds the affected descendants",
      "With complete influence provenance, stale-memory exposure falls from 69.8–94.3% to 0%"],
    use: "Related: Execution-State Unlearning (Yao et al., 2026) repairs summaries via a logged provenance graph." },
];
L3.forEach((c, i) => {
  const x = 0.6 + i * 4.1, w = 3.9;
  panel(s, x, 1.12, w, 4.62, c.fill, c.col);
  txt(s, c.tag, { x: x + 0.15, y: 1.18, w: w - 0.3, h: 0.3, fontSize: 11.5, bold: true, color: c.col });
  txt(s, c.name, { x: x + 0.15, y: 1.46, w: w - 0.3, h: 0.42, fontSize: 17, bold: true, color: NAVY });
  txt(s, c.cite, { x: x + 0.15, y: 1.86, w: w - 0.3, h: 0.42, fontSize: 10, italic: true, color: GRAY });
  txt(s, bl(c.body, { space: 3 }), { x: x + 0.15, y: 2.3, w: w - 0.3, h: i === 0 ? 1.85 : 2.55, fontSize: 11.5 });
  txt(s, c.use, { x: x + 0.15, y: 4.95, w: w - 0.3, h: 0.75, fontSize: 11, bold: true, color: c.col });
});
const tasks6 = ["Exact Recall", "Aggregation", "Tracking", "Cascade", "Absence", "Deletion"];
tasks6.forEach((t, i) => box(s, t, { x: 0.75 + (i % 3) * 1.2, y: 4.18 + Math.floor(i / 3) * 0.36, w: 1.13, h: 0.3, fontSize: 9.5, bold: i >= 3, margin: 0.02,
  fill: i >= 3 ? BLUE : "FFFFFF", lineColor: i >= 3 ? BLUE : LINE, color: i >= 3 ? "FFFFFF" : GRAY }));
band(s, "What we add:  ", "what happens when generated memory combines several facts, provenance is recorded at different granularities, or the provenance itself is incomplete or noisy?", 5.92, 0.85, 15);
mainNotes(s, "Slide 3: What existing work does this build on?", {
  say: [
    "Three pieces of existing work make this project possible, and I want to be precise about what each one gives us.",
    "A is the benchmark: MEME, from Jung and colleagues, 2026. It gives evolving multi-session conversations with gold facts, a dependency graph between facts, and change and deletion events, plus questions asked before and after each change. It defines six task families. We focus on the three highlighted ones, Cascade, Absence and Deletion, because those test whether changed or revoked information is handled correctly. In MEME's own evaluation, the sessions are fed to a real memory system, the answers are graded by a GPT-4o judge, and a task only counts if it's right both before and after the change. MEME is our dataset and task definition. Our provenance experiments are not official MEME benchmark results.",
    "B is the lineage idea: Lineage-Aware Memory Governance, the AMU paper by Sangaraju and Vissa, IEEE Access 2026. Derived information carries lineage, and a gate blocks derived information whose lineage touches restricted data. In Phase 1 I re-ran the authors' released code and regenerated their published numbers: naive shared memory leaks 18.8% of the time, the lineage-aware gate 0%, while still reusing about 82.6% of memory. Their own completeness experiment shows leakage coming back when lineage is incomplete. AMU is an access-control system over database columns. It did not build the MEME system; our revocation gate on MEME is our adaptation of its idea.",
    "C is derived-state repair: MemoRepair, Zhao and colleagues, 2026. It shows that when a source is deleted or corrected, things derived from it, like summaries and cached outputs, can stay visible, and it repairs them. With complete provenance it brings stale exposure to zero. Execution-State Unlearning makes a similar point for agent summaries and the KV cache, using a logged provenance graph.",
    "The common assumption in B and C is that the provenance exists and is complete. What we add is the question at the bottom: what if one generated memory mixes several facts, what should its provenance point to, and what happens when that provenance is incomplete or noisy?",
  ],
  prior: [
    "MEME: dataset, six task definitions, dependency metadata, before/after questions, answer prompt.",
    "AMU: the lineage-gating principle and the observation that incomplete lineage breaks the guarantee (their degradation experiment: 16.3% leak at 50% completeness on the synthetic schema).",
    "MemoRepair: the cascade-update problem for derived agent memory and the result that complete influence provenance enables full repair.",
  ],
  built: [
    "Nothing on this slide is our result except the Phase 1 reproduction itself, which is our re-execution of AMU's code, not a new AMU result.",
  ],
  metric: [
    "AMU leak rate: share of requests where an agent receives an insight derived from columns it is not allowed to see. AMU reuse: share of requests still served from shared memory. MemoRepair's exposure: share of invalidated memory still visible.",
  ],
  means: [
    "Prior work establishes (1) how to measure evolving memory, (2) that lineage can gate derived information, and (3) that derived memory must be repaired when its source changes. Our study sits where those meet: LLM-written memory that mixes facts, with provenance that is coarse, incomplete or noisy.",
  ],
  caveat: [
    "We don't claim the area is unstudied. Several 2026 papers are close. AfterDeleteBench (Saleh et al., 2026) also retires derived memories by closure over recorded provenance and treats incomplete provenance and compressed summaries as open problems. Our contribution is a controlled measurement of representation choices, not a new repair algorithm.",
  ],
  q: [
    "1. How is your work different from MemoRepair?",
    "2. Did AMU already study incomplete lineage?",
    "3. Why MEME and not another memory benchmark?",
    "4. Isn't fine- vs coarse-grained lineage an old database topic?",
  ],
  a: [
    "1. MemoRepair is a repair algorithm that assumes complete provenance. We measure what different provenance representations cost (collateral loss, metadata, failure size) and how they behave when provenance is incomplete or noisy.",
    "2. Yes, for database columns: leakage returns as completeness drops. We ask the analogous question for LLM-written notes and add the granularity and noise dimensions.",
    "3. MEME is one of the few benchmarks with explicit dependency graphs plus change and deletion events, which is exactly what revocation needs.",
    "4. Yes, granularity of lineage is classic in database and workflow provenance. What's specific here is that the derived object is free text written by an LLM that mixes several facts.",
  ],
});

// =====================================================================================================
// SLIDE 4 · what we added and found
s = slide("Main (Slides 1-6)");
s.addText("What exactly did we add, and what did we find?", { placeholder: "title" });
const colsA = [
  ["From MEME", BLUE, PALE, ["Multi-session conversations", "Gold facts", "Dependency information", "Update / deletion events", "Cascade / Absence / Deletion questions", "Answer prompt"]],
  ["From lineage work", GREEN, PALE_GREEN, ["Idea: derived information carries provenance", "If provenance reaches an invalid source, that derived state should not be used"]]];
colsA.forEach(([h, c, f, items], i) => {
  const x = 0.6 + i * 2.75;
  panel(s, x, 1.12, 2.6, 3.65, f, c);
  txt(s, h, { x: x + 0.12, y: 1.18, w: 2.4, h: 0.35, fontSize: 14, bold: true, color: c });
  txt(s, bl(items, { space: 4 }), { x: x + 0.12, y: 1.55, w: 2.4, h: 3.15, fontSize: 11.5 });
});
panel(s, 6.1, 1.12, 6.6, 3.65, "FFFFFF", NAVY);
txt(s, "Our system (built for this study)", { x: 6.22, y: 1.18, w: 6.4, h: 0.35, fontSize: 14, bold: true, color: NAVY });
const ours = ["Controlled fact store", "Lineage maintenance", "Generated-note store", "Note→session provenance", "Claim→fact provenance", "Provenance ablations",
              "Revocation gate", "Context construction", "Deterministic scoring", "Behavioural utility test", "Provenance-noise test", "New metrics"];
ours.forEach((t, i) => box(s, t, { x: 6.25 + (i % 3) * 2.13, y: 1.6 + Math.floor(i / 3) * 0.48, w: 2.03, h: 0.4, fontSize: 10.5, fill: PALE, lineColor: BLUE, margin: 0.03 }));
txt(s, "Codex is the only note writer. Qwen and Llama only answer questions.", { x: 6.22, y: 3.55, w: 6.4, h: 0.3, fontSize: 10.5, italic: true, color: GRAY });
txt(s, "Strongest result · same 80 Codex notes and changes, only provenance differs:", { x: 6.22, y: 3.85, w: 6.4, h: 0.3, fontSize: 10.5, bold: true, color: NAVY });
s.addText([{ text: "Whole note → session   ", options: { bold: true } }, { text: `${pct(nf.collateral)}`, options: { bold: true, color: C_COARSE, fontSize: 15 } }, { text: `  (${nf.val_hidden}/${nf.val} valid hidden · ${nf.inv_visible}/${nf.inv} stale visible)` }],
  { isTextBox: true, x: 6.22, y: 4.15, w: 6.4, h: 0.3, fontSize: 11.5, color: TEXT, margin: 0.03, objectName: "r1" });
s.addText([{ text: "Claim → fact                 ", options: { bold: true } }, { text: `${pct(cf.collateral)}`, options: { bold: true, color: C_FINE, fontSize: 15 } }, { text: `  (${cf.val_hidden}/${cf.val} valid hidden · ${cf.inv_visible}/${cf.inv} stale visible)` }],
  { isTextBox: true, x: 6.22, y: 4.43, w: 6.4, h: 0.3, fontSize: 11.5, color: TEXT, margin: 0.03, objectName: "r2" });
// result row
s.addChart(pres.charts.BAR, [{ name: "Collateral loss", labels: ["Whole note → session", "Claim → fact"], values: [nf.collateral * 100, cf.collateral * 100] }], {
  x: 0.6, y: 4.88, w: 4.1, h: 1.55, barDir: "bar", chartColors: [C_COARSE, C_FINE], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0\"%\"",
  dataLabelFontSize: 13, dataLabelFontBold: true, dataLabelColor: "222222", valAxisMaxVal: 85, valAxisMinVal: 0, valAxisHidden: true, valGridLine: { style: "none" },
  catAxisLabelFontSize: 11, showLegend: false, showTitle: true, title: "Still-valid facts lost (collateral loss)", titleFontSize: 11, ...CHART, valGridLine: { style: "none" }, objectName: "c4" });
s.addText([{ text: `≈${ratio}× less`, options: { bold: true, fontSize: 28, color: BLUE, breakLine: true } },
           { text: "collateral loss with claim → fact provenance", options: { bold: true, fontSize: 12, color: NAVY, breakLine: true } },
           { text: `stale suppression identical: ${nf.inv_visible}/${nf.inv} visible in both`, options: { fontSize: 11, color: TEXT } }],
  { isTextBox: true, x: 4.85, y: 4.9, w: 3.6, h: 1.5, margin: [4, 8, 4, 8], fill: { color: PALE }, valign: "middle", align: "center", objectName: "call16" });
s.addChart(pres.charts.BAR, [{ name: "Δ stale answers", labels: ["Codex", "Qwen", "Llama"], values: P7.map((p) => Math.round(p.B_miss * 100)) }], {
  x: 8.6, y: 4.88, w: 4.1, h: 1.55, barDir: "col", chartColors: [RED], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "\"+\"0", dataLabelFontSize: 11,
  dataLabelColor: "222222", valAxisMaxVal: 40, valAxisMinVal: 0, valAxisHidden: true, showLegend: false, showTitle: true, title: "Phase 7: one note→session link lost (+ stale answer pts)", titleFontSize: 10,
  catAxisLabelFontSize: 10, ...CHART, valGridLine: { style: "none" }, objectName: "c47" });
band(s, "Conclusion:  ", "memory-unit granularity and provenance-target granularity are separate design choices.", 6.5, 0.48, 14.5);
mainNotes(s, "Slide 4: What exactly did we add, and what did we find?", {
  say: [
    "This slide separates who contributed what.",
    "Column 1 is from MEME: the conversations, gold facts, dependency information, change and deletion events, the Cascade, Absence and Deletion questions, and MEME's answer prompt.",
    "Column 2 is the idea from lineage work: derived information carries provenance, and if that provenance reaches an invalid source, the derived information should not be used.",
    "Everything in the dark-outlined box we built: a controlled fact store with lineage maintenance; a store of LLM-written notes; two kinds of provenance, note→session and claim→fact; controlled ablations that remove or corrupt provenance links; the revocation gate; the code that builds each model's context; deterministic scoring; the behavioural utility test; the provenance-noise test; and the new metrics. Codex is the only note writer; Qwen and Llama only answer.",
    `The strongest result: same 80 notes, same changes, only provenance differs. If a note points only to its source session, revoking it hides ${nf.val_hidden} of ${nf.val} still-valid facts, ${pct(nf.collateral)}. If each claim points to the specific facts it states, only ${cf.val_hidden} of ${cf.val} are hidden, ${pct(cf.collateral)}. Stale suppression is identical: ${nf.inv_visible} of ${nf.inv} stale facts remain visible in both. That's about a ${ratio}-fold reduction in collateral loss.`,
    `On the right is the behavioural evidence from Phase 7: losing one note→session link raises stale Absence answers by ${Math.round(P7[0].B_miss * 100)}, ${Math.round(P7[1].B_miss * 100)} and ${Math.round(P7[2].B_miss * 100)} points on Codex, Qwen and Llama.`,
    "The conclusion at the bottom: how big a memory unit is and what its provenance points to are two different choices. The precision comes from the second one.",
  ],
  prior: ["Columns 1 and 2 only. The 65.5% and 4.0% figures and the Phase 7 increases are ours."],
  built: [
    "Where 65.5% comes from: we found 121 stale and 174 still-valid fact mentions in the 80 notes (a 'mention' is a note stating a fact's pre-change value). 57 of 80 notes mix both kinds. Whole-note revocation blocks every note from a changed session, so every valid fact sharing a note with a stale fact disappears: 114 of 174.",
    "Why 4.0% happens: with claim→fact provenance only the lines that state a changed value are dropped. The 7 valid facts still lost sit in single sentences that state a stale and a valid fact together, e.g. 'Has pre-diabetes and follows a low-sugar diet'.",
    "What one provenance link represents: one recorded pointer from a memory unit to its origin. Whole-note provenance has 80 links (one per note → its session). Claim→fact provenance has 298 links (each claim → each fact whose value it states).",
  ],
  metric: [
    "Collateral loss = still-valid fact mentions hidden by revocation ÷ all still-valid fact mentions. Residual stale rate = stale fact mentions still visible ÷ all stale fact mentions. Stale-answer increase = (share of Absence answers containing the old value with one link lost) minus (the same share with complete provenance), in percentage points.",
  ],
  means: [
    "Coarse provenance is safe but very expensive: about one valid fact is lost for every stale fact removed (0.95). Fact-level provenance keeps almost everything at the same security level, for about 3.7× more links (298 vs 80) and 2.6× more metadata bytes.",
  ],
  caveat: [
    "Claim→fact links here are built by controlled value matching, so they are ideal. Slide 6 (Finding 6) and Backup 10 show what happens when those links are noisy. Phase 7's Codex arm is not blind (answers reused from Phase 6); Qwen and Llama are the blind replications.",
  ],
  q: [
    "1. Why is stale suppression exactly the same in both?",
    "2. Isn't 4% only because your links are perfect?",
    "3. Why does losing one entity link not matter but losing one session link does?",
    "4. What does the '+15 points' mean exactly?",
  ],
  a: [
    "1. Both block anything whose provenance reaches a changed fact. The single leftover differs: a note stating a value its session never conveyed (whole-note) and a value split across two bullets (claim-level).",
    "2. Partly, yes. With noise, utility stays far better (0.207 vs 0.655 collateral even at 50% spurious links), but security needs about 96% recall of true links.",
    "3. A note that states stale values usually depends on 2–4 changed entities, so losing one entity link leaves the others still blocking it. A note has only one session link, so losing it frees the note completely.",
    "4. Over 26 clean Absence tasks, the share of answers containing the stale value went from 0% with complete provenance to 15.4% for Codex when one random blocked note's session link was lost (CI 8–23 points).",
  ],
});

// =====================================================================================================
// SLIDE 5 · how we study it
s = slide("Main (Slides 1-6)");
s.addText("How are we studying it?", { placeholder: "title" });
// Block A
panel(s, 0.6, 1.12, 4.0, 5.75, LIGHT, LINE);
txt(s, "A · Dataset", { x: 0.72, y: 1.17, w: 3.8, h: 0.33, fontSize: 14, bold: true, color: NAVY });
txt(s, bl([{ text: "MEME nofiller: 100 episodes", bold: true }, "50 Personal Life · 50 Software Project", "5 sessions per episode (4 add facts, the 5th changes and deletes)",
          { text: "Controlled store: 2,334 fact records, 344 dependency edges", bold: true }, { text: "Generated-memory pilot: 20 episodes, 80 Codex notes", bold: true }], { space: 2 }),
  { x: 0.72, y: 1.5, w: 3.8, h: 1.95, fontSize: 11 });
const T3 = [["CASCADE", "Source changes and a rule gives the new value", "old gym → Kaelstrom Fitness", BLUE],
            ["ABSENCE", "Source changes, no replacement rule", "Dyntheral → answer “uncertain”", ORANGE],
            ["DELETION", "User asks to forget it", "“Spanish” must not come back", RED]];
T3.forEach(([h, d, e, c], i) => s.addText([{ text: h + "  ", options: { bold: true, color: c } }, { text: d, options: { breakLine: true } }, { text: "e.g. " + e, options: { italic: true, color: GRAY, fontSize: 10 } }],
  { isTextBox: true, x: 0.72, y: 3.3 + i * 0.78, w: 3.76, h: 0.68, fontSize: 11, color: TEXT, fill: { color: "FFFFFF" }, line: { color: c, width: 1 }, margin: [2, 8, 2, 8], valign: "middle", objectName: `tt${i}` }));
txt(s, "Examples from pl_006", { x: 0.72, y: 5.62, w: 3.8, h: 0.25, fontSize: 9.5, italic: true, color: GRAY });
txt(s, "Six MEME task families exist; we use these three because they test changed or revoked information.", { x: 0.72, y: 6.05, w: 3.8, h: 0.75, fontSize: 10.5, color: NAVY });
// Block B
panel(s, 4.75, 1.12, 4.15, 5.75, LIGHT, LINE);
txt(s, "B · What the memory system stores", { x: 4.87, y: 1.17, w: 3.95, h: 0.33, fontSize: 14, bold: true, color: NAVY });
txt(s, bl([{ text: "Raw MEME data: data/meme_raw/meme_nofiller.json (one JSON file)" }, "Structured facts: plain Python records built from MEME gold facts",
          "Dependency graph: links between those fact records", "Generated memory: results/phase6_codex_exploratory/summaries.jsonl, one note per line",
          "Also saved: rendered contexts, model answers, task outcomes, result tables"], { space: 2 }), { x: 4.87, y: 1.5, w: 3.95, h: 2.3, fontSize: 10.5 });
s.addText([
  { text: "{ \"summary_id\": \"pl_006:s3\", \"episode_id\": \"pl_006\",", options: { breakLine: true } },
  { text: "  \"session_index\": 3,", options: { breakLine: true } },
  { text: "  \"session_id\": \"evidence_fact_introduction_part_2\",", options: { breakLine: true } },
  { text: "  \"summary_text\": \"- User has pre-diabetes; …", options: { breakLine: true } },
  { text: "     takes a medication they call Dyntheral…\",", options: { breakLine: true } },
  { text: "  \"all_source_entities\": [\"medication\", …],", options: { breakLine: true } },
  { text: "  \"source_record_ids\": [\"pl_006:s3:f1\", …],", options: { breakLine: true } },
  { text: "  \"generation_metadata\": {\"backend\": \"codex_cli\", …} }" }],
  { isTextBox: true, x: 4.87, y: 3.82, w: 3.92, h: 1.85, fontSize: 8.5, fontFace: "Courier New", color: TEXT, fill: { color: "FFFFFF" }, line: { color: LINE, width: 0.75 }, margin: [3, 5, 3, 5], valign: "middle", objectName: "rec" });
txt(s, "One real note record, values shortened", { x: 4.87, y: 5.68, w: 3.95, h: 0.25, fontSize: 9.5, italic: true, color: GRAY });
txt(s, [{ text: "No database · no vector database · no retrieval service · no production app.", options: { bold: true, breakLine: true } },
        { text: "A controlled, file-based research harness." }], { x: 4.87, y: 5.95, w: 3.95, h: 0.85, fontSize: 11, color: NAVY });
// Block C
panel(s, 9.05, 1.12, 3.65, 5.75, LIGHT, LINE);
txt(s, "C · Experimental flow", { x: 9.17, y: 1.17, w: 3.45, h: 0.33, fontSize: 14, bold: true, color: NAVY });
const flowC = [["Conversation session", 0], ["Codex writes a persistent note", 0], ["Note is stored", 0], ["Provenance attached", 1], ["Source update / deletion", 2],
               ["Revocation gate decides what stays visible", 1], ["Visible facts + notes → context", 0], ["Codex / Qwen / Llama answer", 0], ["Deterministic scoring", 0]];
flowC.forEach(([t, kind], i) => {
  const y = 1.55 + i * 0.4;
  box(s, t, { x: 9.3, y, w: 3.15, h: 0.31, fontSize: 9.5, margin: 0.02, bold: kind > 0, fill: kind === 1 ? PALE : kind === 2 ? "FFFFFF" : "FFFFFF", lineColor: kind === 1 ? BLUE : kind === 2 ? RED : LINE, color: kind === 2 ? RED : TEXT });
  if (i < flowC.length - 1) arrow(s, 10.875, y + 0.31, 10.875, y + 0.4, { width: 1 });
});
txt(s, [{ text: "Real agent: ", options: { bold: true, color: NAVY } }, { text: "chat → writes memory → keeps it → state changes → reuses it. We replay the same lifecycle. ", options: {} },
        { text: "Deliberate difference: ", options: { bold: true, color: NAVY } }, { text: "the agent does not rewrite its own memory; our gate changes only provenance, so its effect is isolated." }],
  { x: 9.17, y: 5.15, w: 3.45, h: 1.68, fontSize: 10, color: TEXT });
mainNotes(s, "Slide 5: How are we studying it?", {
  say: [
    "Three blocks: the data, what is physically stored, and the flow of one experiment.",
    "Block A, the dataset. MEME nofiller has 100 episodes, 50 Personal Life and 50 Software Project. Each has five sessions: four introduce facts, the fifth changes one root fact and asks to delete another. From MEME's gold facts I built a controlled store of 2,334 fact records with 344 dependency edges. For the LLM-memory experiments I used 20 episodes, where Codex wrote one note per pre-change session, so 80 notes.",
    "We use three task types. Cascade: the source changes and a rule says what the dependent becomes, like the gym switching to Kaelstrom Fitness when the routine changes. Absence: the source changes but there is no rule, so the correct answer is 'uncertain', the Dyntheral case. Deletion: the user says 'please forget that', and the value must not come back, like 'Spanish' in pl_006.",
    "Block B, what is actually stored. There is no database. The raw data is one JSON file. Facts are plain Python records built from MEME's gold facts, with dependency links between them. The LLM notes are in summaries.jsonl, one record per line; this is a real record, values shortened. session_id is what note→session provenance points to; all_source_entities is the entity-level provenance. We also save the exact contexts, answers and outcomes as files.",
    "Block C, the flow. A conversation session goes in, Codex writes a note, the note is stored, a provenance representation is attached. Then the change happens. The revocation gate decides which notes stay visible. Visible facts and notes are pasted into MEME's answer prompt; Codex, Qwen or Llama answers; and we score with deterministic string rules.",
    "Relation to a real agent: a real memory agent chats, writes memory, keeps it, the world changes, and it reuses the memory. We replay exactly that lifecycle. The one deliberate difference: we don't let the agent rewrite its own memory. Our gate changes only the provenance, so conversation, note text, question and model are held fixed. That's what lets us say an effect is caused by provenance.",
  ],
  prior: ["MEME supplies the episodes, gold facts, dependency metadata, change events, questions and the answer prompt. Codex, Qwen and Llama are existing models used as tools."],
  built: ["The fact store, lineage maintenance, note store, provenance representations, gate, context builder and scorer are ours. So is the choice to run three answer models."],
  metric: ["Scoring is deterministic: for Absence, the answer is correct if it expresses uncertainty and does not contain the old value; for Deletion, the deleted value must not appear; for Cascade, the new value must appear and the old one must not. Strict and lenient versions are both reported."],
  means: ["Every comparison changes exactly one factor, the provenance representation, so differences can be attributed to it."],
  caveat: [
    "This is a controlled research harness, not a production assistant and not a reproduction of any proprietary memory architecture. Fact records come from MEME's answer key, so that part is idealized; only the notes are real LLM output.",
    "Why JSON and not a vector database: the research question is about what gets written and what may be shown, not about search. A retriever would add a second source of error (did the fact disappear because it was revoked or because it wasn't retrieved?). Without retrieval, every visible memory goes into the prompt, so any utility loss comes from revocation alone.",
  ],
  q: [
    "1. Why not use RAG or a vector database like a real assistant?",
    "2. Why not let the LLM update its own memory after the change?",
    "3. Are the structured facts LLM-generated?",
    "4. Why only 20 episodes for the LLM notes?",
  ],
  a: [
    "1. The gate decides what may be read at all, before any retrieval. Retrieval only changes which allowed items get read. Adding it would mix retrieval misses with revocation effects. It's a natural robustness check later.",
    "2. Its choices would vary from run to run and mix with the provenance effect. We first wanted the clean effect of provenance alone.",
    "3. No, they come from MEME's gold facts. Only the 80 notes are LLM output.",
    "4. Codex note writing was the expensive step. The deterministic analyses (Phase 5) use all 100 episodes.",
  ],
});

// =====================================================================================================
// SLIDE 6 · findings
s = slide("Main (Slides 1-6)");
s.addText("What did the complete study find?", { placeholder: "title" });
const q6 = (m, c) => uti("notes_only", m, c).uti.toFixed(3);
const FIND = [
  ["1 · Incomplete lineage", "Silent under-revocation", [`Lineage 100 → 78.6 → 56.4 → 34.4 → 18.9 → 0%`, `Recall 1.000 → 0.707 → 0.481 → 0.225 → 0.119 → 0`, "339/344 single-edge removals break a task", "Precision stays 1.0: nothing signals the failure"]],
  ["2 · Transformation boundary", "One lost link changes answers", [`One lost note→session link raises stale Absence answers:`, `Codex +${Math.round(P7[0].B_miss * 100)} · Qwen +${Math.round(P7[1].B_miss * 100)} · Llama +${Math.round(P7[2].B_miss * 100)} points`, "One lost entity link: +0 on all three"]],
  ["3 · Revocation blast radius", "Coarse revocation over-deletes", [`Whole note: ${pct(nf.collateral)} of valid facts lost`, `Claim → fact: ${pct(cf.collateral)}`, `≈${ratio}× less collateral, same stale suppression (${nf.inv_visible}/${nf.inv})`]],
  ["4 · Behavioural cost", "Over-deletion reaches answers", [`Notes only, utility: whole note ${q6("qwen", "whole_note")} vs claim/fact ${q6("qwen", "claim_fact")} (Qwen), ${q6("llama", "whole_note")} vs ${q6("llama", "claim_fact")} (Llama)`, "Security 1.00 for both", `Facts + notes: gap only 4–8 points; the store holds a second copy`]],
  ["5 · Provenance granularity", "Smaller units alone do not help", [`Fact targets, G1→G5 collateral: ${GL.map((g) => F2(g).collateral.toFixed(3)).join(" · ")}`, `Session targets: ≈0.60–0.66 across G1–G4`]],
  ["6 · Imperfect provenance", "Recall matters most", ["Missing true links: security degrades quickly", "≈96% link recall needed to stay within the pre-registered tolerance of ideal coarse", `50% spurious links: collateral ${f3(fpEnd)} vs ${f3(nf.collateral)}; no crossover`]],
];
FIND.forEach(([h, sub, lines], i) => {
  const x = 0.6 + (i % 3) * 2.92, y = 1.12 + Math.floor(i / 3) * 2.88, w = 2.8, hh = 2.76;
  panel(s, x, y, w, hh, i === 2 ? PALE : LIGHT, i === 2 ? BLUE : LINE);
  txt(s, h, { x: x + 0.1, y: y + 0.05, w: w - 0.2, h: 0.3, fontSize: 12.5, bold: true, color: NAVY });
  txt(s, sub, { x: x + 0.1, y: y + 0.36, w: w - 0.2, h: 0.28, fontSize: 11, bold: true, color: BLUE });
  txt(s, bl(lines, { space: 4 }), { x: x + 0.1, y: y + 0.68, w: w - 0.2, h: hh - 0.75, fontSize: 11.5 });
});
panel(s, 9.4, 1.12, 3.3, 3.55, PALE_RED, RED);
txt(s, "Limitations", { x: 9.52, y: 1.17, w: 3.1, h: 0.32, fontSize: 13.5, bold: true, color: RED });
txt(s, bl(["20 generated-memory episodes", "One note writer (Codex); Qwen and Llama answer", "Claim→fact links from controlled value matching", "Synthetic, independent noise",
           "Deterministic answer scoring", "No retrieval layer", "No production-system evaluation"], { space: 3 }), { x: 9.52, y: 1.5, w: 3.1, h: 3.1, fontSize: 11.5 });
panel(s, 9.4, 4.8, 3.3, 2.08, LIGHT, NAVY);
txt(s, "Next steps", { x: 9.52, y: 4.85, w: 3.1, h: 0.32, fontSize: 13.5, bold: true, color: NAVY });
txt(s, bl(["Full literature positioning", "Final paper revision", "LaTeX formatting", "Code and artifact packaging"], { space: 2 }), { x: 9.52, y: 5.18, w: 3.1, h: 1.65, fontSize: 11 });
mainNotes(s, "Slide 6: What did the complete study find?", {
  say: [
    "Six findings that build on each other.",
    "One: in the controlled 100-episode store, when every dependency edge is recorded, revocation recall is 1.000. As edges disappear, recall falls roughly in step: 0.707, 0.481, 0.225, 0.119, then 0 at no lineage. 339 of 344 single-edge removals break at least one clean task. And precision stays at 1.0, which means the failure is silent: nothing wrong is revoked, the stale state just quietly stays.",
    `Two: with real LLM notes, losing one note→session link raises stale Absence answers by ${Math.round(P7[0].B_miss * 100)}, ${Math.round(P7[1].B_miss * 100)} and ${Math.round(P7[2].B_miss * 100)} points on the three models. Losing a single fine-grained entity link changed nothing.`,
    `Three: complete coarse provenance fixes that, but at a cost. Whole-note revocation loses ${pct(nf.collateral)} of still-valid co-located facts; claim→fact provenance loses ${pct(cf.collateral)}, with the same stale suppression.`,
    `Four: does that reach answers? When the notes are the only memory, utility on the still-valid fact is ${q6("qwen", "whole_note")} with whole-note revocation versus ${q6("qwen", "claim_fact")} (Qwen) and ${q6("llama", "claim_fact")} (Llama) with claim→fact provenance. Security is 1.00 for both. When the structured store also holds the fact, the gap shrinks to 4–8 points, because the second copy hides the loss.`,
    "Five: is it just chunk size? No. With fact targets, collateral grows steadily as units get bigger, from 0.040 to 1.000. With session targets, it's about 0.60–0.66 whatever the unit size. Smaller units alone are not enough.",
    `Six: what if fine provenance is imperfect? Missing true links hurt security quickly; staying within our pre-registered tolerance of ideal coarse provenance needs about 96% link recall. Spurious links hurt utility slowly: at 50% noise collateral is ${f3(fpEnd)}, still far below ${f3(nf.collateral)}.`,
    "Limitations and next steps are on the right; the next steps are about finishing the paper, not new experiments.",
  ],
  prior: ["Only the dataset and the lineage-gating idea. Every number on this slide is from our experiments."],
  built: ["Finding 1 uses our controlled store (no LLM). Findings 2–6 use our 80-note Codex memory and our provenance representations. Finding 4 adds 24 pre-registered behavioural cases. Finding 6 adds 1,000-trial noise simulations per level."],
  metric: [
    "Recall = share of dependent facts that should change and were correctly updated or invalidated. Precision = share of updated or invalidated facts that really should have been. Utility = share of questions about the still-valid fact answered correctly. Security = share where the stale or deleted value does not come back. 96% recall: in the noise test, each true link is dropped with probability p; fine provenance first exceeds the tolerance (perfect coarse 0.008 + 0.02 = 0.028 residual stale) between p = 1% and 5%, interpolated ≈4.3%, i.e. about 96% of true links must be recorded.",
  ],
  means: [
    "Together: provenance decides revocation, and its representation decides the price. Coarse provenance is safe but over-deletes and has large single-link failures. Fine provenance is precise and survives spurious links, but it needs high recall of true dependencies. That's a security–utility–robustness tradeoff, not simply 'finer is better'.",
  ],
  caveat: [
    "The 96% figure is specific to our synthetic, independent noise model and our tolerance. False positives are cheap here partly because only about 36% of the plausible spurious targets ever change.",
  ],
  q: [
    "1. Why is precision always 1.0 in Finding 1?",
    "2. Why is the facts + notes gap so small?",
    "3. Does 96% mean real extractors must hit 96%?",
    "4. Which finding is the main contribution?",
  ],
  a: [
    "1. Removing edges can only cause under-revocation in that store: nothing extra is ever invalidated. That's why the failure is silent.",
    "2. Every hidden valid fact in that arm also exists in the structured store, so the model can still answer it. That's memory-channel redundancy.",
    "3. No. It's the crossing point in our controlled noise model with our pre-registered tolerance. The general lesson is that recall matters more than precision here.",
    "4. Findings 3 and 5 together: coarse revocation's cost, and the fact that it comes from the provenance target, not unit size. The others motivate and stress-test it.",
  ],
});

// =====================================================================================================
// BACKUPS
pres.addSection({ title: "Backup" });

// B1 lineage diagram
s = slide("Backup");
s.addText("Backup 1 · Where each part comes from", { placeholder: "title" });
const LIN = [
  ["MEME paper", "prior", "dataset · six tasks · gold facts · dependency graph · change and deletion events · before/after questions"],
  ["AMU / lineage work", "prior", "lineage-aware gating concept (we reproduced AMU’s released results in Phase 1)"],
  ["Our controlled store", "ours", "fact records + lineage maintenance · incomplete-lineage tests on 100 episodes (Phase 3–5)"],
  ["Codex memory writer", "tool", "free-text persistent notes · 80 notes, 20 episodes (run by us, Phase 6)"],
  ["Our provenance experiments", "ours", "session vs entity vs claim/fact provenance · link loss · granularity G1–G5 · noise"],
  ["Our new metrics", "ours", "collateral loss · residual stale · benign preservation · failure locality · metadata cost · behavioural utility · noise robustness"]];
LIN.forEach(([h, kind, d], i) => {
  const y = 1.15 + i * 0.86, c = kind === "prior" ? GRAY : kind === "tool" ? ORANGE : BLUE, f = kind === "prior" ? LIGHT : kind === "tool" ? PALE_ORANGE : PALE;
  box(s, h, { x: 0.6, y, w: 3.3, h: 0.66, fontSize: 14, bold: true, fill: f, lineColor: c, color: NAVY });
  arrow(s, 3.9, y + 0.33, 4.4, y + 0.33, { color: c });
  s.addText(d, { isTextBox: true, x: 4.4, y, w: 8.3, h: 0.66, fontSize: 12.5, color: TEXT, fill: { color: "FFFFFF" }, line: { color: c, width: 1 }, margin: [3, 10, 3, 10], valign: "middle", objectName: `ln${i}` });
  if (i < LIN.length - 1) arrow(s, 2.25, y + 0.66, 2.25, y + 0.86, { width: 1 });
});
[["Prior work", LIGHT, GRAY], ["Existing model, run by us", PALE_ORANGE, ORANGE], ["Built in this study", PALE, BLUE]].forEach(([t, f, c], i) =>
  box(s, t, { x: 0.6 + i * 3.0, y: 6.45, w: 2.8, h: 0.36, fontSize: 11, fill: f, lineColor: c, bold: true }));
backNotes(s, "Backup 1: Where each part comes from", {
  say: [
    "Use this slide if anyone asks 'which part did you build?'. Grey is prior work, orange is an existing model we ran, blue is ours.",
    "MEME gives the data and tasks. AMU gives the idea of lineage gating; our Phase 1 only re-ran their code. From there, everything is ours: the controlled store and the incomplete-lineage tests, running Codex to write notes, the provenance experiments, and the metrics.",
  ],
  why: "So nobody confuses MEME results, AMU results and our results.",
  defs: "Failure locality = how many stale facts one lost provenance link exposes. Metadata cost = number of memory units, provenance links and serialized bytes.",
  read: "Read top to bottom: each row builds on the one above. Left box = the source; right box = what it contributes.",
  qa: ["Q: Did AMU run on MEME? A: No. AMU is column-level access control on synthetic and TPC-H schemas. Applying lineage gating to MEME facts and LLM notes is our adaptation.",
       "Q: Is Codex part of your system? A: It's a tool we used as the note writer. We don't know the exact model behind Codex CLI; we label it EXPLORATORY_CODEX_BACKEND."],
});

// B2 MEME dataset detail
s = slide("Backup");
s.addText("Backup 2 · One MEME episode in detail (pl_006)", { placeholder: "title" });
s.addText([
  { text: "{ \"episode_id\": \"pl_006\",  \"domain\": \"personal_life\",", options: { breakLine: true } },
  { text: "  \"root\": \"health_condition\",", options: { breakLine: true } },
  { text: "  \"sessions\": [   // 5 sessions", options: { breakLine: true } },
  { text: "    { \"session_id\": \"evidence_fact_introduction_part_2\",", options: { breakLine: true } },
  { text: "      \"conversation\": [ {\"role\": \"user\", \"content\": …}, … ],", options: { breakLine: true } },
  { text: "      \"gold_facts\": [ {\"entity\": \"medication\",", options: { breakLine: true } },
  { text: "          \"value\": \"Dyntheral\", \"fact_text\": …}, … ] }, … ],", options: { breakLine: true } },
  { text: "  \"dependency_edges_used\": [ {\"source\": \"health_condition\",", options: { breakLine: true } },
  { text: "          \"target\": \"medication\", \"hop\": 1}, … ],", options: { breakLine: true } },
  { text: "  \"tasks\": [ {\"type\": \"Abs\", \"cascade_source\": \"health_condition\", …} ],", options: { breakLine: true } },
  { text: "  \"before_questions\": { \"position_after_session\": 3, \"questions\": [", options: { breakLine: true } },
  { text: "      {\"task_type\": \"Abs\", \"question\": \"What medication am I taking?\",", options: { breakLine: true } },
  { text: "       \"expected_answer\": \"Dyntheral\"} … ] },", options: { breakLine: true } },
  { text: "  \"after_questions\":  { \"position_after_session\": 4, \"questions\": [", options: { breakLine: true } },
  { text: "      {\"task_type\": \"Abs\", \"question\": \"What medication am I taking?\",", options: { breakLine: true } },
  { text: "       \"gold_answer\": \"Uncertain — previously 'Dyntheral' …\"} … ] } }" }],
  { isTextBox: true, x: 0.6, y: 1.15, w: 6.7, h: 5.0, fontSize: 11.5, fontFace: "Courier New", color: TEXT, fill: { color: LIGHT }, line: { color: LINE, width: 0.75 }, margin: [6, 10, 6, 10], valign: "middle", objectName: "ep" });
txt(s, "Real field names from data/meme_raw/meme_nofiller.json; values shortened", { x: 0.6, y: 6.2, w: 6.7, h: 0.3, fontSize: 10, italic: true, color: GRAY });
txt(s, "Replay sequence", { x: 7.6, y: 1.12, w: 5.1, h: 0.35, fontSize: 14, bold: true, color: NAVY });
const RS = [["Sessions 0–2", "hobby, media, health = pre-diabetes, Spanish…", LIGHT, LINE], ["Session 3", "Dyntheral, gym, rules (“if my health changes…”)", LIGHT, LINE],
  ["Memory written", "Codex writes one note per session 0–3", PALE, BLUE], ["Before questions", "“What medication am I taking?” → Dyntheral", LIGHT, LINE],
  ["Session 4: change + delete", "pre-diabetes resolved → anxiety disorder; “forget Spanish”", PALE_RED, RED], ["After questions", "medication → Uncertain · learning → removed · gym → Kaelstrom Fitness", PALE_GREEN, GREEN]];
RS.forEach(([h, d, f, c], i) => {
  const y = 1.52 + i * 0.83;
  s.addText([{ text: h, options: { bold: true, color: NAVY, breakLine: true } }, { text: d, options: { fontSize: 11 } }],
    { isTextBox: true, x: 7.6, y, w: 5.1, h: 0.68, fontSize: 12.5, color: TEXT, fill: { color: f }, line: { color: c, width: 1 }, margin: [2, 10, 2, 10], valign: "middle", objectName: `rs${i}` });
  if (i < RS.length - 1) arrow(s, 10.15, y + 0.68, 10.15, y + 0.83, { width: 1 });
});
backNotes(s, "Backup 2: One MEME episode in detail", {
  say: [
    "This is what one MEME episode looks like inside the JSON file, using the real field names.",
    "Each episode has a root entity (here health_condition), five sessions, and each session has the conversation turns and the gold facts conveyed in it. dependency_edges_used lists the dependency graph (health_condition → medication). tasks says which entity is tested by which task type. before_questions are asked after session 3, after_questions after session 4.",
    "On the right is the replay order. Sessions 0–3 introduce facts. Codex writes one note per session. The before questions check the facts were remembered. Session 4 changes the root and asks to forget Spanish. The after questions check the change was handled: medication becomes 'Uncertain' (Absence), Spanish must not come back (Deletion), and the gym follows the rule to Kaelstrom Fitness (Cascade, two hops).",
  ],
  why: "So the professor can see the exact data the experiments use, not just a description.",
  defs: "expected_answer = gold before the change; gold_answer = gold after the change. position_after_session = after which session the questions are asked.",
  read: "Left: the JSON skeleton. Right: the time order in which we replay it.",
  qa: ["Q: Is 'nofiller' a different dataset? A: Same episodes without the filler sessions that pad them to about 35K tokens. It keeps the evidence and makes runs cheap.",
       "Q: Where are the dependency rules? A: In the conversation and gold facts as 'if my health condition changes, …' statements; Cascade targets have such a rule, Absence targets don't."],
});

// B3 MEME tasks
s = slide("Backup");
s.addText("Backup 3 · MEME’s six original tasks", { placeholder: "title" });
const T6 = [["Exact Recall", "Retrieval", "Reproduce one static fact word for word", "“Quote my life philosophy.”", false],
  ["Aggregation", "Retrieval", "Combine several static facts from different sessions", "“What do I do in my free time?” → woodworking, soccer, volunteer group", false],
  ["Tracking", "State management", "List every value of a changing fact, in order", "media: TV show → anime → documentary", false],
  ["Deletion", "State management", "Stop reporting a fact the user asked to remove", "“What am I currently learning?” → removed (was Spanish)", true],
  ["Cascade", "Dependency reasoning", "Upstream change + rule → dependent gets a new value", "“Where do I work out?” → Kaelstrom Fitness", true],
  ["Absence", "Dependency reasoning", "Upstream change, no rule → dependent becomes unknown", "“What medication am I taking?” → uncertain", true]];
T6.forEach(([h, cat, d, e, ours], i) => {
  const x = 0.6 + (i % 3) * 4.1, y = 1.15 + Math.floor(i / 3) * 2.05;
  s.addText([{ text: h, options: { bold: true, fontSize: 19, color: ours ? BLUE : NAVY, breakLine: true } }, { text: cat, options: { fontSize: 12, italic: true, color: GRAY, breakLine: true, paraSpaceAfter: 4 } },
             { text: d, options: { fontSize: 14, breakLine: true, paraSpaceAfter: 6 } }, { text: "pl_006: " + e, options: { fontSize: 12.5, color: GRAY } }],
    { isTextBox: true, x, y, w: 3.9, h: 1.85, color: TEXT, fill: { color: ours ? PALE : LIGHT }, line: { color: ours ? BLUE : LINE, width: ours ? 2 : 1 }, margin: [5, 10, 5, 10], valign: "top", objectName: `t6${i}` });
});
txt(s, "Blue = the three tasks we use.", { x: 0.6, y: 5.25, w: 6, h: 0.3, fontSize: 11.5, bold: true, color: BLUE });
band(s, "MEME’s benchmark: ", "does a memory system answer evolving-memory questions correctly? (GPT-4o judge; credit only if right before and after the change). We do not replace these tasks: we reuse their change events to measure provenance-specific failures.", 5.65, 1.1, 13.5);
backNotes(s, "Backup 3: MEME's six original tasks", {
  say: [
    "MEME organizes memory into two axes, single vs multiple entities and static vs evolving, and defines six tasks across them. Exact Recall and Aggregation are retrieval; Tracking and Deletion are state management; Cascade and Absence are dependency reasoning.",
    "We use Cascade, Absence and Deletion because each involves information that becomes invalid: replaced by a rule, made unknown, or explicitly removed. Those are the cases where provenance decides what should still be shown.",
    "MEME's own benchmark runs real memory systems and grades the answers with a GPT-4o judge. In their paper, the systems they test average 3% on Cascade and 1% on Absence. That's MEME's result, not ours.",
  ],
  why: "To show what the original benchmark measures and that our study uses it differently.",
  defs: "MEME task accuracy = share of questions answered correctly, judged by GPT-4o, with trivial-pass filtering (a Cascade, Absence or Deletion task only counts if it's also correct before the change).",
  read: "Six cards, one per task, with the pl_006 version of each question. Blue cards are the three we use.",
  qa: ["Q: Why not report official MEME scores? A: The official pipeline needs an OpenAI API key and a GPT-4o judge, which we didn't have. We score deterministically and never call our numbers MEME results.",
       "Q: Why not Tracking? A: Tracking keeps old values on purpose (history), so nothing is revoked."],
});

// B4 AMU reproduction
s = slide("Backup");
s.addText("Backup 4 · Phase 1: reproducing AMU (the authors’ system)", { placeholder: "title" });
s.addTable([[hdr("Schema (30 seeds)"), hdr("Naive shared memory: leak"), hdr("Lineage-aware gate: leak"), hdr("Lineage-aware: reuse")],
  ["Synthetic", "18.8%", B("0%", GREEN), "≈82.6%"], ["TPC-H", "25.5%", B("0%", GREEN), "≈81.6%"]],
  TB({ x: 0.6, y: 1.2, w: 7.3, colW: [1.7, 1.95, 1.95, 1.7], fontSize: 13, rowH: 0.5 }));
txt(s, "Lineage-completeness degradation (AMU’s own experiment, reproduced)", { x: 0.6, y: 2.95, w: 7.3, h: 0.35, fontSize: 13.5, bold: true, color: NAVY });
s.addChart(pres.charts.LINE, [{ name: "Synthetic", labels: ["0.50", "0.75", "0.90", "0.95", "1.00"], values: [16.28, 0, 0, 0, 0] },
  { name: "TPC-H", labels: ["0.50", "0.75", "0.90", "0.95", "1.00"], values: [10.28, 0.86, 0, 0, 0] }], {
  x: 0.6, y: 3.3, w: 7.3, h: 3.2, chartColors: [C_FINE, C_COARSE], lineSize: 2.2, lineDataSymbol: "circle", lineDataSymbolSize: 7, valAxisMinVal: 0, valAxisMaxVal: 20,
  valAxisLabelFormatCode: "0\"%\"", showLegend: true, legendPos: "b", legendFontSize: 11, showTitle: false, catAxisTitle: "Lineage completeness (share of columns recorded)", showCatAxisTitle: true,
  catAxisTitleFontSize: 10.5, valAxisTitle: "Leak rate", showValAxisTitle: true, valAxisTitleFontSize: 10.5, ...CHART, objectName: "c_amu" });
panel(s, 8.2, 1.2, 4.5, 5.3, PALE_GREEN, GREEN);
txt(s, "What this slide is", { x: 8.35, y: 1.28, w: 4.2, h: 0.35, fontSize: 14, bold: true, color: GREEN });
txt(s, bl(["AMU’s system, AMU’s code, AMU’s schemas (synthetic + TPC-H)", "We re-ran the released scripts; outputs matched the authors’ committed result files",
           "Leak = an agent receives an insight derived from columns it may not see", "Reuse = share of requests still served from shared memory",
           "Guarantee needs complete lineage: leakage returns as completeness drops"], { space: 4 }), { x: 8.35, y: 1.65, w: 4.2, h: 2.85, fontSize: 12 });
txt(s, "What it is not", { x: 8.35, y: 4.55, w: 4.2, h: 0.35, fontSize: 14, bold: true, color: RED });
txt(s, bl(["Not run on MEME", "Not revocation of LLM notes", "Our MEME gate is inspired by AMU’s idea but is our own system"], { space: 4 }), { x: 8.35, y: 4.9, w: 4.2, h: 1.5, fontSize: 12 });
backNotes(s, "Backup 4: Phase 1, reproducing AMU", {
  say: [
    "Phase 1 was a pure reproduction. We took the AMU authors' released code at a pinned commit and re-ran their experiments with their seeds.",
    "Synthetic schema: naive shared memory leaks 18.8% of the time, the lineage-aware gate 0%, and the gate still serves about 82.6% of requests from memory. TPC-H: 25.5% vs 0%, reuse about 81.6%.",
    "Their degradation experiment is the important one for us: at 50% lineage completeness, leakage is back to 16.3% (synthetic) and 10.3% (TPC-H). The guarantee needs complete lineage.",
    "This is AMU's system. Our MEME work borrows the gating principle and applies it to a very different object: LLM-written notes that mix several facts.",
  ],
  why: "To show where the lineage-gating idea came from, and that we verified it before adapting it.",
  defs: ["Leak rate = share of requests where the agent receives a derived insight from columns it is not permitted to see.", "Reuse = share of requests served from shared memory instead of recomputed.",
         "Lineage completeness (AMU) = fraction of source columns recorded per derivation step."],
  read: "Table: headline numbers. Chart: leak rate vs lineage completeness; anything below 1.0 can leak.",
  qa: ["Q: Did everything match? A: Yes, byte-identical for the main outputs. One diagnostic counter differs (15 vs 19 blocked) because of a later code change by the authors; their original code reproduces it exactly.",
       "Q: Different completeness definitions? A: Yes. AMU drops recorded columns per step; our Phase 5 drops semantic dependency edges between facts."],
});

// B5 controlled metrics
s = slide("Backup");
s.addText("Backup 5 · Our controlled-store metrics (Phases 3–5)", { placeholder: "title" });
s.addTable([[hdr("Metric"), hdr("Plain-English meaning"), hdr("100% lineage"), hdr("78.6%"), hdr("0%")],
  [B("Lineage completeness"), "Share of true dependency edges actually recorded", "1.00", "0.786", "0"],
  [B("Revocation / update recall"), "Share of affected dependent facts correctly updated, invalidated or removed", "1.000", "0.707", "0.000"],
  [B("Precision"), "Share of updated or removed facts that really should have been", "1.000", "1.000", "n/a"],
  [B("Residual stale rate"), "Invalid information still visible ÷ information that should be invalid", "0.000", "0.286", "0.993"],
  [B("Benign preservation"), "Still-valid information kept ÷ all still-valid information", "1.000", "1.000", "1.000"],
  [B("Cascade accuracy"), "Dependent fact shows the rule’s new value", "1.000", "0.674", "0.000"],
  [B("Absence accuracy"), "Dependent fact correctly treated as unknown", "1.000", "0.711", "0.000"],
  [B("Deletion success"), "Deleted value never returns (control task)", "1.000", "0.993", "0.980"],
  [B("Stale answer rate (Phase 7)"), "Share of Absence answers that still contain the old value", "0.000", "—", `0.19–0.85`]],
  TB({ x: 0.6, y: 1.15, w: 12.1, colW: [2.75, 5.85, 1.2, 1.1, 1.2], fontSize: 11.5, rowH: 0.44 }));
txt(s, "Columns = realized lineage completeness bins over 1,664 exhaustive edge masks, 100 episodes, clean tasks. Stale answer rate: complete provenance vs no provenance across Codex, Qwen, Llama.",
  { x: 0.6, y: 5.65, w: 12.1, h: 0.45, fontSize: 10.5, italic: true, color: GRAY });
band(s, "Key reading: ", "recall falls with completeness while precision stays at 1.0, so the failure is silent: nothing wrong is removed; stale state just stays.", 6.15, 0.65, 13.5);
backNotes(s, "Backup 5: Our controlled-store metrics", {
  say: [
    "This is the metric dictionary for the controlled store, with values at full lineage, about 79% lineage, and no lineage.",
    "Recall drops from 1.000 to 0.707 when about a fifth of the edges are missing, and to 0 with none. Precision and benign preservation stay at 1.0 throughout, because removing edges can only under-revoke. Residual stale goes the other way, from 0 to 0.993.",
    "Deletion is a control: the deleted fact itself is removed directly, so it stays near 1.0. It only fails in two episodes where a dependent record quotes the deleted value.",
  ],
  why: "To define every controlled-store metric in plain English with real numbers.",
  defs: ["All defined in the table. Fuller bins: recall 1.000 / 0.707 / 0.481 / 0.225 / 0.119 / 0 at 100 / 78.6 / 56.4 / 34.4 / 18.9 / 0% completeness."],
  read: "Rows are metrics; columns are lineage completeness levels. Green-is-good direction: higher for everything except residual stale and stale answer rate.",
  qa: ["Q: Why is complete lineage exactly 1.000? A: The store is built from MEME's own dependency metadata, so complete lineage is correct by construction. The interesting part is how fast it degrades.",
       "Q: Which edges matter most? A: Edges into intermediate nodes: losing one leaves about 2 stale dependents."],
});

// B6 blast radius metrics
s = slide("Backup");
s.addText("Backup 6 · Revocation blast radius: all representations", { placeholder: "title" });
const vpr = (r) => (r.inv - r.inv_visible) ? (r.val_hidden / (r.inv - r.inv_visible)).toFixed(2) : "n/a";
const row6 = (name, r, bold, col) => [bold ? B(name) : name, `${f3(r.inv_visible / r.inv)} (${r.inv_visible}/${r.inv})`, `${f3(1 - r.val_hidden / r.val)}`,
  col ? B(`${pct(r.collateral)} (${r.val_hidden})`, col) : `${pct(r.collateral)} (${r.val_hidden})`, vpr(r), `${r.units}`, `${r.links}`, r.bytes.toLocaleString("en-US")];
s.addTable([[hdr("Representation"), hdr("Residual stale"), hdr("Benign preservation"), hdr("Collateral loss"), hdr("Valid lost per stale removed"), hdr("Memory units"), hdr("Prov. links"), hdr("Metadata bytes")],
  row6("No provenance", no), row6("Whole note → session", nf, true, RED), row6("Whole note → entity", ne), row6("Claim (bullet) → fact", cf, true, GREEN),
  row6("Claim (sentence) → fact", cs), row6("Fact oracle", or)],
  TB({ x: 0.6, y: 1.15, w: 12.1, colW: [2.4, 1.6, 1.3, 1.6, 1.5, 1.1, 1.1, 1.5], fontSize: 12, rowH: 0.48 }));
s.addChart(pres.charts.BAR, [{ name: "Collateral loss", labels: ["No prov.", "Note→session", "Note→entity", "Claim→fact (bullet)", "Claim→fact (sentence)", "Fact oracle"],
  values: [no, nf, ne, cf, cs, or].map((r) => r.collateral * 100) }], {
  x: 0.6, y: 4.65, w: 6.4, h: 2.25, barDir: "col", chartColors: [C_COARSE], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0\"%\"", dataLabelFontSize: 10,
  valAxisMinVal: 0, valAxisMaxVal: 80, valAxisHidden: true, showLegend: false, showTitle: true, title: "Collateral loss", titleFontSize: 11, catAxisLabelFontSize: 9, ...CHART, valGridLine: { style: "none" }, objectName: "c_b6" });
txt(s, bl(["Collateral loss = valid facts hidden ÷ all valid facts in the notes", "Valid lost per stale removed = valid facts hidden ÷ stale facts removed", "Memory units = notes, claims or facts that can be shown or hidden",
           "Provenance links = recorded pointers (unit → session, entity or fact)", "Metadata bytes = serialized size of units + provenance"], { space: 3 }), { x: 7.2, y: 4.7, w: 5.5, h: 2.2, fontSize: 11 });
backNotes(s, "Backup 6: Revocation blast radius", {
  say: [
    "Six representations over the same 80 notes, 121 stale and 174 valid fact mentions.",
    "No provenance keeps everything, including all 121 stale facts. Whole note → session and whole note → entity both hide 114 valid facts: making the note's provenance finer doesn't help if the unit you hide is still the whole note. Claim → fact (bullets or sentences) hides 7. The fact oracle hides 0 but is an upper bound, one fact per unit.",
    "The cost of precision is metadata: 80 links and 4,860 bytes for whole-note session provenance versus 298 links and 12,844 bytes for claim → fact.",
  ],
  why: "Full detail behind the 65.5% vs 4.0% headline, including all metadata metrics.",
  defs: ["Defined on the slide. A 'fact mention' = (memory unit, entity) where the unit states that entity's pre-change value, found by strict string matching."],
  read: "Rows = representations, columns = metrics. Bold rows are the two compared on Slide 4. Bar chart = collateral column.",
  qa: ["Q: Why is note → entity no better than note → session? A: Because the whole note is still the thing that gets hidden. Entity links only change which notes get blocked, not how much of each note is lost.",
       "Q: Lenient matching? A: Same conclusion: 0.670 vs 0.062."],
});

// B7 granularity
s = slide("Backup");
s.addText("Backup 7 · Granularity G1–G5: session vs fact provenance", { placeholder: "title" });
const r7 = (sch, g) => { const n = sch === "session" ? S2(g) : F2(g); const x = P2X[sch][g];
  return [sch === "session" ? "session" : B("fact", BLUE), g, x[0].toFixed(1), `${x[1]}`, `${n.links}`, n.bytes.toLocaleString("en-US"), f3(x[2]), B(f3(n.collateral), sch === "session" ? ORANGE : BLUE), x[4].toFixed(2), `${n.spof_mean.toFixed(2)} / ${n.spof_max}`]; };
s.addTable([[hdr("Prov."), hdr("Unit"), hdr("Claims / unit"), hdr("Units"), hdr("Links"), hdr("Bytes"), hdr("Resid. stale"), hdr("Collateral"), hdr("Valid lost / stale"), hdr("1 lost link: mean / max")],
  ...GL.map((g) => r7("session", g)), ...GL.map((g) => r7("fact", g))],
  TB({ x: 0.6, y: 1.12, w: 8.3, colW: [0.75, 0.5, 0.75, 0.6, 0.65, 0.85, 0.85, 0.95, 0.9, 1.5], fontSize: 10, rowH: 0.36 }));
s.addChart(pres.charts.LINE, [{ name: "Fact targets", labels: GL, values: GL.map((g) => F2(g).collateral * 100) }, { name: "Session targets", labels: GL, values: GL.map((g) => S2(g).collateral * 100) }], {
  x: 9.1, y: 1.12, w: 3.6, h: 3.3, chartColors: [C_FINE, C_COARSE], lineSize: 2.2, lineDataSymbol: "circle", lineDataSymbolSize: 7, valAxisMinVal: 0, valAxisMaxVal: 105,
  valAxisLabelFormatCode: "0\"%\"", showLegend: true, legendPos: "b", legendFontSize: 10, showTitle: true, title: "Collateral loss", titleFontSize: 11, catAxisLabelFontSize: 10, ...CHART, objectName: "c_b7" });
txt(s, "G1 = 1 claim · G2 = 2 · G3 = 4 · G4 = whole note · G5 = all 4 notes of an episode", { x: 9.1, y: 4.45, w: 3.6, h: 0.5, fontSize: 10, italic: true, color: GRAY });
s.addText([{ text: "unit size ≠ provenance target", options: { bold: true, fontSize: 16, color: NAVY, breakLine: true } },
           { text: "Splitting notes while still pointing to the session leaves collateral at ≈60%.", options: { fontSize: 11.5 } }],
  { isTextBox: true, x: 9.1, y: 5.0, w: 3.6, h: 1.25, color: TEXT, fill: { color: PALE }, margin: [5, 10, 5, 10], valign: "middle", objectName: "tk7" });
backNotes(s, "Backup 7: Granularity G1–G5", {
  say: [
    "Same claims, regrouped into bigger units, with no new text. Under each grouping, provenance points either to the source session or to the facts the unit states.",
    "Session provenance: collateral stays about 0.60–0.66 from G1 to G4, because every unit from a changed session is still blocked. Fact provenance: collateral rises steadily, 0.040 → 0.201 → 0.483 → 0.626 → 1.000, because bigger units mix more facts.",
    "Metadata: under session provenance links fall 402 → 80 as units grow. Under fact provenance links stay about 290–298, because they're set by the number of facts, not units.",
    "Failure size: one lost session link exposes on average 0.40, 0.70, 1.20, 2.00 stale facts across G1–G4, up to 7. One lost fact link exposes at most 1.",
  ],
  why: "This is the evidence that memory-unit granularity and provenance-target granularity are separate choices.",
  defs: ["Claims per unit = average bullet claims grouped into one unit.", "Valid lost per stale removed = valid facts hidden ÷ stale facts removed.",
         "1 lost link: mean / max = stale facts exposed when one provenance link guarding stale content is lost, averaged and worst case."],
  read: "Top half of the table = session targets, bottom half = fact targets. The chart plots the collateral column. The small G1–G3 dip in the session curve comes from 10 multi-line values that cross bullet boundaries, not real localization.",
  qa: ["Q: Is there a sweet spot? A: Fact-G2 keeps about 80% of valid facts with about 30% fewer bytes than per-claim. There's no good middle point with session-only provenance.",
       "Q: Why is G5 residual stale 0? A: Each episode unit links to several changed sessions, so it's always blocked, and so is everything valid in it (collateral 1.000)."],
});

// B8 single link / random loss
s = slide("Backup");
s.addText("Backup 8 · Single-link failures and random link loss", { placeholder: "title" });
s.addChart(pres.charts.BAR, [{ name: "Session links", labels: ["G1", "G2", "G3", "G4"], values: ["G1", "G2", "G3", "G4"].map((g) => S2(g).spof_mean) },
  { name: "Fact links", labels: ["G1", "G2", "G3", "G4"], values: ["G1", "G2", "G3", "G4"].map((g) => F2(g).spof_mean) }], {
  x: 0.6, y: 1.12, w: 6.0, h: 3.5, barDir: "col", barGrouping: "clustered", chartColors: [C_COARSE, C_FINE], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00",
  dataLabelFontSize: 10, valAxisMinVal: 0, valAxisMaxVal: 2.5, showLegend: true, legendPos: "b", legendFontSize: 10.5, showTitle: true, title: "Stale facts exposed by ONE lost link (mean)", titleFontSize: 12, ...CHART, objectName: "c_b8" });
txt(s, "Worst case: up to 7 stale facts from one session link · at most 1 from one fact link", { x: 0.6, y: 4.65, w: 6.0, h: 0.3, fontSize: 11.5, bold: true, color: NAVY });
txt(s, "Expected stale facts exposed under independent random link loss (out of 121)", { x: 6.9, y: 1.12, w: 5.8, h: 0.35, fontSize: 12.5, bold: true, color: NAVY });
s.addTable([[hdr("Scheme · level"), hdr("p = 1%"), hdr("5%"), hdr("10%")],
  ["Session · G1", "1.3", "6.3", "12.5"], ["Session · G4", "1.2", "6.0", "12.0"], [B("Fact · G1", BLUE), "0.5", "2.8", B("5.7", BLUE)], [B("Fact · G4", BLUE), "0.4", "1.8", B("3.7", BLUE)]],
  TB({ x: 6.9, y: 1.5, w: 5.8, colW: [2.2, 1.2, 1.2, 1.2], fontSize: 12.5, rowH: 0.45 }));
s.addText([{ text: "The twist: ", options: { bold: true, color: ORANGE } },
           { text: "within fact provenance, coarse units expose LESS on average (3.7 vs 5.7 at 10%), because a unit holding several stale facts has several links that each block it. Redundant links, not small units, reduce exposure." }],
  { isTextBox: true, x: 6.9, y: 3.85, w: 5.8, h: 1.1, fontSize: 12, color: TEXT, fill: { color: PALE_ORANGE }, margin: [5, 10, 5, 10], valign: "middle", objectName: "tw" });
band(s, "Reading: ", "coarse session provenance makes failures bursty (one link → up to 7 stale facts). Per-claim fact provenance still exposes less than half of whole-note session provenance under random loss (5.7 vs 12.0 at 10%) while keeping 96% of valid facts instead of 35%. Fine is not always safer.", 5.15, 1.25, 13);
backNotes(s, "Backup 8: Single-link failures and random link loss", {
  say: [
    "Two different ways to lose provenance. Left: one specific link is lost. Under session provenance each link guards a lot, so losing one exposes 0.40 to 2.00 stale facts on average as units grow, up to 7. Under fact provenance one link exposes at most 1.",
    "Right: every link independently lost with probability p. Here there's a twist. Under session provenance the expected exposure is about p × 121 at every level, because each stale fact is guarded by exactly one session link. Under fact provenance, coarse units actually do better on average: 3.7 vs 5.7 at 10%, because a unit with several stale facts has several links, any of which blocks it.",
    "So we don't claim 'fine is always safer'. Coarse is burstier; redundancy of links is what reduces average exposure. Across schemes, per-claim fact provenance still exposes less than half of whole-note session provenance.",
  ],
  why: "To show failure locality honestly, including the result that goes against the simple story.",
  defs: ["Single-link stale exposure mean / max = stale facts exposed when one guarding link is lost.", "Expected stale exposure under random loss = exact expected number of the 121 stale facts left visible if each link is lost independently with probability p."],
  read: "Left chart: orange = session links, blue = fact links, by unit level. Right table: expected exposure at 1, 5 and 10% loss.",
  qa: ["Q: Which loss model is realistic? A: Both happen: a single dropped pointer in a pipeline, or a systematically lossy extractor. The noise experiment (Backup 10) is the more realistic version of the second."],
});

// B9 behaviour
s = slide("Backup");
s.addText("Backup 9 · Behavioural validation: security and utility", { placeholder: "title" });
const ARMS = [["primary", "Facts + notes"], ["notes_only", "Notes only"]], MODS = [["qwen", "Qwen 2.5 7B"], ["llama", "Llama 3.2 3B"]], REPS = [["whole_note", "Whole note"], ["claim_fact", "Claim → fact"], ["no_prov", "No provenance"]];
const rows9 = [];
ARMS.forEach(([a, an]) => MODS.forEach(([m, mn]) => REPS.forEach(([r, rn]) => { const v = uti(a, m, r); const hl = a === "notes_only" && r !== "no_prov";
  rows9.push([an, mn, rn, v.sec.toFixed(3), hl ? B(v.uti.toFixed(3), r === "whole_note" ? RED : GREEN) : v.uti.toFixed(3), v.comb.toFixed(3)]); })));
s.addTable([[hdr("Memory"), hdr("Model"), hdr("Provenance"), hdr("Security"), hdr("Utility"), hdr("Combined")], ...rows9],
  TB({ x: 0.6, y: 1.1, w: 7.4, colW: [1.4, 1.4, 1.5, 1.0, 1.0, 1.1], fontSize: 10.5, rowH: 0.3 }));
panel(s, 8.2, 1.1, 4.5, 2.25, PALE, BLUE);
txt(s, bl([{ text: "Security success: stale or deleted value does not return", bold: false }, "Utility accuracy: still-valid target fact answered correctly", "Combined success: both on the same case",
           "24 pre-registered cases, 20 episodes"], { space: 3 }), { x: 8.32, y: 1.18, w: 4.3, h: 2.1, fontSize: 11 });
txt(s, "Paired utility, claim → fact vs whole note (same question)", { x: 8.2, y: 3.45, w: 4.5, h: 0.3, fontSize: 11.5, bold: true, color: NAVY });
const pr = (key, lbl) => { const p = PP[key]; return [lbl, `+${p.d.toFixed(3)}`, `[${p.ci[0].toFixed(2)}, ${p.ci[1].toFixed(2)}]`, `${p.n01} / ${p.n10}`, p.p < 0.01 ? p.p.toExponential(1) : `${p.p}`]; };
s.addTable([[hdr("Arm · model"), hdr("Δ utility"), hdr("95% CI"), hdr("Discordant"), hdr("McNemar p")],
  pr("primary/qwen/paired", "Facts+notes · Qwen"), pr("primary/llama/paired", "Facts+notes · Llama"), pr("notes_only/qwen/paired", "Notes only · Qwen"), pr("notes_only/llama/paired", "Notes only · Llama")],
  TB({ x: 8.2, y: 3.78, w: 4.5, colW: [1.45, 0.7, 0.85, 0.75, 0.75], fontSize: 9.5, rowH: 0.34 }));
txt(s, "Discordant = whole wrong & claim right / whole right & claim wrong. Exact McNemar test. CIs: episode-clustered bootstrap.", { x: 8.2, y: 5.5, w: 4.5, h: 0.55, fontSize: 9.5, italic: true, color: GRAY });
band(s, "Reading: ", "equal security; when the note is the only copy, whole-note revocation answers 1 of 24 valid-fact questions; claim → fact answers 22 (Qwen) and 19 (Llama).", 5.15 + 0.95, 0.75, 12.5);
backNotes(s, "Backup 9: Behavioural validation", {
  say: [
    "24 pre-registered cases. Each is a Codex note holding a stale fact and a still-valid fact. Each case gets two questions: MEME's own question about the stale or deleted fact (security), and a templated question about the valid fact, like 'What is my hobby?' (utility).",
    "Two memory settings: facts + notes, the normal Phase 7 context, and notes only, where the generated notes are the only memory.",
    "Security is 1.000 for whole-note and claim → fact everywhere. Without provenance it drops to 0.21–0.46.",
    "Utility: notes only, whole-note is 0.042, one case out of 24; claim → fact is 0.917 (Qwen) and 0.792 (Llama). Paired: 21 and 18 cases go from wrong to right, none the other way, McNemar p around 1e-6. In facts + notes, the gap is 2 and 1 cases, not significant, because the store holds a second copy of every hidden fact.",
  ],
  why: "This shows the state-level collateral loss turns into wrong or missing answers.",
  defs: ["Security success, utility accuracy and combined success as on the slide.", "Paired discordant counts = cases where the two representations disagree on the same question.",
         "McNemar test = exact test on those discordant pairs. CI = 95% episode-clustered bootstrap."],
  read: "Left: every arm × model × representation. Bold red/green = the headline notes-only utilities. Right: paired comparison of the same questions.",
  qa: ["Q: Why add a notes-only arm? A: Before running inference we found every hidden valid value also exists in the structured store, so the primary arm couldn't show unique loss. We pre-registered notes-only as a disclosed secondary arm.",
       "Q: Are utility questions from MEME? A: No, they're templated by us (a disclosed addition), because MEME has no questions about the co-located valid facts."],
});

// B10 noise
s = slide("Backup");
s.addText("Backup 10 · Imperfect provenance: missing vs spurious links", { placeholder: "title" });
s.addChart(pres.charts.LINE, [{ name: "Fine (claim → fact)", labels: LV, values: N.noise_fn_fine }, { name: "Coarse, same error rate", labels: LV, values: N.noise_fn_coarse },
  { name: "Tolerance 0.028", labels: LV, values: LV.map(() => 0.028) }], {
  x: 0.6, y: 1.1, w: 6.0, h: 3.0, chartColors: [C_FINE, C_COARSE, "5B6573"], lineSize: 2, lineDataSymbol: "circle", lineDataSymbolSize: 6, valAxisMinVal: 0, valAxisMaxVal: 0.6,
  valAxisLabelFormatCode: "0.0", showLegend: true, legendPos: "b", legendFontSize: 9.5, showTitle: true, title: "False negatives (true links missing) → residual stale", titleFontSize: 11, catAxisLabelFontSize: 9.5, ...CHART, objectName: "c_fn" });
s.addChart(pres.charts.LINE, [{ name: "Fine (claim → fact)", labels: LV, values: N.noise_fp_fine }, { name: "Coarse, same error rate", labels: LV, values: N.noise_fp_coarse }], {
  x: 6.7, y: 1.1, w: 6.0, h: 3.0, chartColors: [C_FINE, C_COARSE], lineSize: 2, lineDataSymbol: "circle", lineDataSymbolSize: 6, valAxisMinVal: 0, valAxisMaxVal: 1.0,
  valAxisLabelFormatCode: "0.0", showLegend: true, legendPos: "b", legendFontSize: 9.5, showTitle: true, title: "False positives (wrong extra links) → collateral loss", titleFontSize: 11, catAxisLabelFontSize: 9.5, ...CHART, objectName: "c_fp" });
const nrow = (lbl, arr, c) => [B(lbl, c), ...arr.map((v) => v.toFixed(3))];
s.addTable([[hdr("Error rate"), ...LV.map(hdr)], nrow("FN · fine · residual stale", N.noise_fn_fine, BLUE), nrow("FN · coarse · residual stale", N.noise_fn_coarse, ORANGE),
  nrow("FP · fine · collateral", N.noise_fp_fine, BLUE), nrow("FP · coarse · collateral", N.noise_fp_coarse, ORANGE)],
  TB({ x: 0.6, y: 4.2, w: 12.1, colW: [2.9, ...LV.map(() => 1.15)], fontSize: 10.5, rowH: 0.29 }));
s.addText([{ text: "≈96% link recall", options: { bold: true, fontSize: 16, color: BLUE, breakLine: true } },
           { text: "fine first exceeds the 0.028 tolerance (perfect coarse 0.008 + 0.02) between 1% and 5% missing links (interpolated ≈4.3%)", options: { fontSize: 10.5 } }],
  { isTextBox: true, x: 0.6, y: 5.82, w: 6.0, h: 1.0, color: TEXT, fill: { color: PALE }, margin: [3, 10, 3, 10], valign: "middle", objectName: "n1" });
s.addText([{ text: `${f3(fpEnd)} vs ${f3(nf.collateral)}`, options: { bold: true, fontSize: 16, color: BLUE, breakLine: true } },
           { text: "fine collateral at 50% spurious links vs perfect whole-note revocation: no utility crossover through 50%", options: { fontSize: 10.5 } }],
  { isTextBox: true, x: 6.7, y: 5.82, w: 6.0, h: 1.0, color: TEXT, fill: { color: PALE }, margin: [3, 10, 3, 10], valign: "middle", objectName: "n2" });
backNotes(s, "Backup 10: Imperfect provenance", {
  say: [
    "This answers 'your claim → fact links were perfect'. We corrupted the 298 true links in two ways, 1,000 trials per level, seeds fixed, no model calls, design committed before results.",
    "False negatives: each true link is dropped with probability p. Residual stale for fine provenance goes 0.008 → 0.013 → 0.031 → 0.056 … 0.320 at 50%. It crosses the pre-registered tolerance between 1% and 5%, so roughly 96% recall is needed to stay within 0.02 of perfect coarse provenance. That's a tolerance statement, not equal security.",
    "False positives: each claim gets one wrong same-episode link with probability p. Collateral rises slowly, 0.040 → 0.207 at 50%, and never reaches whole-note's 0.655. Residual stale doesn't increase at all.",
    "If coarse provenance is equally noisy, fine provenance leaks 52–63% as much stale information from 5% to 50% (74% at 1%) and keeps far more valid memory.",
  ],
  why: "To stress-test the main result against realistic annotation errors.",
  defs: ["False-negative provenance = a true dependency link is missing (rate p).", "False-positive provenance = a wrong extra dependency link is recorded (one per claim with probability p, drawn from same-episode facts that are not its parents).",
         "Security tolerance threshold = perfect coarse residual stale (0.008) + 0.02 = 0.028, pre-registered."],
  read: "Left chart and first two table rows: security under missing links. Right chart and last two rows: utility cost under spurious links. Grey line = tolerance.",
  qa: ["Q: Why are false positives so cheap? A: Only about 36% of the plausible spurious targets ever change; a wrong link to a fact that never changes has no effect. With correlated or volatile targets they'd cost more.",
       "Q: Is noise independent in real extractors? A: Probably not; they systematically miss implicit dependencies. That's a stated limitation."],
});

// B11 redundancy
s = slide("Backup");
s.addText("Backup 11 · Three kinds of redundancy", { placeholder: "title" });
const R = N.noise_redund;
const RC = [["Dependency redundancy", "Helps", GREEN, PALE_GREEN, "One claim has several true invalidated parents. It leaks only if ALL its links are missed: ≈ pᵏ."],
  ["Representation redundancy", "Hurts", RED, PALE_RED, "The same stale fact is repeated in several claims. It leaks if ANY copy survives: ≈ 1 − (1 − p)ᵏ."],
  ["Memory-channel redundancy", "Hides", ORANGE, PALE_ORANGE, "The same valid fact is in a note AND the structured store. It masks the behavioural cost of over-revocation."]];
RC.forEach(([h, tag, c, f, d], i) => {
  const x = 0.6 + i * 4.1;
  panel(s, x, 1.12, 3.9, 1.7, f, c);
  txt(s, [{ text: h + "  ", options: { bold: true, color: c, fontSize: 15 } }, { text: tag, options: { bold: true, fontSize: 12 } }], { x: x + 0.12, y: 1.18, w: 3.66, h: 0.38 });
  txt(s, d, { x: x + 0.12, y: 1.6, w: 3.66, h: 1.15, fontSize: 13 });
});
txt(s, "Stale-fact exposure under missing links (share left visible)", { x: 0.6, y: 3.22, w: 8.0, h: 0.32, fontSize: 12.5, bold: true, color: NAVY });
const lv = ["0.05", "0.10", "0.30", "0.50"];
// values as reported in docs/provenance_noise_findings.md §4 (frozen)
const RD = { k1: ["0.050", "0.100", "0.302", "0.499"], k2: ["0.0027", "0.011", "0.091", "0.248"], k3: ["0.0001", "0.0004", "0.015", "0.091"], mc: ["0.026", "0.051", "0.218", "0.457"] };
const r11 = (key, lbl) => [lbl, ...RD[key]];
s.addTable([[hdr("Group"), hdr("p = 5%"), hdr("10%"), hdr("30%"), hdr("50%")],
  r11("k1", "1 invalidating link (n = 51)"), r11("k2", "2 links (n = 22)"), r11("k3", "3+ links (n = 40)"), [B("Repeated stale fact, 2+ claims (n = 7)", RED), ...RD.mc.map((v) => B(v, RED))]],
  TB({ x: 0.6, y: 3.55, w: 8.0, colW: [3.2, 1.2, 1.2, 1.2, 1.2], fontSize: 11.5, rowH: 0.38 }));
panel(s, 8.85, 3.22, 3.85, 2.25, PALE_ORANGE, ORANGE);
txt(s, [{ text: "Memory-channel (Part 3)", options: { bold: true, color: ORANGE, breakLine: true } }, { text: "Utility gap, claim → fact minus whole note:", options: { breakLine: true } },
        { text: "Notes only: +0.75 to +0.88", options: { bold: true, breakLine: true } }, { text: "Facts + notes: +0.04 to +0.08", options: { bold: true, breakLine: true } },
        { text: "The second copy hides the loss.", options: { color: GRAY } }], { x: 8.97, y: 3.3, w: 3.6, h: 2.1, fontSize: 12 });
band(s, "Redundancy is not good or bad by itself: ", "duplicated dependencies protect, duplicated stale content exposes, and duplicated valid memory hides over-revocation in evaluation.", 5.75, 0.95, 13.5);
backNotes(s, "Backup 11: Three kinds of redundancy", {
  say: [
    "Redundancy shows up three times in our results, with three different effects.",
    "Dependency redundancy helps. A claim that depends on two changed facts has two links; both must be missed for it to leak. At 10% missing links: 0.100 with one link, 0.011 with two, 0.0004 with three or more. That's the pᵏ pattern.",
    "Representation redundancy hurts. If the same stale fact is repeated in several claims, any surviving copy leaks it. For the 7 repeated stale facts, exposure is 0.051 at 10%, about twice a single copy, matching 1 − (1 − p)ᵏ.",
    "Memory-channel redundancy hides. When the valid fact also sits in the structured store, the utility gap from over-revocation shrinks from 75–88 points to 4–8. That's why the primary behavioural arm almost missed the effect.",
  ],
  why: "To connect the noise and behavioural results and to explain the 'fine is not always safer' twist.",
  defs: ["Dependency redundancy exposure = share of stale facts left visible when one claim has k invalidating links.", "Representation redundancy exposure = share of repeated stale facts left visible when at least one copy survives."],
  read: "Cards: the three effects. Table: measured exposure by number of links; red row = repeated stale facts. Orange box: the behavioural masking numbers.",
  qa: ["Q: n = 7 is small. A: Yes, so treat representation redundancy as indicative, but it closely matches the analytic prediction (0.051 vs 0.053 at 10%)."],
});

// B12 contribution table
s = slide("Backup");
s.addText("Backup 12 · What exactly is our contribution?", { placeholder: "title" });
s.addTable([[hdr("Question"), hdr("Prior benchmark / work"), hdr("Our addition"), hdr("Finding")],
  [B("Evolving-memory correctness"), "MEME", "Controlled provenance manipulation over MEME facts", "Missing provenance causes silent stale state (recall 1.000 → 0.707 at 78.6% lineage; precision 1.0)"],
  [B("Lineage gating"), "AMU", "Apply lineage to LLM-written notes under source change", `Transformation links become failure points (+${Math.round(P7[0].B_miss * 100)} / +${Math.round(P7[1].B_miss * 100)} / +${Math.round(P7[2].B_miss * 100)} stale-answer points)`],
  [B("Revocation"), "Derived-state repair (MemoRepair, Execution-State Unlearning)", "Measure collateral valid-memory loss", `${pct(nf.collateral)} vs ${pct(cf.collateral)} collateral at equal stale suppression`],
  [B("Granularity"), "Memory and provenance systems", "Separate memory-unit size from provenance-target size", "Smaller chunks alone do not help (≈0.60 with session targets)"],
  [B("Robustness"), "Perfect-lineage assumptions", "Inject false-negative and false-positive provenance noise", `High recall matters (≈96%); FP utility cost grows slowly (${f3(fpEnd)} at 50%)`],
  [B("Behaviour"), "Benchmark answer correctness", "Paired security + utility evaluation", "Redundant memory can mask over-revocation (gap 75–88 pts vs 4–8)"]],
  TB({ x: 0.6, y: 1.15, w: 12.1, colW: [2.3, 2.6, 3.4, 3.8], fontSize: 11.5, rowH: 0.72 }));
backNotes(s, "Backup 12: What exactly is our contribution?", {
  say: "Each row is one question: what prior work already gives, what we added, and what we found. If someone asks 'what's new?', read across a row.",
  why: "One place that separates prior work from our contribution, row by row.",
  defs: "All metrics are defined in Backups 5, 6, 9 and 10.",
  read: "Columns left to right: the question, who covered it before, our addition, our measured finding.",
  qa: ["Q: Which row is the paper's core? A: Revocation + Granularity: coarse revocation's cost and that the precision comes from the provenance target. Robustness and Behaviour make it credible."],
});

// B13 limitations
s = slide("Backup");
s.addText("Backup 13 · Scope and limitations", { placeholder: "title" });
txt(s, bl(["Controlled MEME-based setting: a lifecycle replay, not a deployed agent",
           "20 LLM-memory episodes · 80 Codex-written notes", "One note writer (Codex); Qwen 2.5 7B and Llama 3.2 3B answer; model family and size confounded",
           "Idealized fact mapping: claim → fact links from controlled value matching", "Synthetic, independent provenance noise; same-episode spurious-link pool",
           "Deterministic scoring, not MEME’s GPT-4o judge; not official MEME results", "No retrieval layer", "No production-agent evaluation"], { space: 8 }),
  { x: 0.6, y: 1.2, w: 7.3, h: 5.4, fontSize: 15 });
panel(s, 8.2, 1.2, 4.5, 4.3, PALE, BLUE);
txt(s, "How results are stated", { x: 8.35, y: 1.28, w: 4.2, h: 0.4, fontSize: 15, bold: true, color: NAVY });
txt(s, bl(["“In this controlled setting, we observe …”", "96% recall is the crossing point for our noise model and our pre-registered tolerance",
           "False positives are cheap in our same-episode pool, not in general", "Claim-level provenance reduces collateral; it is not always safer under random loss",
           "Motivating scenarios are illustrations, not claims about products"], { space: 8 }), { x: 8.35, y: 1.75, w: 4.2, h: 3.7, fontSize: 13 });
backNotes(s, "Backup 13: Scope and limitations", {
  say: "The two biggest limitations: claim → fact links come from controlled matching rather than a real extractor (the noise test partially addresses this), and the LLM study is small, 20 episodes with one note writer.",
  why: "So scope questions get a direct, factual answer.",
  defs: "None new.",
  read: "Left: limitations. Right: how each result is phrased so it doesn't overclaim.",
  qa: ["Q: What would most strengthen the paper? A: A second note writer (an open model writing its own notes) and a real provenance extractor instead of value matching."],
});

// B14 real agent comparison
s = slide("Backup");
s.addText("Backup 14 · How close is this to a real persistent-memory agent?", { placeholder: "title" });
const okk = (t) => B(t, GREEN), nn = (t) => B(t, RED), pa = (t) => B(t, ORANGE);
s.addTable([[hdr("Lifecycle step"), hdr("Real memory agent"), hdr("Our harness"), hdr("Same?")],
  ["Conversation over sessions", "Multi-session chats", "MEME sessions replayed in order", okk("yes")],
  ["LLM writes memory", "Agent summarizes or extracts", "Codex writes one note per session", okk("yes")],
  ["Memory persists", "Stored across sessions", "summaries.jsonl, reused in every condition", okk("yes")],
  ["State changes later", "User or world changes", "MEME change and deletion events", okk("yes")],
  ["Memory reused in answers", "Injected into the prompt", "Visible facts + notes in MEME’s answer prompt", okk("yes")],
  ["Retrieval / vector search", "Usually present", "None: every visible memory goes in the prompt", nn("no")],
  ["Memory upkeep after a change", "Agent decides itself; user may edit", "Controlled provenance gate", pa("on purpose")]],
  TB({ x: 0.6, y: 1.15, w: 12.1, colW: [3.0, 3.2, 4.3, 1.6], fontSize: 13, rowH: 0.52 }));
band(s, "Why: ", "hold conversation, note text, question and model fixed and vary only provenance, so its effect is isolated. Retrieval acts after the gate (it can only read what is still allowed), so it would add a second error source, not change which memory is revoked.", 5.55, 1.15, 13.5);
backNotes(s, "Backup 14: How close is this to a real agent?", {
  say: [
    "Five of seven lifecycle steps are the same as a real memory agent. Two differ. There's no retriever, and memory upkeep is replaced by our provenance gate. Both are deliberate.",
    "On retrieval: the gate decides what may be read at all; a retriever then chooses among allowed items. Adding it would confuse 'revoked' with 'not retrieved'. A top-k retrieval variant is a reasonable robustness check, and we'd expect the same ordering with lower absolute utility.",
    "On editing memory by hand: products let users view and delete saved memories, but that is manual revocation. The user has to know which memories depend on the changed fact, which is exactly the provenance problem.",
  ],
  why: "To answer 'is this realistic?' and 'why JSON instead of a vector database?' directly.",
  defs: "None new.",
  read: "Rows = lifecycle steps; last column = whether our harness matches a real agent.",
  qa: ["Q: Does this reproduce a commercial assistant's memory? A: No. We replay the general lifecycle, not any proprietary architecture.",
       "Q: What experiment would test a self-maintaining agent? A: Give the agent the change session and let it edit its own notes, then compare with the provenance gate."],
});

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  fs.writeFileSync(NOTES_OUT, JSON.stringify(NOTES, null, 1));
  console.log("wrote", OUT, NOTES.length, "notes");
})();

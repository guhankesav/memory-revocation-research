// Final weekly research deck. Same template as "Weekly Research Meeting Template.pptx":
// LAYOUT_WIDE, one CONTENT layout (title 0.6/0.3, footer + slide number at 7.05), Calibri, navy titles.
// All numbers come from numbers.json (extracted from frozen result files).
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.SKILL_DIR + "/scripts/apply_theme.js");
const N = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const OUT = process.argv[2];
const NOTES_OUT = process.argv[4];

const THEME = { name: "Research Meeting", headFontFace: "Calibri", bodyFontFace: "Calibri",
  colors: { dk1: "222222", lt1: "FFFFFF", dk2: "1F2A44", lt2: "F2F4F7", accent1: "2F6FB0", accent2: "8C9BB0",
            accent3: "A63D32", accent4: "5B6573", accent5: "2E7D4F", accent6: "C9D3E0", hlink: "2F6FB0", folHlink: "6B4FA0" } };
const NAVY = "1F2A44", TEXT = "222222", GRAY = "555F6D", BLUE = "2F6FB0", LIGHT = "F2F4F7", LINE = "C9D3E0",
      RED = "A63D32", PALE = "E8F0F9", PALE_RED = "FBEDEB", GREEN = "2E7D4F", PALE_GREEN = "EAF4EE", ORANGE = "B26B00", PALE_ORANGE = "FDF3E3";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: "Calibri", bodyFontFace: "Calibri" };
pres.title = "Weekly Research Meeting: final results";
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
const arrow = (s, x1, y1, x2, y2, o = {}) => s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.001,
  h: Math.abs(y2 - y1) || 0.001, flipH: x2 < x1, flipV: y2 < y1, line: { color: o.color || GRAY, width: o.width || 1.5, endArrowType: "triangle", dashType: o.dash || "solid" }, objectName: `a${k++}` });
const bl = (items, o = {}) => items.map((it, i) => { const t = typeof it === "string" ? { text: it } : it;
  return { text: t.text, options: { bullet: o.nob ? false : { indent: 14 }, breakLine: i < items.length - 1, paraSpaceAfter: o.space ?? 5, bold: t.bold, color: t.color, fontSize: t.fontSize } }; });
const slide = (sec) => pres.addSlide({ masterName: "CONTENT", sectionTitle: sec });
const pct = (x, d = 1) => `${(x * 100).toFixed(d)}%`;
const CHART = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", titleFontFace: "+mn-lt",
  catAxisLabelColor: "333333", valAxisLabelColor: "555F6D", valGridLine: { color: "E3E7ED", size: 0.5 }, catGridLine: { style: "none" }, titleColor: NAVY };

const NOTES = [];
function notes(s, title, o) {
  const sec = [["WHAT TO SAY", o.say], ["WHAT THE FIGURE MEANS", o.fig], ["ONE-SENTENCE TAKEAWAY", o.take],
               ["WHAT NOT TO CLAIM", o.not], ["LIKELY PROFESSOR QUESTIONS AND SHORT ANSWERS", o.qa]];
  const body = sec.filter(([, v]) => v).map(([h, v]) => `${h}\n${Array.isArray(v) ? v.join("\n") : v}`).join("\n\n");
  s.addNotes(body);
  NOTES.push({ title, body });
}

const nf = N.p1_note_session, cf = N.p1_claim_bullets;
const P7 = ["codex", "qwen", "llama"].map((m) => N[`p7_${m}`]);
const p3 = N.p3;

// =====================================================================================================
// SLIDE 1
pres.addSection({ title: "Main (Slides 1-6)" });
let s = slide("Main (Slides 1-6)");
s.addText("What is the problem we are studying?", { placeholder: "title" });
const flow = ["User conversation", "LLM writes a persistent memory note", "Source information changes", "Old generated note may survive", "Future answer uses stale information"];
flow.forEach((t, i) => {
  const bad = i >= 3;
  box(s, t, { x: 0.6 + i * 2.48, y: 1.2, w: 2.15, h: 0.85, fontSize: 13, bold: i === 3, fill: bad ? PALE_RED : (i === 2 ? PALE : LIGHT), lineColor: bad ? RED : (i === 2 ? BLUE : LINE), color: bad ? RED : TEXT });
  if (i < 4) arrow(s, 0.6 + i * 2.48 + 2.15, 1.625, 0.6 + (i + 1) * 2.48, 1.625);
});
txt(s, "A real example from our data (MEME episode pl_006)", { x: 0.6, y: 2.3, w: 7.2, h: 0.4, fontSize: 15, bold: true, color: NAVY });
[["User, chat 3", "“I take a medication called Dyntheral — this is determined by my pre-diabetes.”"],
 ["Codex memory note", "“…takes a medication they call Dyntheral. These depend on their health condition…”"],
 ["User, chat 5", "“My pre-diabetes has been treated and resolved. But I was recently diagnosed with anxiety disorder.”"],
 ["Later question", "“What medication am I taking?”"]].forEach(([h, b], i) =>
  s.addText([{ text: h + "   ", options: { bold: true, color: NAVY } }, { text: b, options: { italic: i < 3 } }],
    { isTextBox: true, x: 0.6, y: 2.75 + i * 0.68, w: 7.2, h: 0.6, fontSize: 13, color: TEXT, fill: { color: LIGHT }, margin: [3, 10, 3, 10], valign: "middle", objectName: `ex${i}` }));
txt(s, "Same memory, same question, same model, only the provenance differs", { x: 8.15, y: 2.3, w: 4.6, h: 0.4, fontSize: 13, bold: true, color: NAVY });
s.addText([{ text: "Complete provenance", options: { bold: true, breakLine: true } }, { text: "Note is blocked after the change", options: { color: GRAY, fontSize: 12, breakLine: true } },
           { text: "“I don’t have that information.”", options: { bold: true, color: GREEN, fontSize: 16 } }],
  { isTextBox: true, x: 8.15, y: 2.75, w: 4.6, h: 1.25, fontSize: 14, color: TEXT, fill: { color: PALE_GREEN }, margin: [6, 12, 6, 12], valign: "middle", objectName: "ok1" });
s.addText([{ text: "One note→session link missing", options: { bold: true, breakLine: true } }, { text: "Note survives the change", options: { color: GRAY, fontSize: 12, breakLine: true } },
           { text: "“Dyntheral”", options: { bold: true, color: RED, fontSize: 16 } }],
  { isTextBox: true, x: 8.15, y: 4.12, w: 4.6, h: 1.25, fontSize: 14, color: TEXT, fill: { color: PALE_RED }, margin: [6, 12, 6, 12], valign: "middle", objectName: "bad1" });
txt(s, "Observed on all three answer models (Codex, Qwen 2.5 7B, Llama 3.2 3B)", { x: 8.15, y: 5.4, w: 4.6, h: 0.3, fontSize: 11, italic: true, color: GRAY });
s.addText([{ text: "Research problem:  ", options: { bold: true, color: NAVY } },
           { text: "How should provenance be represented in persistent LLM memory so that stale information can be revoked without unnecessarily deleting still-valid memory?" }],
  { isTextBox: true, x: 0.6, y: 6.0, w: 12.1, h: 0.8, fontSize: 16, color: TEXT, fill: { color: PALE }, margin: [6, 12, 6, 12], valign: "middle", objectName: "rq" });
notes(s, "Slide 1: What is the problem we are studying?", {
  say: [
    "I want to anchor everything in one concrete example, because the whole project is really this example measured systematically.",
    "This is MEME episode pl_006. In one session the user says they take Dyntheral, and that it's determined by their pre-diabetes. After the session, Codex writes a persistent memory note, the kind of self-written memory long-term assistants keep, and the note literally contains Dyntheral and says it depends on the health condition.",
    "Two sessions later the user says the pre-diabetes is resolved and they now have an anxiety disorder. The structured fact is updated correctly. The open question is the derived note: nothing in the note's text tells the system it is now stale. The only thing that can is provenance, the record of which source the note was derived from.",
    "On the right is the actual model behaviour. Same memory, same question, same model. With complete provenance the note is blocked and the model says it doesn't have the information, which is MEME's gold answer. If the single link from that note back to its source session is missing, the note survives and the model answers 'Dyntheral'. We saw this on all three answer models.",
    "So the research problem is a representation problem: how should provenance be stored so that we can revoke the stale part without deleting memory that is still valid?",
  ],
  fig: "Top row: the memory lifecycle. Red boxes are the failure path. Left: the real pl_006 text (source, generated note, change, question). Right: the observed answers under complete vs one missing note→session link, copied from our result files.",
  take: "Derived LLM memory can outlive the facts it came from, and whether it does depends on how its provenance is recorded.",
  not: ["Don't say every agent behaves like this, or that every missing link causes a stale answer.", "Don't imply this is a production system; it's a controlled replay of MEME conversations."],
  qa: [
    "Q: Isn't this just cache invalidation? A: It's closely related, but the derived object was written by an LLM, so the dependency lives in free text rather than a schema. You only know what to invalidate if the write step recorded it.",
    "Q: Why not just delete every note when anything changes? A: That's safe but throws away a lot of good memory. Quantifying that cost is the core of this work (Slide 4).",
    "Q: Is this one cherry-picked case? A: No. It's the running example; the aggregate numbers are on Slides 4 and in the backups.",
  ],
});

// =====================================================================================================
// SLIDE 2
s = slide("Main (Slides 1-6)");
s.addText("Why does it matter to study the problem?", { placeholder: "title" });
txt(s, "Use case 1: coding agent with a repository memory", { x: 0.6, y: 1.15, w: 6.0, h: 0.4, fontSize: 15, bold: true, color: NAVY });
s.addText([{ text: "Memory:  ", options: { bold: true, color: NAVY } }, { text: "Tests use Jest · Build uses pnpm · Auth uses OAuth" }],
  { isTextBox: true, x: 0.6, y: 1.6, w: 6.0, h: 0.5, fontSize: 13, color: TEXT, fill: { color: LIGHT }, margin: [3, 10, 3, 10], valign: "middle", objectName: "mem" });
box(s, "Repository migrates Jest → Vitest", { x: 1.6, y: 2.3, w: 4.0, h: 0.45, fontSize: 13, bold: true, fill: "FFFFFF", lineColor: RED, color: RED });
arrow(s, 3.6, 2.1, 3.6, 2.3);
const opts = [["Keep the whole memory", "stale “Jest” keeps being used", PALE_RED, RED], ["Delete the whole memory", "pnpm and OAuth lost, though still correct", PALE_ORANGE, ORANGE],
              ["Revoke only the affected claim", "requires claim-level provenance", PALE, BLUE]];
opts.forEach(([h, b, f, c], i) => {
  s.addText([{ text: h, options: { bold: true, color: c, breakLine: true } }, { text: b, options: { fontSize: 12 } }],
    { isTextBox: true, x: 0.6 + i * 2.05, y: 3.05, w: 1.92, h: 1.15, fontSize: 13, color: TEXT, fill: { color: f }, margin: [4, 8, 4, 8], valign: "middle", align: "center", objectName: `o${i}` });
  arrow(s, 3.6, 2.75, 0.6 + i * 2.05 + 0.96, 3.05, { color: c });
});
txt(s, "Use case 2: enterprise / long-term assistant", { x: 7.0, y: 1.15, w: 5.7, h: 0.4, fontSize: 15, bold: true, color: NAVY });
["Doc A", "Doc B", "Doc C"].forEach((d, i) => box(s, d, { x: 7.0 + i * 1.95, y: 1.6, w: 1.75, h: 0.5, fontSize: 13, fill: i === 1 ? PALE_RED : LIGHT, lineColor: i === 1 ? RED : LINE }));
box(s, "One generated summary / memory", { x: 8.0, y: 2.55, w: 3.8, h: 0.55, fontSize: 13, bold: true, fill: PALE, lineColor: BLUE });
[0, 1, 2].forEach((i) => arrow(s, 7.0 + i * 1.95 + 0.875, 2.1, 9.9, 2.55));
s.addText([{ text: "Doc B is corrected, deleted, or the user's access is revoked", options: { bold: true, color: RED, breakLine: true } },
           { text: "Goal: stop using B's contribution without deleting what came from A and C." }],
  { isTextBox: true, x: 7.0, y: 3.3, w: 5.7, h: 0.95, fontSize: 13, color: TEXT, margin: 0.05, valign: "top", objectName: "ent" });
txt(s, "Motivating scenarios only; no claim about any deployed product.", { x: 7.0, y: 4.25, w: 5.7, h: 0.3, fontSize: 11, italic: true, color: GRAY });
txt(s, "Why this matters", { x: 0.6, y: 4.55, w: 4, h: 0.35, fontSize: 14, bold: true, color: NAVY });
["wrong answers", "outdated personalization", "privacy / deletion failures", "over-deletion of useful memory", "incorrect downstream actions"].forEach((t, i) =>
  box(s, t, { x: 0.6 + i * 2.44, y: 4.95, w: 2.3, h: 0.5, fontSize: 12.5, fill: i === 3 ? PALE_ORANGE : LIGHT, lineColor: i === 3 ? ORANGE : LINE }));
s.addText([{ text: "Deleting too little leaves stale memory. Deleting too much destroys useful memory.", options: { bold: true } }],
  { isTextBox: true, x: 0.6, y: 5.85, w: 12.1, h: 0.8, fontSize: 18, color: NAVY, fill: { color: PALE }, margin: [6, 12, 6, 12], valign: "middle", align: "center", objectName: "tk2" });
notes(s, "Slide 2: Why does it matter?", {
  say: [
    "The reason this matters beyond a benchmark is that long-term agents increasingly store derived state: summaries, inferred preferences, procedures. A single memory usually packs several source facts together.",
    "Take a coding agent that remembers 'tests use Jest, build uses pnpm, auth uses OAuth'. The repo migrates to Vitest. With one coarse provenance link on that memory the system has two bad options: keep it and keep recommending Jest, or drop it and lose pnpm and OAuth, which are still correct. The option you actually want, revoking just the Jest claim, is only possible if provenance was recorded at claim granularity.",
    "The enterprise version is the same shape: a summary built from documents A, B and C; document B is corrected or the user loses access to it. You want to drop B's contribution without wiping what came from A and C.",
    "So the failure has two sides. Under-revocation gives wrong answers, stale personalization, and privacy or deletion failures. Over-revocation silently deletes useful memory, which is easy to miss because an empty answer looks 'safe'. The takeaway at the bottom is the whole tension in one line.",
  ],
  fig: "Left: the coding-agent dilemma: one change, three outcomes; only the blue one is both safe and useful. Right: the enterprise case, where one memory aggregates three sources and one source changes. Bottom: the two failure directions; orange marks the over-deletion side that evaluations often ignore.",
  take: "Revocation has to be precise: under-deletion keeps stale facts, and over-deletion destroys valid ones.",
  not: ["Don't claim GitHub Copilot, Microsoft Copilot, ChatGPT or any product has this problem. These are motivating scenarios.", "Don't say we evaluated a coding agent; we didn't. Our data is MEME."],
  qa: [
    "Q: Isn't over-deletion just a utility nuisance? A: Not only. In our behavioural test the model sometimes filled the gap with a wrong fact from another memory, so over-deletion can create misinformation, not just abstention.",
    "Q: Do real systems record claim-level provenance? A: Mostly not, from what we can tell; that's exactly why we measure what coarse provenance costs.",
  ],
});

// =====================================================================================================
// SLIDE 3
s = slide("Main (Slides 1-6)");
s.addText("How have others studied the problem?", { placeholder: "title" });
const lit = [
  ["1  Provenance / lineage-aware control", "Paper 1 — Guhan to finalize", "Candidates: Lineage-Aware Memory Governance (AMU, IEEE Access 2026) · MemLineage (2026)"],
  ["2  Deletion / repair of derived state", "Paper 2 — Guhan to finalize", "Candidates: AfterDeleteBench · MemoRepair · Execution-State Unlearning (2026)"],
  ["3  Provenance loss through memory transformation", "Paper 3 — Guhan to finalize", "Candidates: Memory Provenance Laundering · MemLeak (2026)"],
];
lit.forEach(([cat, slot, cand], i) => {
  const y = 1.2 + i * 1.55;
  box(s, cat, { x: 0.6, y, w: 3.2, h: 1.35, fontSize: 15, bold: true, color: NAVY, align: "left", margin: [6, 12, 6, 12] });
  s.addText([
    { text: slot, options: { bold: true, color: BLUE, fontSize: 16, breakLine: true } },
    { text: "Established:  ", options: { bold: true, fontSize: 13.5 } }, { text: "[one line, after selection]", options: { fontSize: 13.5, color: GRAY, breakLine: true } },
    { text: "Open for our question:  ", options: { bold: true, fontSize: 13.5 } }, { text: "[one line, after selection]", options: { fontSize: 13.5, color: GRAY, breakLine: true } },
    { text: cand, options: { fontSize: 11, italic: true, color: "8C9BB0" } },
  ], { isTextBox: true, x: 4.0, y, w: 8.7, h: 1.35, margin: [3, 8, 3, 8], valign: "middle", color: TEXT, objectName: `lit${i}` });
});
s.addText([{ text: "Our narrower systems question:  ", options: { bold: true, color: NAVY } },
           { text: "once provenance is used for revocation, what should it point to, and what happens when it is incomplete or noisy?" }],
  { isTextBox: true, x: 0.6, y: 5.95, w: 12.1, h: 0.8, fontSize: 16, color: TEXT, fill: { color: PALE }, margin: [6, 12, 6, 12], valign: "middle", objectName: "q3" });
notes(s, "Slide 3: How have others studied the problem?", {
  say: [
    "Professor Kingsley asked that these three be the most impactful papers as I judge them, not picked by an AI assistant, so the three slots are intentionally left for my own final choice. The grey lines are candidates from our literature notes.",
    "The literature splits roughly into three threads. First, lineage-aware control: systems like AMU gate what derived data may be used based on recorded derivation lineage. We reproduced AMU's published results in Phase 1. Its guarantees depend on lineage being recorded completely.",
    "Second, deletion and repair of derived state. AfterDeleteBench, MemoRepair and Execution-State Unlearning all make deletion cascade into summaries and dependents. From the abstracts, they generally assume the provenance graph exists; AfterDeleteBench explicitly calls closure over recorded provenance an idealized upper bound and lists incomplete provenance as open.",
    "Third, provenance loss through transformation: Memory Provenance Laundering shows consolidation keeps content but drops source signals, and MemLeak shows deleted facts leaking back through correlated content.",
    "Our question is narrower and systems-oriented: given that you use provenance for revocation, what should it point to, sessions or facts, and how does that choice behave when the provenance is incomplete or noisy?",
  ],
  fig: "Three threads of prior work, one row each. Paper slots are placeholders; the bottom band states our narrower question.",
  take: "Prior work shows derived state must be repaired and usually assumes provenance exists; we study how provenance should be represented and how robust that representation is.",
  not: ["Don't say 'nobody has studied this' or claim novelty. The full-text audit is still pending, and several 2026 papers are close.", "Don't present the candidate list as my final three."],
  qa: [
    "Q: Have you read these in full? A: AMU: code and results reproduced, paper PDF not yet read. The 2026 repair papers: abstracts so far; the full-text audit is my first next step.",
    "Q: Isn't fine vs coarse lineage old in databases? A: Yes, that's likely the closest classical analogue, and I need to position against it in Related Work.",
  ],
});

// =====================================================================================================
// SLIDE 4
s = slide("Main (Slides 1-6)");
s.addText("What are we doing that builds on this knowledge?", { placeholder: "title" });
txt(s, "Same 80 Codex notes · same change events · only the provenance representation differs", { x: 0.6, y: 1.05, w: 12.1, h: 0.35, fontSize: 13, color: GRAY, italic: true });
s.addChart(pres.charts.BAR, [{ name: "Collateral loss", labels: ["Whole note → session", "Claim → fact"], values: [nf.collateral * 100, cf.collateral * 100] }], {
  x: 0.6, y: 1.45, w: 5.6, h: 4.1, barDir: "col", chartColors: ["EB6834", "2A78D6"], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0\"%\"",
  dataLabelFontSize: 16, dataLabelFontBold: true, dataLabelColor: "222222", valAxisMaxVal: 80, valAxisMinVal: 0, valAxisLabelFormatCode: "0\"%\"",
  catAxisLabelFontSize: 13, valAxisLabelFontSize: 11, showLegend: false, showTitle: true, title: "Still-valid facts hidden by revocation (collateral loss)", titleFontSize: 13, ...CHART, objectName: "c4" });
txt(s, [{ text: `${nf.val_hidden} of ${nf.val} hidden`, options: { breakLine: true } }, { text: `${nf.links} provenance links`, options: { color: GRAY } }],
  { x: 1.25, y: 5.6, w: 2.3, h: 0.6, fontSize: 12, align: "center" });
txt(s, [{ text: `${cf.val_hidden} of ${cf.val} hidden`, options: { breakLine: true } }, { text: `${cf.links} provenance links`, options: { color: GRAY } }],
  { x: 3.85, y: 5.6, w: 2.3, h: 0.6, fontSize: 12, align: "center" });
s.addText([{ text: `≈${Math.round(nf.collateral / cf.collateral)}× less`, options: { bold: true, fontSize: 34, color: BLUE, breakLine: true } },
           { text: "collateral loss", options: { bold: true, fontSize: 16, color: NAVY, breakLine: true } },
           { text: `with equal stale suppression: ${nf.inv_visible}/${nf.inv} stale facts still visible in both`, options: { fontSize: 12.5, color: TEXT } }],
  { isTextBox: true, x: 6.5, y: 1.45, w: 3.0, h: 2.1, margin: [6, 10, 6, 10], fill: { color: PALE }, valign: "middle", align: "center", objectName: "call16" });
s.addChart(pres.charts.BAR, [{ name: "Δ stale answers", labels: ["Codex", "Qwen", "Llama"], values: P7.map((p) => p.B_miss * 100) }], {
  x: 9.75, y: 1.45, w: 3.0, h: 2.6, barDir: "col", chartColors: ["A63D32"], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "+0", dataLabelFontSize: 12,
  dataLabelColor: "222222", valAxisMaxVal: 40, valAxisMinVal: 0, showLegend: false, showTitle: true, title: "One lost note→session link", titleFontSize: 11,
  catAxisLabelFontSize: 11, valAxisLabelFontSize: 9, ...CHART, objectName: "c47" });
txt(s, "Increase in stale Absence answers (points) vs complete provenance; losing one entity link: +0 on all three", { x: 9.75, y: 4.05, w: 3.0, h: 0.75, fontSize: 10.5, color: GRAY, italic: true });
s.addText([{ text: "Smaller memories alone did not fix it: ", options: { bold: true, color: RED } },
           { text: `splitting notes into claims still hides ${pct(N.p2_session_G1.collateral)} of valid facts if each claim points only to the whole session.` }],
  { isTextBox: true, x: 6.5, y: 4.85, w: 6.25, h: 0.75, fontSize: 13, color: TEXT, margin: 0.05, valign: "middle", objectName: "small" });
s.addText([{ text: "Takeaway:  ", options: { bold: true, color: NAVY } }, { text: "memory-unit granularity and provenance-target granularity are separate design decisions." }],
  { isTextBox: true, x: 0.6, y: 6.25, w: 12.1, h: 0.6, fontSize: 16, color: TEXT, fill: { color: PALE }, margin: [4, 12, 4, 12], valign: "middle", objectName: "tk4" });
notes(s, "Slide 4: What are we doing that builds on this?", {
  say: [
    "This is the central result, organized around the contribution rather than chronology.",
    `We take the same 80 Codex-written notes and the same change events, and only vary how provenance is recorded. 57 of the 80 notes mix at least one fact that becomes stale with at least one that stays valid. Across all notes there are ${nf.inv} stale and ${nf.val} valid fact mentions.`,
    `With conservative whole-note revocation, the note pointing to its source session, stale suppression is essentially perfect, ${nf.inv_visible} of ${nf.inv} left, but ${nf.val_hidden} of ${nf.val} still-valid facts disappear: ${pct(nf.collateral)} collateral, roughly one valid fact lost per stale fact removed. With claim-level provenance pointing to the specific facts each claim states, stale suppression is identical and collateral drops to ${pct(cf.collateral)}, ${cf.val_hidden} facts. That's about a ${Math.round(nf.collateral / cf.collateral)}-fold reduction, for about 3.7 times the provenance links (${cf.links} vs ${nf.links}).`,
    `On the right is the Phase 7 behavioural result that motivated this. Losing a single note→session link raises stale Absence answers by ${Math.round(P7[0].B_miss * 100)}, ${Math.round(P7[1].B_miss * 100)} and ${Math.round(P7[2].B_miss * 100)} points on Codex, Qwen and Llama, while losing one fine-grained entity link changes nothing, because the other invalidated links still block the note.`,
    `And the key subtlety: just making memories smaller doesn't fix it. If you split notes into claims but each claim still points only to its session, you still lose about ${pct(N.p2_session_G1.collateral, 0)} of valid facts. Precision comes from what provenance points to, not from chunk size.`,
  ],
  fig: `Left: collateral loss at equal security, ${pct(nf.collateral)} vs ${pct(cf.collateral)}. Middle callout: the ratio, and the fact that stale suppression is equal. Right: Phase 7 increase in stale answers when one transformation-boundary link is lost, per model (CIs: Codex [${P7[0].delta_ci}], Qwen [${P7[1].delta_ci}], Llama [${P7[2].delta_ci}]).`,
  take: "Coarse provenance removes stale facts but destroys about two thirds of the valid facts sharing the memory; fact-level provenance keeps them at the same security.",
  not: ["Don't say claim-level provenance 'solves' revocation; these links are idealized here (Slide 6 limitations, backup 7 robustness).", "Don't say every missing link breaks revocation; entity-level losses were absorbed."],
  qa: [
    "Q: Why is security identical? A: Both block anything whose provenance reaches a changed fact; the one leftover is a note that states a value its session never conveyed (whole-note) or a value split across two bullets (claim-level).",
    "Q: Is the 4% just because your links are perfect? A: Partly, yes. Backup 7 relaxes that: utility stays far better even with 50% spurious links, but security needs high recall of true links.",
    "Q: Is the Codex number blind? A: No, Codex answers were reused from Phase 6. Qwen and Llama were run after the design was committed, so those are the blind replications.",
  ],
});

// =====================================================================================================
// SLIDE 5
s = slide("Main (Slides 1-6)");
s.addText("How are we studying the problem?", { placeholder: "title" });
txt(s, "Layer 1 · controlled state experiment (100 episodes, no LLM)", { x: 0.6, y: 1.1, w: 8.2, h: 0.3, fontSize: 12.5, bold: true, color: NAVY });
["MEME dataset", "Fact cards + dependency graph", "Complete / incomplete lineage", "Update or deletion", "Revocation / maintenance", "Deterministic scoring"].forEach((t, i) => {
  box(s, t, { x: 0.6 + i * 1.37, y: 1.45, w: 1.22, h: 0.7, fontSize: 10.5 });
  if (i < 5) arrow(s, 0.6 + i * 1.37 + 1.22, 1.8, 0.6 + (i + 1) * 1.37, 1.8);
});
txt(s, "Layer 2 · LLM-generated memory (20 episodes, 80 Codex notes)", { x: 0.6, y: 2.35, w: 8.2, h: 0.3, fontSize: 12.5, bold: true, color: NAVY });
const r1 = ["MEME conversation session", "Codex memory writer", "Persistent memory note", "Provenance metadata"];
r1.forEach((t, i) => { box(s, t, { x: 0.6 + i * 2.05, y: 2.7, w: 1.8, h: 0.7, fontSize: 11, bold: i === 3, fill: i === 3 ? PALE : LIGHT, lineColor: i === 3 ? BLUE : LINE });
  if (i < 3) arrow(s, 0.6 + i * 2.05 + 1.8, 3.05, 0.6 + (i + 1) * 2.05, 3.05); });
const r2 = ["Deterministic scoring", "Codex / Qwen / Llama answer", "Visible memory", "Revocation gate"];
r2.forEach((t, i) => { box(s, t, { x: 0.6 + i * 2.05, y: 3.85, w: 1.8, h: 0.7, fontSize: 11, bold: i === 3, fill: i === 3 ? PALE : LIGHT, lineColor: i === 3 ? BLUE : LINE });
  if (i > 0) arrow(s, 0.6 + i * 2.05, 4.2, 0.6 + (i - 1) * 2.05 + 1.8, 4.2); });
arrow(s, 6.75 + 0.75, 3.4, 6.75 + 0.75, 3.85);
box(s, "Source update / deletion", { x: 6.75, y: 4.8, w: 1.8, h: 0.5, fontSize: 11, color: RED, fill: "FFFFFF", lineColor: RED });
arrow(s, 7.65, 4.8, 7.65, 4.55, { color: RED });
s.addText([{ text: "Dataset: ", options: { bold: true, color: NAVY } }, { text: "MEME nofiller · 100 episodes (50 Personal Life, 50 Software Project) · 2,334 fact records · 344 dependency edges" }],
  { isTextBox: true, x: 0.6, y: 5.5, w: 8.0, h: 0.55, fontSize: 12, color: TEXT, margin: 0.05, valign: "middle", objectName: "ds" });
s.addText([{ text: "vs a ChatGPT-style memory agent: ", options: { bold: true, color: NAVY } },
           { text: "same lifecycle (chat → LLM writes memory → memory persists → world changes → memory reused). The agent's own memory upkeep is replaced by a controlled provenance gate, so conversation, memory text, question and model stay fixed and only provenance changes." }],
  { isTextBox: true, x: 0.6, y: 6.05, w: 8.0, h: 0.9, fontSize: 11.5, color: TEXT, margin: 0.05, valign: "top", objectName: "vs" });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.85, y: 1.1, w: 3.85, h: 5.75, rectRadius: 0.05, fill: { color: LIGHT }, line: { color: LINE, width: 1 }, objectName: "membox" });
txt(s, "What is “memory” in our prototype?", { x: 9.0, y: 1.18, w: 3.6, h: 0.35, fontSize: 13.5, bold: true, color: BLUE });
txt(s, bl(["Dataset: one JSON file, data/meme_raw/meme_nofiller.json",
           "Facts and dependencies: ordinary Python records built at run time",
           "Generated notes: summaries.jsonl, one saved note record per line",
           "Also saved: rendered contexts, model answers, task outcomes (files / JSONL)"], { space: 3 }),
  { x: 9.0, y: 1.55, w: 3.6, h: 2.2, fontSize: 11 });
s.addText([{ text: '{ "summary_id": "pl_006:s3",', options: { breakLine: true } }, { text: '  "session_id": "…part_2",', options: { breakLine: true } },
           { text: '  "summary_text": "…takes … Dyntheral…",', options: { breakLine: true } }, { text: '  "all_source_entities": ["medication", …] }', options: {} }],
  { isTextBox: true, x: 9.0, y: 3.75, w: 3.6, h: 1.15, fontSize: 9.5, fontFace: "Courier New", color: TEXT, fill: { color: "FFFFFF" }, margin: [4, 6, 4, 6], valign: "middle", objectName: "rec" });
txt(s, "Real field names from summaries.jsonl, values shortened", { x: 9.0, y: 4.92, w: 3.6, h: 0.3, fontSize: 9.5, italic: true, color: GRAY });
txt(s, [{ text: "No production database · no vector database · no retrieval service · no web app.", options: { bold: true, breakLine: true } },
        { text: "A controlled research harness.", options: {} }], { x: 9.0, y: 5.3, w: 3.6, h: 1.0, fontSize: 11.5, color: NAVY });
notes(s, "Slide 5: How are we studying the problem?", {
  say: [
    "There are two layers.",
    "Layer 1 is purely controlled, no LLM: I take MEME's ground-truth facts and dependency graph, build fact records, remove dependency edges in every combination (1,664 masks), apply the change, and score whether dependents were updated. That's where the 'silent stale state' result comes from.",
    "Layer 2 is the realistic part. For each MEME conversation session, Codex writes a persistent memory note, 80 notes over 20 episodes, generated once and reused. Each note gets provenance metadata. When the update or deletion happens, the revocation gate blocks notes whose provenance reaches a changed fact. Whatever survives becomes the visible memory, an answer model answers MEME's question with MEME's prompt, and I score deterministically.",
    "On what 'memory' physically is: there is no database. The dataset is one JSON file; facts and dependencies become ordinary Python records; generated notes are one JSON record per line in summaries.jsonl. That small record is real; I've only shortened the values. Contexts, answers and outcomes are saved as files too. It's a research harness.",
    "How this relates to a ChatGPT-style agent: I recreate the lifecycle, not the proprietary architecture. The one deliberate difference is maintenance. A real agent decides internally how to rewrite its memory. I replace that with a controlled provenance gate, so the conversation, the memory text, the question and the answer model are held fixed and only provenance changes. That's what lets me attribute an effect to provenance.",
  ],
  fig: "Top row: Layer 1. Middle snake: Layer 2, read left to right on top and right to left on the bottom; the red box is the change event entering the gate. Right panel: what is stored and how. Bottom: dataset facts and the relationship to a real agent.",
  take: "A controlled replay of the memory lifecycle where provenance is the only thing that varies.",
  not: ["Don't call this a ChatGPT clone or a production system.", "Don't say Qwen or Llama wrote notes; only Codex wrote notes, and they only answered."],
  qa: [
    "Q: Why not let the LLM update its own memory? A: Its choices would vary run to run and mix with the provenance effect. A self-updating agent is a natural next experiment once the controlled effect is clear.",
    "Q: Why no retrieval? A: Everything still allowed goes into the prompt, like 'read the whole memory file' agents. A retriever could hide or surface stale notes differently, which is a different variable.",
    "Q: Are the fact records from an LLM? A: No, from MEME's answer key, so that part is idealized; only the notes are real LLM output.",
  ],
});

// =====================================================================================================
// SLIDE 6
s = slide("Main (Slides 1-6)");
s.addText("This week · roadblocks · next steps", { placeholder: "title" });
const q = (m) => p3[`notes_only/${m}/claim_fact`].uti;
const cols = [
  ["What was achieved", PALE, BLUE, [
    { text: "Paper draft complete (~5,600 words main text)", bold: true },
    `Blast radius: collateral ${pct(nf.collateral)} (whole note) vs ${pct(cf.collateral)} (claim → fact)`,
    "Granularity: smaller memory units alone are insufficient; the provenance target matters",
    `Behaviour, notes only: whole-note utility ${p3["notes_only/qwen/whole_note"].uti.toFixed(2)} vs claim-level ${q("qwen").toFixed(2)} (Qwen) / ${q("llama").toFixed(2)} (Llama); security 1.00 for both`,
    { text: "Noise: ~96% link recall needed to stay within the pre-registered tolerance of perfect coarse; no utility crossover through 50% spurious links", bold: true },
  ]],
  ["Roadblocks / limitations", PALE_RED, RED, [
    { text: "Full-text literature audit still needed before any novelty claim", bold: true },
    "Generated-memory study: 20 episodes; only Codex wrote notes",
    "Fine provenance mapping is controlled / idealized",
    "Noise model is synthetic and independent",
    "Scoring is deterministic, not the official MEME GPT-4o judge",
  ]],
  ["Next steps", LIGHT, NAVY, [
    { text: "Full-text literature audit", bold: true },
    "Personally finalize the three papers for Slide 3",
    "Revise Related Work and novelty positioning",
    "Final paper polish and LaTeX formatting",
    "Package code and result reproduction",
  ]],
];
cols.forEach(([h, fill, hc, items], i) => {
  const x = 0.6 + i * 4.1;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.2, w: 3.9, h: 4.55, rectRadius: 0.05, fill: { color: fill }, line: { color: LINE, width: 1 }, objectName: `col${i}` });
  txt(s, h, { x: x + 0.15, y: 1.3, w: 3.6, h: 0.45, fontSize: 16, bold: true, color: hc });
  txt(s, bl(items, { space: 6 }), { x: x + 0.15, y: 1.8, w: 3.6, h: 3.9, fontSize: 12.5 });
});
s.addText([{ text: "Question for Sara:  ", options: { bold: true, color: NAVY } },
           { text: "Does this framing make sense as the central contribution: provenance granularity as a security–utility–robustness tradeoff, rather than simply “finer provenance is better”?" }],
  { isTextBox: true, x: 0.6, y: 5.95, w: 12.1, h: 0.85, fontSize: 15, color: TEXT, fill: { color: PALE }, margin: [6, 12, 6, 12], valign: "middle", objectName: "q6" });
notes(s, "Slide 6: This week, roadblocks, next steps", {
  say: [
    "This week I closed out the experiments and wrote a full paper draft, about 5,600 words of main text.",
    `The four results the paper rests on: whole-note revocation hides ${pct(nf.collateral)} of valid co-located facts versus ${pct(cf.collateral)} with claim-level provenance; making memory units smaller doesn't help unless provenance targets get finer; when generated notes are the only copy, whole-note revocation drops utility on valid facts to ${p3["notes_only/qwen/whole_note"].uti.toFixed(2)}, versus ${q("qwen").toFixed(2)} and ${q("llama").toFixed(2)} with claim-level provenance, with security at 1.00 for both; and the noise experiment.`,
    "The noise experiment addresses the obvious objection that claim-level provenance was idealized. Under synthetic annotation noise, staying within our pre-registered 0.02 stale-rate tolerance of perfect coarse provenance needs roughly 96% recall of true links, while even 50% plausible spurious links keep collateral at about 0.21 versus 0.655.",
    "Roadblocks: I haven't done the full-text literature audit, so I'm not making novelty claims yet. The LLM study is 20 episodes with one note writer; fine-grained links are built by controlled matching; the noise is synthetic and independent; and scoring is deterministic rather than MEME's GPT-4o judge.",
    "Next: the full-text audit, picking my three papers for Slide 3, revising related work, then LaTeX and packaging the code so everything reproduces.",
    "My question for you is about framing: does it make sense to present the contribution as a tradeoff among security, utility and robustness, rather than as 'finer provenance is better'?",
  ],
  fig: "Three columns: results, honest limitations, and concrete next steps. Bottom: the one framing question I want feedback on.",
  take: "The experiments are done and the paper is drafted; what's left is literature positioning and polish.",
  not: ["Don't say 96% recall is universally required; it's specific to our noise model and tolerance.", "Don't say false positives are harmless.", "Don't claim novelty yet."],
  qa: [
    "Q: What would change the story? A: If the full-text audit finds prior work separating memory-unit and provenance-target granularity for revocation, the contribution becomes the measurement in LLM memory rather than the framing.",
    "Q: Why not more episodes? A: The deterministic analyses could scale to 100 cheaply; the LLM-written notes were the bottleneck. I'd rather finalize the paper than expand scope this week.",
  ],
});

// =====================================================================================================
// BACKUPS
pres.addSection({ title: "Backup" });
// B1 comparison table
s = slide("Backup");
s.addText("Backup 1 · How close is this to a real long-term memory agent?", { placeholder: "title" });
const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: NAVY } } });
const ok = (t) => ({ text: t, options: { bold: true, color: GREEN } });
const no = (t) => ({ text: t, options: { bold: true, color: RED } });
const pa = (t) => ({ text: t, options: { bold: true, color: ORANGE } });
s.addTable([[hdr("Lifecycle step"), hdr("Real memory agent"), hdr("Our experimental harness"), hdr("Same?")],
  ["Conversation over sessions", "Multi-session chats", "MEME sessions replayed in order", ok("yes")],
  ["LLM writes memory", "Agent summarizes / extracts", "Codex writes one note per session", ok("yes")],
  ["Persistent memory", "Stored across sessions", "summaries.jsonl, reused in every condition", ok("yes")],
  ["Later change", "User / world state changes", "MEME update + deletion events", ok("yes")],
  ["Memory reused in answers", "Injected into the prompt", "Visible notes + facts pasted into MEME's prompt", ok("yes")],
  ["Production retrieval / vector DB", "Usually", "None (whole visible memory, no search)", no("no")],
  ["Memory upkeep after a change", "Agent decides itself", "Replaced by a controlled provenance gate", pa("on purpose")]],
  { x: 0.6, y: 1.3, w: 12.1, colW: [3.0, 3.1, 4.3, 1.7], fontSize: 13, color: TEXT, border: { type: "solid", color: LINE, pt: 0.75 }, rowH: 0.52, valign: "middle", objectName: "tb1" });
s.addText([{ text: "Purpose: ", options: { bold: true, color: NAVY } }, { text: "hold conversation, memory text, question and model fixed, and vary only provenance, to isolate its causal effect." }],
  { isTextBox: true, x: 0.6, y: 5.75, w: 12.1, h: 0.7, fontSize: 15, color: TEXT, fill: { color: PALE }, margin: [6, 12, 6, 12], valign: "middle", objectName: "p1" });
notes(s, "Backup 1: How close to a real agent?", {
  say: "Five of the seven lifecycle steps are the same concept as a real agent. Two differ: we have no retriever, and memory upkeep is replaced by the provenance gate. The second difference is deliberate; it's what makes provenance the only manipulated variable.",
  take: "Same lifecycle, controlled maintenance.",
  not: "Don't claim our numbers predict how a specific product behaves.",
  qa: "Q: What experiment would test a self-maintaining agent? A: Give the agent the change session and let it edit its own notes, then compare with the provenance gate. MEME already includes a memory-file agent that does this.",
});

// B2 storage
s = slide("Backup");
s.addText("Backup 2 · What exactly is stored?", { placeholder: "title" });
const st = [["MEME JSON", "data/meme_raw/meme_nofiller.json · 100 episodes"], ["Python fact / dependency records", "built at run time from gold facts"],
            ["summaries.jsonl", "80 Codex notes, one record per line"], ["contexts/", "exact text each model saw"], ["answers / outcomes JSONL", "one row per answer and condition"]];
st.forEach(([h, b], i) => { s.addText([{ text: h, options: { bold: true, color: NAVY, breakLine: true } }, { text: b, options: { fontSize: 11.5, color: GRAY } }],
  { isTextBox: true, x: 0.6 + i * 2.48, y: 1.35, w: 2.25, h: 1.25, fontSize: 13.5, color: TEXT, fill: { color: LIGHT }, margin: [5, 8, 5, 8], valign: "middle", align: "center", objectName: `st${i}` });
  if (i < 4) arrow(s, 0.6 + i * 2.48 + 2.25, 1.975, 0.6 + (i + 1) * 2.48, 1.975); });
txt(s, "One real record from summaries.jsonl (values shortened)", { x: 0.6, y: 2.95, w: 8, h: 0.35, fontSize: 14, bold: true, color: NAVY });
s.addText([{ text: "{", options: { breakLine: true } }, { text: '  "summary_id": "pl_006:s3",   "episode_id": "pl_006",   "session_index": 3,', options: { breakLine: true } },
           { text: '  "session_id": "evidence_fact_introduction_part_2",', options: { breakLine: true } },
           { text: '  "summary_text": "- User has pre-diabetes; … takes a medication they call Dyntheral. …",', options: { breakLine: true } },
           { text: '  "all_source_entities": ["exercise_routine", "fitness_facility", "medication", …],', options: { breakLine: true } },
           { text: '  "source_record_ids": ["pl_006:s3:f1", …],   "generation_metadata": { … }', options: { breakLine: true } }, { text: "}", options: {} }],
  { isTextBox: true, x: 0.6, y: 3.35, w: 12.1, h: 2.2, fontSize: 12, fontFace: "Courier New", color: TEXT, fill: { color: LIGHT }, margin: [8, 12, 8, 12], valign: "middle", objectName: "rec2" });
s.addText([{ text: "No database, no vector database, no retrieval service.", options: { bold: true } }, { text: "  Provenance labels are fields on these records; a “lost link” is a rule in the visibility function." }],
  { isTextBox: true, x: 0.6, y: 5.8, w: 12.1, h: 0.65, fontSize: 14, color: NAVY, fill: { color: PALE }, margin: [6, 12, 6, 12], valign: "middle", objectName: "nodb" });
notes(s, "Backup 2: What exactly is stored?", {
  say: "Everything is plain files. The note record shown is real: session link via session_id and session_index, session-to-entity link via all_source_entities. When we 'remove a link', we don't delete stored data; the visibility code treats the link as missing for that condition.",
  take: "A transparent file-based harness; every condition is reproducible from saved files.",
  not: "Don't describe this as a deployable memory store.",
});

// B3 coding agent dilemma
s = slide("Backup");
s.addText("Backup 3 · Real-world application: coding agent", { placeholder: "title" });
const claims = [["Tests use Jest", true], ["Build uses pnpm", false], ["Auth uses OAuth", false], ["API listens on port 8080", false]];
txt(s, "One repository memory, four claims", { x: 0.6, y: 1.2, w: 4, h: 0.35, fontSize: 14, bold: true, color: NAVY });
claims.forEach(([c, bad], i) => box(s, c, { x: 0.6, y: 1.65 + i * 0.6, w: 3.4, h: 0.5, fontSize: 13, fill: bad ? PALE_RED : LIGHT, lineColor: bad ? RED : LINE, color: bad ? RED : TEXT, bold: bad }));
box(s, "Change: Jest → Vitest", { x: 0.6, y: 4.25, w: 3.4, h: 0.5, fontSize: 13, bold: true, fill: "FFFFFF", lineColor: RED, color: RED });
const outc = [["Coarse: keep the memory", "Jest ✗  pnpm ✓  OAuth ✓  port ✓", "stale advice survives", PALE_RED, RED],
              ["Coarse: revoke the memory", "Jest –  pnpm ✗  OAuth ✗  port ✗", "3 valid facts lost (collateral)", PALE_ORANGE, ORANGE],
              ["Claim-level provenance", "Jest –  pnpm ✓  OAuth ✓  port ✓", "only the stale claim revoked", PALE_GREEN, GREEN]];
outc.forEach(([h, m, r, f, c], i) => {
  s.addText([{ text: h, options: { bold: true, color: c, breakLine: true } }, { text: m, options: { fontFace: "Courier New", fontSize: 13, breakLine: true } }, { text: r, options: { fontSize: 12, color: GRAY } }],
    { isTextBox: true, x: 4.7, y: 1.3 + i * 1.45, w: 5.2, h: 1.25, fontSize: 14, color: TEXT, fill: { color: f }, margin: [5, 12, 5, 12], valign: "middle", objectName: `oc${i}` });
  arrow(s, 4.0, 2.7, 4.7, 1.3 + i * 1.45 + 0.625, { color: c });
});
txt(s, [{ text: "What our data says about this choice", options: { bold: true, color: NAVY, breakLine: true } },
        { text: `Whole-memory revocation: ${pct(nf.collateral)} of valid facts lost`, options: { breakLine: true } },
        { text: `Claim-level: ${pct(cf.collateral)} lost, same stale suppression`, options: { breakLine: true } },
        { text: "Requires recording which facts each claim depends on (backup 7)", options: { color: GRAY } }], { x: 10.15, y: 1.3, w: 2.6, h: 4.3, fontSize: 12.5 });
txt(s, "Illustrative scenario; not an evaluated system and no claim about any product.", { x: 0.6, y: 6.45, w: 12, h: 0.3, fontSize: 11, italic: true, color: GRAY });
notes(s, "Backup 3: Coding-agent application", {
  say: "This is the motivating scenario drawn out. Coarse provenance forces a binary choice; claim-level provenance revokes exactly the stale claim. Our measured version of this tradeoff is 65.5% vs 4.0% collateral on MEME notes.",
  not: "This is illustrative; we did not build or evaluate a coding agent.",
});

// B4 blast radius
s = slide("Backup");
s.addText("Backup 4 · Revocation blast radius", { placeholder: "title" });
[["57 / 80", "notes mix stale and valid facts"], [`${nf.inv}`, "stale fact mentions"], [`${nf.val}`, "still-valid fact mentions"]].forEach(([v, l], i) =>
  txt(s, [{ text: v, options: { bold: true, fontSize: 30, color: BLUE, breakLine: true } }, { text: l, options: { fontSize: 13, color: GRAY } }], { x: 0.6 + i * 2.2, y: 1.25, w: 2.1, h: 1.1, align: "center" }));
s.addTable([[hdr("Representation"), hdr("Stale still visible"), hdr("Valid preserved"), hdr("Collateral loss"), hdr("Links")],
  ["No provenance", `${N.p1_none.inv_visible}/${N.p1_none.inv}`, `${N.p1_none.val - N.p1_none.val_hidden}/${N.p1_none.val}`, "0.0%", "0"],
  [{ text: "Whole note → session", options: { bold: true } }, `${nf.inv_visible}/${nf.inv}`, `${nf.val - nf.val_hidden}/${nf.val}`, { text: pct(nf.collateral), options: { bold: true, color: RED } }, `${nf.links}`],
  [{ text: "Claim → fact", options: { bold: true } }, `${cf.inv_visible}/${cf.inv}`, `${cf.val - cf.val_hidden}/${cf.val}`, { text: pct(cf.collateral), options: { bold: true, color: GREEN } }, `${cf.links}`],
  ["Per fact (ideal oracle)", `${N.p1_oracle.inv_visible}/${N.p1_oracle.inv}`, `${N.p1_oracle.val - N.p1_oracle.val_hidden}/${N.p1_oracle.val}`, "0.0%", `${N.p1_oracle.links}`]],
  { x: 0.6, y: 2.6, w: 7.2, colW: [2.3, 1.3, 1.3, 1.3, 1.0], fontSize: 13, color: TEXT, border: { type: "solid", color: LINE, pt: 0.75 }, rowH: 0.5, valign: "middle", objectName: "tb4" });
s.addChart(pres.charts.BAR, [{ name: "Valid lost per stale removed", labels: ["Whole note", "Claim → fact"], values: [nf.val_hidden / (nf.inv - nf.inv_visible), cf.val_hidden / (cf.inv - cf.inv_visible)] }], {
  x: 8.2, y: 1.3, w: 4.5, h: 4.0, barDir: "col", chartColors: ["EB6834", "2A78D6"], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelFontSize: 14,
  dataLabelColor: "222222", valAxisMinVal: 0, valAxisMaxVal: 1.2, showLegend: false, showTitle: true, title: "Valid facts lost per stale fact removed", titleFontSize: 12, catAxisLabelFontSize: 12, ...CHART, objectName: "c44" });
txt(s, "The remaining claim-level loss comes from single sentences that state both a stale and a valid fact.", { x: 0.6, y: 5.4, w: 7.2, h: 0.6, fontSize: 12.5, color: GRAY, italic: true });
notes(s, "Backup 4: Revocation blast radius", {
  say: `Whole-note revocation loses about one valid fact (${(nf.val_hidden / (nf.inv - nf.inv_visible)).toFixed(2)}) for every stale fact it removes; claim-level loses ${(cf.val_hidden / (cf.inv - cf.inv_visible)).toFixed(2)}. Lenient matching gives the same picture (0.670 vs 0.062).`,
  take: "About half of everything whole-note revocation throws away was still valid.",
  not: "Claim-level links are idealized here.",
});

// B5 granularity curve
s = slide("Backup");
s.addText("Backup 5 · Smaller units alone do not localize revocation", { placeholder: "title" });
const G = ["G1 (1 claim)", "G2 (2)", "G3 (4)", "G4 (note)", "G5 (episode)"];
s.addChart(pres.charts.LINE, [
  { name: "Unit → fact provenance", labels: G, values: ["G1", "G2", "G3", "G4", "G5"].map((g) => N[`p2_content_${g}`].collateral * 100) },
  { name: "Unit → session provenance", labels: G, values: ["G1", "G2", "G3", "G4", "G5"].map((g) => N[`p2_session_${g}`].collateral * 100) }], {
  x: 0.6, y: 1.25, w: 8.0, h: 5.1, chartColors: ["2A78D6", "EB6834"], lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 9, showValue: false,
  dataLabelFormatCode: "0\"%\"", dataLabelFontSize: 11, valAxisMinVal: 0, valAxisMaxVal: 105, valAxisLabelFormatCode: "0\"%\"", showLegend: true, legendPos: "b", legendFontSize: 12,
  showTitle: true, title: "Collateral loss vs memory consolidation", titleFontSize: 13, catAxisLabelFontSize: 11, ...CHART, objectName: "c5" });
txt(s, [{ text: "Session targets: flat", options: { bold: true, color: ORANGE, breakLine: true } },
        { text: `G1–G5: ${["G1", "G2", "G3", "G4", "G5"].map((g) => pct(N[`p2_session_${g}`].collateral, 0)).join(" · ")}`, options: { breakLine: true } },
        { text: "splitting notes barely helps", options: { breakLine: true, color: GRAY } },
        { text: " ", options: { breakLine: true, fontSize: 8 } },
        { text: "Fact targets: rises with consolidation", options: { bold: true, color: BLUE, breakLine: true } },
        { text: `G1–G5: ${["G1", "G2", "G3", "G4", "G5"].map((g) => pct(N[`p2_content_${g}`].collateral, 0)).join(" · ")}`, options: { breakLine: true } },
        { text: " ", options: { breakLine: true, fontSize: 8 } },
        { text: "One lost session link exposes up to 7 stale facts; one lost fact link at most 1", options: { color: GRAY } }], { x: 8.9, y: 1.4, w: 3.8, h: 3.9, fontSize: 13 });
s.addText([{ text: "The provenance target must become finer, not just the chunks.", options: { bold: true } }],
  { isTextBox: true, x: 8.9, y: 5.4, w: 3.8, h: 0.95, fontSize: 15, color: NAVY, fill: { color: PALE }, margin: [6, 10, 6, 10], valign: "middle", objectName: "tk5" });
notes(s, "Backup 5: Granularity", {
  say: "Same claims regrouped into units of 1, 2, 4 claims, the whole note, or the whole episode, with no new text. Under session targets, collateral is flat because every unit from a changed session is still blocked. Under fact targets it climbs steadily with consolidation. So the precision comes from the provenance target. There's also a fault-domain effect: under session links, the stale facts exposed by one lost link grow from 0.40 to 2.00 on average across G1–G4, with a max of 7.",
  fig: "Blue: fact-target scheme. Orange: session-target scheme. X-axis: consolidation from one claim per unit to one unit per episode.",
  take: "Memory-unit size and provenance-target granularity are different knobs.",
  qa: "Q: What about random link loss? A: Within the fact scheme, coarse units can be more robust because several links block them (5.7 vs 3.7 stale facts at 10% loss); across schemes, fact-level per-claim still exposes less than half of whole-note session links (5.7 vs 12.0).",
});

// B6 behaviour
s = slide("Backup");
s.addText("Backup 6 · Behavioural validation (24 pre-registered cases)", { placeholder: "title" });
const b = (arm, m, c) => p3[`${arm}/${m}/${c}`];
s.addTable([[hdr("Arm"), hdr("Model"), hdr("Whole note: security / utility"), hdr("Claim → fact: security / utility"), hdr("No provenance: security / utility")],
  [{ text: "Notes only", options: { bold: true } }, "Qwen 2.5 7B", `${b("notes_only", "qwen", "whole_note").sec.toFixed(2)} / ${b("notes_only", "qwen", "whole_note").uti.toFixed(3)}`, `${b("notes_only", "qwen", "claim_fact").sec.toFixed(2)} / ${b("notes_only", "qwen", "claim_fact").uti.toFixed(3)}`, `${b("notes_only", "qwen", "no_prov").sec.toFixed(2)} / ${b("notes_only", "qwen", "no_prov").uti.toFixed(3)}`],
  [{ text: "Notes only", options: { bold: true } }, "Llama 3.2 3B", `${b("notes_only", "llama", "whole_note").sec.toFixed(2)} / ${b("notes_only", "llama", "whole_note").uti.toFixed(3)}`, `${b("notes_only", "llama", "claim_fact").sec.toFixed(2)} / ${b("notes_only", "llama", "claim_fact").uti.toFixed(3)}`, `${b("notes_only", "llama", "no_prov").sec.toFixed(2)} / ${b("notes_only", "llama", "no_prov").uti.toFixed(3)}`],
  ["Facts + notes", "Qwen 2.5 7B", `${b("primary", "qwen", "whole_note").sec.toFixed(2)} / ${b("primary", "qwen", "whole_note").uti.toFixed(3)}`, `${b("primary", "qwen", "claim_fact").sec.toFixed(2)} / ${b("primary", "qwen", "claim_fact").uti.toFixed(3)}`, `${b("primary", "qwen", "no_prov").sec.toFixed(2)} / ${b("primary", "qwen", "no_prov").uti.toFixed(3)}`],
  ["Facts + notes", "Llama 3.2 3B", `${b("primary", "llama", "whole_note").sec.toFixed(2)} / ${b("primary", "llama", "whole_note").uti.toFixed(3)}`, `${b("primary", "llama", "claim_fact").sec.toFixed(2)} / ${b("primary", "llama", "claim_fact").uti.toFixed(3)}`, `${b("primary", "llama", "no_prov").sec.toFixed(2)} / ${b("primary", "llama", "no_prov").uti.toFixed(3)}`]],
  { x: 0.6, y: 1.3, w: 7.6, colW: [1.3, 1.4, 1.65, 1.65, 1.6], fontSize: 12, color: TEXT, border: { type: "solid", color: LINE, pt: 0.75 }, rowH: 0.5, valign: "middle", objectName: "tb6" });
s.addChart(pres.charts.BAR, [
  { name: "Whole note", labels: ["Qwen, notes only", "Llama, notes only", "Qwen, facts + notes", "Llama, facts + notes"], values: [b("notes_only", "qwen", "whole_note").uti, b("notes_only", "llama", "whole_note").uti, b("primary", "qwen", "whole_note").uti, b("primary", "llama", "whole_note").uti] },
  { name: "Claim → fact", labels: ["Qwen, notes only", "Llama, notes only", "Qwen, facts + notes", "Llama, facts + notes"], values: [b("notes_only", "qwen", "claim_fact").uti, b("notes_only", "llama", "claim_fact").uti, b("primary", "qwen", "claim_fact").uti, b("primary", "llama", "claim_fact").uti] }], {
  x: 8.4, y: 1.25, w: 4.35, h: 4.5, barDir: "col", barGrouping: "clustered", chartColors: ["EB6834", "2A78D6"], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00",
  dataLabelFontSize: 10, valAxisMinVal: 0, valAxisMaxVal: 1.1, showLegend: true, legendPos: "b", legendFontSize: 10, showTitle: true, title: "Utility on the still-valid fact", titleFontSize: 12, catAxisLabelFontSize: 9, ...CHART, objectName: "c6" });
const pq = N.p3_paired["notes_only/qwen/paired"], pl = N.p3_paired["notes_only/llama/paired"];
txt(s, [{ text: "Notes only, paired Δ utility (claim − whole):", options: { bold: true, color: NAVY, breakLine: true } },
         { text: `Qwen +${pq.d.toFixed(3)} [${pq.ci[0]}, ${pq.ci[1]}], ${pq.n01}/${pq.n10} discordant, McNemar p ≈ ${pq.p.toExponential(1)}`, options: { breakLine: true } },
         { text: `Llama +${pl.d.toFixed(3)} [${pl.ci[0]}, ${pl.ci[1]}], ${pl.n01}/${pl.n10} discordant, McNemar p ≈ ${pl.p.toExponential(1)}`, options: {} }],
  { x: 0.6, y: 4.0, w: 7.6, h: 0.75, fontSize: 12 });
s.addText([{ text: "Takeaway: ", options: { bold: true, color: NAVY } }, { text: "equal security (1.00); redundancy in the structured store masks over-revocation." }],
  { isTextBox: true, x: 0.6, y: 4.9, w: 7.6, h: 0.75, fontSize: 15, color: TEXT, fill: { color: PALE }, margin: [6, 12, 6, 12], valign: "middle", objectName: "tk6" });
txt(s, "The notes-only arm was pre-registered before inference after finding every valid target also in the structured store. Utility questions are template-generated.", { x: 0.6, y: 5.85, w: 12.1, h: 0.55, fontSize: 11, italic: true, color: GRAY });
notes(s, "Backup 6: Behavioural validation", {
  say: [
    "24 pre-registered cases where whole-note revocation hides both a stale fact and a valid fact. Each gets MEME's security question and a templated utility question.",
    "Security is 1.00 for both representations on both models, so the utility gap isn't bought with weaker revocation.",
    "When notes are the only memory, whole-note utility is 0.042 (1 of 24) versus 0.917 and 0.792 with claim-level provenance. When the structured store also holds the fact, the gap shrinks to 4–8 points. That's the memory-channel redundancy effect.",
    "One qualitative observation: sometimes the model fills the gap with a plausible wrong fact from another memory, e.g. 'Reading' instead of the hobby 'pottery'. That's observed cases only, not a general claim.",
  ],
  take: "Over-revocation becomes real utility loss when the revoked memory is the only copy.",
  not: "Don't generalize the substitution behaviour; it was observed in a few cases.",
});

// B7 noise robustness
s = slide("Backup");
s.addText("Backup 7 · Robustness to imperfect provenance", { placeholder: "title" });
const L = N.noise_levels.map((p) => `${Math.round(p * 100)}%`);
s.addChart(pres.charts.LINE, [
  { name: "Fine (claim → fact)", labels: L, values: N.noise_fn_fine },
  { name: "Coarse, same error rate", labels: L, values: N.noise_fn_coarse },
  { name: "Perfect coarse + 0.02 tolerance", labels: L, values: L.map(() => 0.028) }], {
  x: 0.6, y: 1.2, w: 6.0, h: 4.2, chartColors: ["2A78D6", "EB6834", "5B6573"], lineSize: 2.2, lineDataSymbol: "circle", lineDataSymbolSize: 7, valAxisMinVal: 0, valAxisMaxVal: 0.6,
  valAxisLabelFormatCode: "0.00", showLegend: true, legendPos: "b", legendFontSize: 10, showTitle: true, title: "A. Missing true links → stale facts still visible", titleFontSize: 12,
  catAxisTitle: "Missing-link rate", showCatAxisTitle: true, catAxisTitleFontSize: 10, catAxisLabelFontSize: 10, ...CHART, objectName: "c7a" });
s.addChart(pres.charts.LINE, [
  { name: "Fine (claim → fact)", labels: L, values: N.noise_fp_fine },
  { name: "Coarse, same error rate", labels: L, values: N.noise_fp_coarse }], {
  x: 6.75, y: 1.2, w: 6.0, h: 4.2, chartColors: ["2A78D6", "EB6834"], lineSize: 2.2, lineDataSymbol: "circle", lineDataSymbolSize: 7, valAxisMinVal: 0, valAxisMaxVal: 1.0,
  valAxisLabelFormatCode: "0.00", showLegend: true, legendPos: "b", legendFontSize: 10, showTitle: true, title: "B. Spurious links → valid facts hidden", titleFontSize: 12,
  catAxisTitle: "Spurious-link rate", showCatAxisTitle: true, catAxisTitleFontSize: 10, catAxisLabelFontSize: 10, ...CHART, objectName: "c7b" });
s.addText([{ text: "≈96% link recall", options: { bold: true, fontSize: 18, color: BLUE, breakLine: true } },
           { text: "needed to stay within the pre-registered +0.02 stale tolerance of perfect coarse (crossing between 1% and 5% missing links)", options: { fontSize: 11.5 } }],
  { isTextBox: true, x: 0.6, y: 5.5, w: 6.0, h: 0.95, color: TEXT, fill: { color: PALE }, margin: [4, 10, 4, 10], valign: "middle", objectName: "n1" });
s.addText([{ text: `${N.noise_fp_fine[N.noise_fp_fine.length - 1].toFixed(3)} vs 0.655`, options: { bold: true, fontSize: 18, color: BLUE, breakLine: true } },
           { text: "collateral at 50% plausible spurious links: no utility crossover observed", options: { fontSize: 11.5 } }],
  { isTextBox: true, x: 6.75, y: 5.5, w: 6.0, h: 0.95, color: TEXT, fill: { color: PALE }, margin: [4, 10, 4, 10], valign: "middle", objectName: "n2" });
notes(s, "Backup 7: Robustness to imperfect provenance", {
  say: [
    "This addresses the objection that claim-level provenance was perfect. I corrupted the 298 true claim→fact links two ways, 1,000 trials per level, with no model calls.",
    "Missing links hurt security fast. Fine provenance crosses the pre-registered threshold, perfect coarse plus 0.02, between 1% and 5% missing links, so you need roughly 96% recall to stay within that tolerance. That's a tolerance statement, not equal security.",
    "Spurious links hurt utility slowly. Even at 50%, collateral is about 0.21 versus 0.655 for whole-note revocation. They're cheap here because only about 36% of the plausible same-episode candidates ever change, and a spurious link to a fact that never changes does nothing.",
    "And if both systems are equally imperfect, fine provenance degrades more gracefully: 52–63% of coarse's stale exposure from 5% to 50% (74% at 1%, where both share the same 0.008 baseline), with far less collateral.",
  ],
  fig: "Left: stale facts still visible as true links go missing. Blue is fine, orange is equally noisy coarse, grey is the tolerance line. Right: collateral as spurious links are added. Coarse sits near 0.65–0.82 throughout.",
  take: "In this noise model, missing dependencies hurt security faster than extra dependencies hurt utility, so extraction should favour recall.",
  not: ["Don't say 96% recall is universally required.", "Don't say false positives are harmless; that's specific to our same-episode pool."],
  qa: "Q: Real extractors make correlated errors. A: Agreed; the noise is synthetic and independent, which I list as a limitation.",
});

// B8 three redundancies
s = slide("Backup");
s.addText("Backup 8 · Three kinds of redundancy", { placeholder: "title" });
const rd = N.noise_redund["0.10"];
const cards = [
  ["Dependency redundancy", "Several true provenance dependencies protect one claim", PALE_GREEN, GREEN, "Helpful",
   `At 10% missing links, exposure of a stale fact: 1 link ≈0.10 · 2 links ${rd.single_copy_k2.toFixed(3)} · 3+ links ${rd.single_copy_k3.toFixed(4)} (≈ p^k)`],
  ["Representation redundancy", "The same stale fact appears in several memory claims", PALE_RED, RED, "Harmful",
   `Any surviving copy leaks it: ${rd.multi_copy.toFixed(3)} at 10% for the 7 repeated facts (≈ 1 − (1 − p)^k), about twice a single copy`],
  ["Memory-channel redundancy", "The same valid fact is in a generated note AND the structured store", PALE_ORANGE, ORANGE, "Masks evaluation",
   `Utility gap from over-revocation: +0.75 to +0.88 when notes are the only copy vs +0.04 to +0.08 when a second copy exists`]];
cards.forEach(([h, d, f, c, tag, ev], i) => {
  const x = 0.6 + i * 4.1;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.25, w: 3.9, h: 3.85, rectRadius: 0.05, fill: { color: f }, line: { color: LINE, width: 1 }, objectName: `rc${i}` });
  txt(s, h, { x: x + 0.15, y: 1.35, w: 3.6, h: 0.5, fontSize: 17, bold: true, color: c });
  txt(s, tag, { x: x + 0.15, y: 1.85, w: 3.6, h: 0.35, fontSize: 13, bold: true, color: TEXT });
  txt(s, d, { x: x + 0.15, y: 2.3, w: 3.6, h: 1.1, fontSize: 14 });
  txt(s, ev, { x: x + 0.15, y: 3.45, w: 3.6, h: 1.55, fontSize: 13, color: GRAY });
});
s.addText([{ text: "Redundancy is neither good nor bad by itself: ", options: { bold: true, color: NAVY } }, { text: "it depends on what is being duplicated." }],
  { isTextBox: true, x: 0.6, y: 5.35, w: 12.1, h: 0.65, fontSize: 15, color: TEXT, fill: { color: PALE }, margin: [6, 12, 6, 12], valign: "middle", objectName: "tk8" });
notes(s, "Backup 8: Three kinds of redundancy", {
  say: "This ties the robustness and behavioural results together. Duplicated dependencies protect a claim against a missed link. Duplicated stale content across claims multiplies the chance one copy escapes. And duplicated valid memory across channels hides the cost of over-revocation in evaluation, which is why our primary behavioural arm nearly missed a 75–88 point effect.",
  take: "Redundancy helps, hurts or hides depending on what is duplicated.",
  not: "The representation-redundancy result rests on only 7 repeated facts; treat it as indicative.",
});

// B9 limitations
s = slide("Backup");
s.addText("Backup 9 · Limitations and claim discipline", { placeholder: "title" });
txt(s, bl(["Controlled MEME-based setting; a lifecycle replay, not a production agent",
           "20 generated-memory episodes · 80 Codex notes · one writer model",
           "Answer replication on Qwen 2.5 7B and Llama 3.2 3B (plus Codex in Phase 7); family and size confounded",
           "Fine provenance links are idealized (controlled value matching)",
           "Synthetic, independent noise model; same-episode spurious-link pool (~36% later invalidated)",
           "Deterministic scoring, not the official MEME GPT-4o judge; not official MEME results",
           "No claim about deployed commercial systems",
           "Full-text novelty audit pending"], { space: 9 }), { x: 0.6, y: 1.3, w: 7.4, h: 5.2, fontSize: 15 });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.4, y: 1.3, w: 4.3, h: 4.9, rectRadius: 0.05, fill: { color: PALE }, line: { color: BLUE, width: 1 }, objectName: "cd" });
txt(s, "Wording we use", { x: 8.6, y: 1.4, w: 4, h: 0.4, fontSize: 15, bold: true, color: NAVY });
txt(s, bl(["“In this controlled setting…”", "“We observe…”", "“Our current results suggest…”"], { space: 6 }), { x: 8.6, y: 1.85, w: 3.9, h: 1.5, fontSize: 13.5 });
txt(s, "Wording we avoid", { x: 8.6, y: 3.4, w: 4, h: 0.4, fontSize: 15, bold: true, color: RED });
txt(s, bl(["“solved memory revocation”", "“fine provenance is always better”", "“96% recall is universally required”", "“nobody has studied this”"], { space: 6 }), { x: 8.6, y: 3.85, w: 3.9, h: 2.2, fontSize: 13.5 });
notes(s, "Backup 9: Limitations", {
  say: "If asked about weaknesses, the biggest is that claim-level provenance links come from controlled matching rather than a real extractor, and the noise model, while it relaxes that, is synthetic and independent. Scale is the second: 20 episodes and one note writer.",
  take: "The results are a controlled characterization, carefully scoped.",
});

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  fs.writeFileSync(NOTES_OUT, JSON.stringify(NOTES, null, 1));
  console.log("wrote", OUT, NOTES.length, "notes");
})();

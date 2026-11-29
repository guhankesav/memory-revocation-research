// Weekly Research Notes (plain language, no hyphens or dashes). Outputs .docx and a matching .md.
const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, LevelFormat, BorderStyle } = require("docx");
const [, , DOCX, MD] = process.argv;

const NAVY = "1F2A44", BLUE = "2F6FB0", GRAY = "555F6D";

// Each section: [heading, [items]]. An item is either a plain sentence (paragraph) or {b: "bullet text"}.
const P = (t) => ({ p: t });
const B = (t) => ({ b: t });

const ENTRY = [
  ["Date", [P("Fill in on the day of the meeting.")]],
  ["Meeting number", [P("1")]],
  ["Research question this week", [
    P("When an AI assistant writes notes about a user, how can it safely update or forget those notes later, if it has lost track of where each note came from?"),
    P("This week I asked a smaller version of that question. If just one note loses the link to the conversation it came from, does old information sneak back into the answers? And if it does, can we find that missing link again just by reading the note?"),
  ]],
  ["How our setup works, in plain words", [
    B("We use MEME, a public test set with 100 practice episodes. Each episode is a series of five chats between a user and an assistant, plus questions with correct answers."),
    B("After each of the first four chats, an AI model (Codex) writes a short memory note about that chat, the way an assistant might jot down what it learned about you."),
    B("Each note gets a label saying where it came from. This label is called provenance or lineage."),
    B("In the fifth chat, something changes. For example, the user's health condition changes, or the user asks the assistant to forget something."),
    B("Our code follows the links like dominoes and blocks any note whose label points to something that changed. Then we ask the AI a question, using only the notes that were not blocked, and check whether it gives the old, outdated answer."),
    B("To test our idea, we remove one label at a time and see what goes wrong."),
  ]],
  ["What I completed since the last meeting", [
    B("Finished Phase 7. I compared three ways of labeling where a note came from: by each fact it mentions, by the conversation it came from, and by both together. I used the same 20 episodes and the same 80 notes as Phase 6, and I wrote down and saved the plan before running anything."),
    B("Tested three AI models as the question answerer: Codex, Qwen 2.5 7B, and Llama 3.2 3B. The Codex answers were reused from earlier, so no new Codex calls were needed. Qwen and Llama ran on my own laptop."),
    B("Built a first version of a recovery method, called ImplicitDependencyRecovery. It reads each note and guesses which notes secretly depend on a fact that changed, even when the label is missing."),
    B("Checked related papers (mostly their abstracts so far) to see what other researchers have already done."),
    B("Set up this shared folder: these notes, the papers folder, and the weekly slides."),
  ]],
  ["Main results", [
    B("When one note lost its link to its conversation, outdated answers on Absence questions went up by 15 points for Codex, 28 points for Qwen, and 26 points for Llama. All three increases are clearly above zero."),
    B("When the missing link belonged to the exact note holding the old value, the outdated answer rate was 0.46 for Codex, 0.85 for Qwen, and 0.81 for Llama."),
    B("When a note lost one smaller link (to a single fact), nothing changed. The note still had other links that kept it blocked."),
    B("The recovery method found 57 of the 60 hidden links (95 percent) and wrongly blocked only 1 of 20 harmless notes. After recovery, outdated Absence answers dropped to zero for all three models."),
    B("The planned decision check for Part 1 passed, so moving on to Part 2 was justified."),
  ]],
  ["Problems or surprises", [
    B("The recovery method picked exactly the same notes as a very simple check: does the note contain the old value word for word? So it does not beat the simple check yet. The notes in this dataset copy values almost exactly, which makes the test too easy."),
    B("Qwen and Llama repeat deleted information much more often than Codex. With no links at all, they leaked the deleted value in 70 percent of Deletion questions, compared with 5 percent for Codex. So Absence questions are not the only weak spot for the open models."),
    B("Codex ignores an outdated note more often when many notes are shown at once. I do not know why yet."),
    B("The Codex result was not a fresh test, because those answers already existed from Phase 6. Qwen and Llama were the fresh tests."),
    B("I could not find a paper called Compaction Laundering. I need the exact citation."),
    B("The official MEME setup (the OpenAI API plus their GPT 4o grader) still cannot run, because I do not have an API key."),
  ]],
  ["Decisions made during meeting", [P("Fill in during the meeting.")]],
  ["Tasks for next week", [
    B("Write and save the plan for Phase 8: a harder test where notes reword, summarize, combine, or infer things, so the old value is no longer copied word for word."),
    B("Try simple methods first: exact match, word match, BM25 search, embeddings, and matching a note back to the conversation it most likely came from."),
    B("Choose my top three papers. Fully read AfterDeleteBench, MemoRepair, and Execution State Unlearning."),
    B("Download the AMU paper by hand and find the Compaction Laundering citation."),
    B("Optional: let Qwen write its own notes and check how often they keep values that later become outdated."),
    B("Optional: a small test where the AI updates its own memory after the change, to compare with our lineage gate."),
  ]],
  ["Papers discussed", [
    B("Lineage Aware Memory Governance (AMU), IEEE Access 2026. This is the system we reproduced in Phase 1."),
    B("MEME. This is our dataset."),
    B("AfterDeleteBench, MemoRepair, and Execution State Unlearning. These are the closest work to ours, but they all assume the links are already recorded."),
    B("Memory Provenance Laundering and MemLeak. These show that rewriting memory can lose or leak where it came from."),
    B("AgentPoison and MINJA. These show that an AI agent's memory can be attacked."),
    B("The full list with PDFs is in Papers/README.md."),
  ]],
  ["Changes to research direction", [
    B("Before, the question was: is missing lineage a problem? Phases 5, 6, and 7 say yes."),
    B("Now the question is: can we find a missing link again after the original words are gone?"),
    B("The MEME notes are too easy for that, so Phase 8 needs notes that do not copy the old value word for word."),
  ]],
  ["Important numbers to remember", [
    B("MEME dataset: 100 episodes (50 about personal life, 50 about software projects). Our controlled store: 2,334 facts, 344 links between facts, and 1,664 tested combinations of missing links."),
    B("Phase 5 (no AI involved): with about 79 percent of links kept, only about 71 percent of updates still worked. 339 of 344 single missing links broke at least one question. The system never blocked the wrong thing; it just failed to block old information."),
    B("Phase 6 (Codex notes, 20 episodes, 80 notes): the notes contained a value that later became outdated 97 percent of the time for Cascade, 96 percent for Absence, and 85 percent for Deletion. With no links at all, correct Absence answers dropped to 0.79 and outdated answers rose to 0.19."),
    B("Phase 7: one missing note to conversation link raised outdated Absence answers by 0.154 for Codex (range 0.08 to 0.23), 0.279 for Qwen (range 0.22 to 0.32), and 0.263 for Llama (range 0.20 to 0.31), out of 26 Absence questions."),
    B("Part 2: recall 0.95, precision 0.98, and 1 of 20 harmless notes wrongly blocked. This is exactly the same as the simple word for word check. Matching each note back to its conversation (tried after the fact) found all 60 links and wrongly blocked 2 of 20."),
    B("All AI results are early exploratory results, scored with simple text rules. They are not official MEME results."),
    B("Where the numbers come from: the results folders in the repository (phase7_provenance_granularity and implicit_dependency_recovery)."),
  ]],
];

const HOWTO = "How to use this document: copy the empty template at the end for each new meeting and put the newest meeting at the top. Keep it short and honest, and write down where every number came from.";

// ---------- markdown twin (numbered items instead of dash bullets)
let md = "# Independent Study\n## LLM Agent Memory Security and Revocation\n## Weekly Meeting Notes\n\n_" + HOWTO + "_\n\n# Meeting 1\n\n";
for (const [h, items] of ENTRY) {
  md += `### ${h}\n\n`;
  let n = 0;
  for (const it of items) md += it.p ? `${it.p}\n\n` : `${++n}. ${it.b}\n`;
  md += "\n";
}
md += "# Template for the next meeting\n\n" + ENTRY.map(([h]) => `### ${h}\n\n\n`).join("");
fs.writeFileSync(MD, md);

// ---------- docx
const kids = [];
const run = (t, o = {}) => new TextRun({ text: t, font: "Calibri", ...o });
kids.push(new Paragraph({ spacing: { after: 40 }, children: [run("Independent Study", { size: 26, color: GRAY })] }));
kids.push(new Paragraph({ heading: HeadingLevel.TITLE, children: [run("LLM Agent Memory Security and Revocation", { size: 40, bold: true, color: NAVY })] }));
kids.push(new Paragraph({ spacing: { after: 200 }, children: [run("Weekly Meeting Notes", { size: 30, color: BLUE })] }));
kids.push(new Paragraph({ spacing: { after: 240 },
  border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "C9D3E0", space: 8 } },
  children: [run(HOWTO, { italics: true, size: 21, color: GRAY })] }));

function section(title, entries, empty) {
  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [run(title)] }));
  for (const [h, items] of entries) {
    kids.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [run(h)] }));
    if (empty) {
      kids.push(new Paragraph({ numbering: { reference: "dots", level: 0 }, children: [run("", { size: 22 })] }));
      continue;
    }
    for (const it of items) {
      kids.push(it.p
        ? new Paragraph({ spacing: { after: 120, line: 300 }, children: [run(it.p, { size: 22 })] })
        : new Paragraph({ numbering: { reference: "dots", level: 0 }, spacing: { after: 100, line: 300 }, children: [run(it.b, { size: 22 })] }));
    }
  }
}
section("Meeting 1", ENTRY, false);
kids.push(new Paragraph({ pageBreakBefore: true, children: [] }));
section("Template for the next meeting", ENTRY, true);

const doc = new Document({
  creator: "Guhan Kesavasamy", title: "Weekly Research Notes",
  numbering: { config: [{ reference: "dots", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  styles: {
    default: { document: { run: { font: "Calibri", size: 22 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", run: { font: "Calibri", size: 40, bold: true, color: NAVY }, paragraph: { spacing: { before: 0, after: 60 }, keepNext: true } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 32, bold: true, color: NAVY },
        paragraph: { spacing: { before: 360, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 25, bold: true, color: BLUE },
        paragraph: { spacing: { before: 240, after: 80 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  sections: [{ properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } }, children: kids }],
});
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(DOCX, buf); console.log("ok"); });

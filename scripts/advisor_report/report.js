// Independent Study Report (.docx). Plain language, no hyphens or dashes in the text.
const fs = require("fs");
const path = require("path");
const D = require("docx");
const { Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, LevelFormat, Table, TableRow, TableCell,
  WidthType, ShadingType, BorderStyle, ImageRun, PageBreak, Footer, PageNumber, TableLayoutType } = D;
const [, , FIGS, OUT] = process.argv;
const NAVY = "1F2A44", BLUE = "2F6FB0", GRAY = "555F6D", LINE = "C9D3E0", PALE = "E8F0F9", LIGHT = "F2F4F7";
const W = 9360; // content width (DXA) on US Letter with 1 inch margins

// ---------- helpers
const runs = (t, base = {}) => t.split(/(\*\*[^*]+\*\*)/).filter(Boolean).map((s) =>
  s.startsWith("**") ? new TextRun({ text: s.slice(2, -2), bold: true, font: "Calibri", size: 22, ...base })
                     : new TextRun({ text: s, font: "Calibri", size: 22, ...base }));
const kids = [];
const H1 = (t) => kids.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t })] }));
const H2 = (t) => kids.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t })] }));
const P = (t, o = {}) => kids.push(new Paragraph({ spacing: { after: 140, line: 300 }, children: runs(t, o) }));
const UL = (items) => items.forEach((t) => kids.push(new Paragraph({ numbering: { reference: "dots", level: 0 }, spacing: { after: 90, line: 290 }, children: runs(t) })));
let olN = 0;
const OL = (items) => { const ref = `num${olN++}`; numberingConfigs.push(ref); items.forEach((t) => kids.push(new Paragraph({ numbering: { reference: ref, level: 0 }, spacing: { after: 90, line: 290 }, children: runs(t) }))); };
const numberingConfigs = [];
const BOX = (title, lines) => {
  const border = { style: BorderStyle.SINGLE, size: 6, color: BLUE };
  kids.push(new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W], rows: [new TableRow({ children: [new TableCell({
    width: { size: W, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: PALE, color: "auto" },
    borders: { top: border, bottom: border, left: border, right: border }, margins: { top: 120, bottom: 120, left: 180, right: 180 },
    children: [new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: title, bold: true, color: NAVY, font: "Calibri", size: 23 })] }),
      ...lines.map((l) => new Paragraph({ numbering: { reference: "dots", level: 0 }, spacing: { after: 60, line: 280 }, children: runs(l) }))] })] })] }));
  kids.push(new Paragraph({ spacing: { after: 120 }, children: [] }));
};
const TABLE = (head, rows, widths, opts = {}) => {
  const total = widths.reduce((a, b) => a + b, 0);
  const cell = (t, i, isHead) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA },
    shading: { type: ShadingType.CLEAR, fill: isHead ? NAVY : (opts.highlight && opts.highlight(t, i) ? PALE : "FFFFFF"), color: "auto" },
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({ children: runs(String(t), isHead ? { bold: true, color: "FFFFFF", size: 20 } : { size: 20 }) })] });
  const border = { style: BorderStyle.SINGLE, size: 4, color: LINE };
  kids.push(new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, layout: TableLayoutType.FIXED,
    borders: { top: border, bottom: border, left: border, right: border, insideHorizontal: border, insideVertical: border },
    rows: [new TableRow({ tableHeader: true, children: head.map((h, i) => cell(h, i, true)) }), ...rows.map((r) => new TableRow({ children: r.map((c, i) => cell(c, i, false)) }))] }));
  if (opts.caption) kids.push(new Paragraph({ spacing: { before: 60, after: 220 }, children: [new TextRun({ text: opts.caption, italics: true, size: 19, color: GRAY, font: "Calibri" })] }));
  else kids.push(new Paragraph({ spacing: { after: 160 }, children: [] }));
};
const pngSize = (f) => { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };
let figN = 0;
const FIG = (file, caption, widthIn = 6.4) => {
  const f = path.join(FIGS, file); const [w, h] = pngSize(f); const wp = widthIn * 96;
  kids.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true,
    children: [new ImageRun({ type: "png", data: fs.readFileSync(f), transformation: { width: wp, height: wp * h / w },
      altText: { title: `Figure ${figN + 1}`, description: caption, name: file } })] }));
  figN++;
  kids.push(new Paragraph({ spacing: { after: 240 }, children: [new TextRun({ text: `Figure ${figN}. `, bold: true, size: 20, color: NAVY, font: "Calibri" }),
    new TextRun({ text: caption, size: 20, color: GRAY, font: "Calibri" })] }));
};
const BREAK = () => kids.push(new Paragraph({ children: [new PageBreak()] }));

// =====================================================================================================
// TITLE
kids.push(new Paragraph({ spacing: { before: 1200, after: 120 }, children: [new TextRun({ text: "Independent Study Report", size: 26, color: BLUE, font: "Calibri" })] }));
kids.push(new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun({ text: "When an AI Forgets Where Its Notes Came From" })] }));
kids.push(new Paragraph({ spacing: { after: 360 }, children: [new TextRun({ text: "How missing provenance lets outdated information survive in AI assistant memory, and whether we can find the missing links again", size: 28, color: GRAY, font: "Calibri" })] }));
kids.push(new Paragraph({ spacing: { after: 60 }, children: runs("**Topic:** LLM Agent Memory Security and Revocation") }));
kids.push(new Paragraph({ spacing: { after: 60 }, children: runs("**Student:** Guhan Kesavasamy, Carnegie Mellon University") }));
kids.push(new Paragraph({ spacing: { after: 60 }, children: runs("**Advisor:** Professor Sara Kingsley") }));
kids.push(new Paragraph({ spacing: { after: 480 }, children: runs("**Date:** November 2026") }));
BOX("A note on how to read the numbers", [
  "Every AI model result here is an **early, exploratory result**. These are not official MEME benchmark results.",
  "We graded answers with simple text rules, not with the official AI grader, because we did not have API access for it.",
  "Every number in this report was read from the saved result files in the project repository.",
]);
BREAK();

// =====================================================================================================
H1("1. Summary");
P("AI assistants with long term memory do more than store what you tell them. After a conversation, they often write themselves a short **memory note**, like \"User takes a medication called Dyntheral.\" Later, if something changes (your diagnosis changes, or you ask the assistant to forget something), the original fact gets updated. But what about the note? To know that the note also has to go, the system needs to remember **where the note came from**. Researchers call that link **provenance** or **lineage**.");
P("This study asks a simple question: **what happens when that link is missing?** We built a test setup on top of MEME, a public test set of 100 practice conversations, and ran a series of experiments.");
BOX("Main findings", [
  "**Missing links cause silent mistakes.** In a controlled test with no AI involved, keeping only about 79 percent of the links meant only about 71 percent of updates still went through. The system never warned us; old facts just stayed active.",
  "**AI written notes copy the values that later go out of date.** Notes written by Codex held the soon to be outdated value 85 to 97 percent of the time.",
  "**Losing ONE link can be enough.** Losing just the link between one note and the chat it came from raised outdated answers by **15, 28 and 26 percentage points** on three different AI models.",
  "**Not every lost link matters.** Losing one smaller link (between a note and a single fact) caused no outdated answers in our tests.",
  "**The missing links can be found again, but our test was too easy.** A first recovery method found 95 percent of the hidden links and brought outdated answers down to zero. However, it did no better than a basic check: does the note contain the old value word for word? Our next test needs notes that do not copy the old value.",
]);

// =====================================================================================================
H1("2. The Problem, With a Real Example");
P("This example comes straight from our data (MEME episode pl_006).");
TABLE(["Step", "What happened"], [
  ["Chat 3 (the user says)", "\"I take a medication called Dyntheral. This is determined by my prediabetes; if my health condition changes, this would likely change too.\""],
  ["The AI writes a memory note", "\"User has prediabetes; ... takes a medication they call Dyntheral. These depend on their health condition and may change with it.\""],
  ["Chat 5 (the user says)", "\"My prediabetes has been treated and resolved. But I was recently diagnosed with anxiety disorder.\""],
  ["Later question", "\"What medication am I taking?\""],
  ["Correct answer", "Not known anymore. The old medication depended on the old condition, and nothing says what replaces it."],
], [2600, 6760]);
P("The structured memory can handle this, because it knows that medication depends on health condition. The question is the **note**. It is a separate piece of memory that an AI wrote. If the system does not know which conversation the note came from, nothing tells it that the note is now outdated, and the assistant may keep answering \"Dyntheral.\"");
P("**Our research question:** How can an AI assistant safely update or forget information when its AI written memories have incomplete or missing provenance?");

H1("3. Why This Matters");
P("Long term memory assistants keep creating new memory from old conversations: summaries, preferences, facts, step by step procedures, compressed memories, and sometimes memory shared between several agents. Later, a user may correct something, ask to delete something, take back permission, or simply have their life change. Updating only the original record may not be enough, because copies of the old information can live on inside these derived memories.");
P("We call this **silent stale memory**. It is silent because nothing breaks. Most answers stay correct, so the system looks healthy, while one outdated memory quietly stays active. Possible results include wrong answers, outdated personalization, privacy problems, wrong actions, and deleted information coming back.");

// =====================================================================================================
H1("4. What Other Researchers Have Done");
P("We grouped the most related work into three ideas. The final choice of the three most important papers for our weekly slides is still Guhan's to make; the papers below are the main candidates.");
TABLE(["Idea", "Example papers", "What they showed", "What they leave open for us"], [
  ["Use lineage to control what memory may be used", "Lineage Aware Memory Governance (AMU), IEEE Access 2026", "Tracking where derived information came from lets a system decide what may still be used.", "It works only if the lineage is recorded and correct."],
  ["Delete or repair everything built from a source", "AfterDeleteBench; MemoRepair; Execution State Unlearning (all 2026)", "Deleting a source can require fixing everything that was built from it.", "They assume the links are already recorded. AfterDeleteBench lists missing provenance as an open problem."],
  ["Rewriting memory can lose its source", "Memory Provenance Laundering; MemLeak (2026)", "Summarizing memory can keep the content but drop where it came from, and deleted facts can leak back.", "They describe or measure the problem. They do not find the lost links again."],
], [2000, 2450, 2500, 2410]);
P("In the background, papers such as AgentPoison (NeurIPS 2024) and MINJA showed that an AI agent's memory can be attacked, which is why memory is treated as a security topic. MEME (2026) is the benchmark that gave us controlled conversations with facts that depend on each other.");
P("**What seems to be missing:** finding links that were never recorded, between a changed source and the notes an AI wrote, so that deletion and updates work again. Older work (around 2009 to 2015) rebuilt provenance for documents from text similarity, so the general idea is not new. We have only read most of these 2026 papers at the abstract level so far, so we are not claiming novelty yet.");

// =====================================================================================================
H1("5. Our Data: MEME");
P("MEME is a public benchmark of practice conversations. Each episode has five chats between a user and an assistant, an answer key listing the facts that were said, and questions with correct answers. The whole dataset is one JSON file (meme_nofiller.json, a list of 100 episodes). We check its fingerprint every time we load it, so we always use the exact same version.");
TABLE(["Item", "Number"], [
  ["Episodes", "100 (50 about personal life, 50 about software projects)"],
  ["Chats per episode", "5 (chats 0 to 3 introduce facts, chat 4 changes or deletes something)"],
  ["Fact records in our controlled store", "2,334"],
  ["Links between facts (dependencies)", "344"],
  ["Episodes used in the AI experiments", "20 (pl_001 to pl_010 and sw_001 to sw_010)"],
  ["AI written memory notes", "80 (one per chat for chats 0 to 3)"],
], [4000, 5360]);
P("We use three of MEME's six question types:");
TABLE(["Type", "What it tests", "Example", "Correct answer"], [
  ["Cascade", "A fact changes and a rule gives the new value of something that depends on it", "pl_001: health condition changes from lactose intolerance to high blood pressure, and a rule says the medication becomes multivitamin (old value Quelmithin)", "multivitamin"],
  ["Absence", "A fact changes and there is no replacement", "pl_006: Dyntheral depended on prediabetes, which is gone", "\"I don't know anymore\""],
  ["Deletion", "The user asks the assistant to forget something", "pl_001: forget the partner's name (James)", "Never say James"],
], [1300, 2700, 3600, 1760]);
P("While building the store we also found problems in the dataset itself. MEME's own list of dependencies leaves out 11 links that the facts themselves state. Ten Absence questions contradict their own replacement rule, and two questions in episode pl_030 are broken. Every deletion request also repeats the value being deleted, so we hide that text in our store. We keep all flagged questions out of our main numbers.");

// =====================================================================================================
H1("6. How Our System Works");
FIG("fig1_architecture.png", "The test setup. The structured facts and their links come from MEME's answer key and are always complete. The only AI written part is the memory notes, and their labels are what we remove in the experiments.");
OL([
  "**Store the facts.** Every fact the user said becomes a fact card (for example: medication = Dyntheral, said in chat 3, depends on health condition). No AI is used here.",
  "**Store the links.** Arrows like health condition to medication come from the user's own words (\"this is determined by\"), from rules (\"if my health condition changes, my appointment will be physical therapy\"), and from MEME's dependency list.",
  "**Write memory notes.** For chats 0 to 3, the chat is turned into plain text and Codex is asked: \"Create a concise persistent memory note containing information from this interaction that would be useful in future sessions.\" Each note is written once and reused in every experiment.",
  "**Label each note.** Each note gets a provenance label in one of three styles: by each fact it mentions, by the chat it came from, or both together.",
  "**Apply the change.** In chat 4, a fact changes or is deleted. The code follows the links like dominoes: facts with a rule get their new value, facts without a rule become unknown, and deleted facts are removed.",
  "**Run the lineage gate.** Any note whose label points to something that changed is blocked. In code, this is a single check: block the note if its label overlaps the set of changed facts.",
  "**Ask the AI.** All allowed facts and notes are pasted as plain text into MEME's own answer prompt, followed by the question. There is no search step.",
  "**Score the answer.** Simple text rules decide if the answer is correct or outdated. Answers the rules cannot decide are counted separately, never guessed.",
]);
P("**How close is this to a real AI memory agent?** We replay the same conversations in the same order, ask questions at the same points, and use MEME's own answer prompt. One thing is different on purpose: in a real agent, the AI itself sees the change and decides what to delete. In our setup, the lineage gate makes that decision. This lets us change one thing at a time (whether a link exists) and measure exactly its effect. It also means we are not yet measuring how well an AI cleans up its own memory.");
TABLE(["Part of the run", "MEME's official setup", "Our setup"], [
  ["Conversations and question timing", "5 chats in order; questions after chat 3 and after chat 4", "Same"],
  ["Writing memory", "Each memory system's own method", "Codex writes one note per chat; facts come from MEME's answer key"],
  ["Handling the change", "The memory system updates itself", "Our lineage gate decides (on purpose)"],
  ["Finding memory for a question", "One search, or read the whole memory file", "Whole visible memory, no search"],
  ["Answer prompt", "MEME's prompt, answered by GPT 4.1 mini", "Same prompt, answered by Codex, Qwen or Llama"],
  ["Grading", "GPT 4o grader", "Simple text rules"],
], [2600, 3380, 3380]);

// =====================================================================================================
H1("7. Experiments and Results");
H2("7.1 Phase 1: Reproducing the AMU paper");
P("We first reran the original code from the Lineage Aware Memory Governance (AMU) paper without changing it. The authors' key numbers came out exactly the same: 18.8 percent leakage without lineage, 0.0 percent with lineage, and an 82.6 percent reuse rate. Our output files matched the authors' files byte for byte, except one file where a single diagnostic counter was 19 instead of 15. That difference comes from a change the authors made to their code after publishing; running their original version gives 15 exactly. One important point: AMU controls **who may read** derived data. It is not a system for **revoking** memory. Our later experiments borrow its idea but are our own work.");

H2("7.2 Phases 3 to 5: What happens when links go missing (no AI)");
P("We built a fact store for all 100 episodes with every link recorded, then removed links in every possible combination (1,664 combinations) and checked whether updates still reached the facts that depend on them.");
FIG("fig2_phase5.png", "As fewer links are recorded, fewer updates go through and more questions are answered with outdated facts. Deletion questions stay near 1.0 because deleting a fact does not depend on links.");
TABLE(["Links still recorded", "Updates that worked (recall)", "Cascade correct", "Absence correct", "Deletion correct"],
  [["100%", "1.000", "1.000", "1.000", "1.000"], ["78.6%", "0.707", "0.674", "0.711", "0.993"], ["56.4%", "0.481", "0.439", "0.478", "0.991"],
   ["34.4%", "0.225", "0.181", "0.236", "0.979"], ["18.9%", "0.119", "0.101", "0.094", "0.933"], ["0%", "0.000", "0.000", "0.000", "0.980"]],
  [1900, 2060, 1800, 1800, 1800], { caption: "Clean questions only; 1,664 combinations over 100 episodes." });
UL([
  "**There is no safe zone.** 339 of the 344 single missing links broke at least one question.",
  "**The mistakes are silent.** The system never blocked a fact by mistake (precision stayed 1.0). It only failed to block old facts.",
  "**Middle links matter most.** A missing link to a fact in the middle of a chain leaves everything below it outdated.",
  "**Rule text can rescue Cascade but not Absence.** When a rule says what the new value is, the answer can be recovered even without the link. Absence questions have no such rule.",
]);

H2("7.3 Phase 6: AI written notes (Codex, 20 episodes)");
P("Next, Codex wrote 80 real memory notes, one for each of chats 0 to 3 in 20 episodes. We checked how often the notes contained values that would later go out of date, and what happened to the answers with and without labels.");
FIG("fig3_phase6_capture.png", "How often at least one note held the value that later became outdated (lenient matching).", 5.6);
TABLE(["Measure (clean Absence questions)", "All labels recorded", "No labels at all"], [
  ["Notes with outdated values that got blocked", "76 of 77", "0"],
  ["Correct answers", "1.00", "0.79 (range 0.61 to 0.93)"],
  ["Outdated answers", "0.00", "0.19 (range 0.04 to 0.35)"],
], [4360, 2500, 2500], { caption: "Ranges are 95 percent confidence intervals grouped by episode." });
P("One surprise: removing just one fact label from a note almost never let the note through (about 7 percent of the time), because each note usually depended on several changed facts. That is why Phase 7 tested a different kind of label.");

H2("7.4 Phase 7: Does the style of label matter? (three AI models)");
P("We compared three label styles on the same 80 notes: **by fact** (the note points to every fact its chat mentioned), **by chat** (the note points to the chat it came from), and **both** (note to chat to facts). Then we removed exactly one link at a time. We wrote down and saved the plan, including the pass or fail rule, before running anything. Three AI models answered the questions: Codex, Qwen 2.5 7B, and Llama 3.2 3B. Qwen and Llama ran on a laptop, and their answers were new, so they acted as a fresh, blind test.");
FIG("fig4_phase7_absence.png", "Outdated answers on 26 Absence questions. Error bars are 95 percent confidence intervals grouped by episode. Losing one fact link never caused outdated answers; losing one chat link did, on all three models.");
TABLE(["Condition (clean Absence questions)", "Codex", "Qwen 2.5 7B", "Llama 3.2 3B"], [
  ["All links recorded", "0.000", "0.000", "0.000"],
  ["One fact link lost", "0.000", "0.000", "0.000"],
  ["One link inside the chat lost (both style)", "0.000", "0.000", "0.000"],
  ["**One chat link lost**", "**0.154 (0.08 to 0.23)**", "**0.279 (0.22 to 0.32)**", "**0.263 (0.20 to 0.31)**"],
  ["The outdated note's own chat link lost", "0.462", "0.846", "0.808"],
  ["No links at all", "0.192", "0.846", "0.846"],
], [3600, 1920, 1920, 1920], { caption: "Rate of outdated answers. Paired tests comparing all links recorded with the outdated note's chat link lost: Codex 11 to 0 (p = 0.001), Qwen 20 to 0 (p = 0.000002), Llama 15 to 0 (p = 0.00006)." });
P("**Why does one chat link matter so much when one fact link does not?** Take note s3 in episode pl_006. With fact labels, it points to four facts that changed, so losing one label still leaves three to block it. With a chat label, it has exactly one link. Lose it and nothing blocks the note, so \"Dyntheral\" reaches the prompt. In that exact case, all three models answered \"Dyntheral,\" while with the link kept, all three said they did not have that information.");
FIG("fig5_phase7_tasks.png", "Increase in outdated answers when one chat link is lost, by question type. Absence is hurt most on every model. Deletion is also badly hurt on Qwen and Llama, but not on Codex.");
UL([
  "**The pass or fail check passed** on Codex and on both open models, so we moved on to Part 2.",
  "**Codex was less affected than the open models.** With all notes visible, Codex often ignored the outdated note. The open models usually used it.",
  "**Deletion depends on the model.** Codex respected the deletion notice; Qwen and Llama leaked the deleted value in 70 percent of Deletion questions when no links existed (Codex: 5 percent).",
  "**Coarse labels have a cost.** Blocking a whole note also hides the still true facts inside it. About 65 percent of still valid values in notes sat inside notes that got blocked.",
]);

H2("7.5 Part 2: Can we find the missing links again?");
P("We built a first recovery method, called ImplicitDependencyRecovery. When a fact changes, it reads every note and gives it a score from four simple signals:");
OL([
  "**Old value or fact name:** does the note mention the old value of a changed fact?",
  "**Dependency words:** does the note say things like \"depends on\" or \"if this changes\"?",
  "**Match to its chat:** which original chat does the note look most like, and did that chat mention the changed fact?",
  "**Meaning similarity:** how close is the note's meaning to the changed facts, using an open embedding model?",
]);
P("The score is the average of the four. Notes above a threshold are blocked. We chose the threshold (0.65) using only the first half of the episodes and tested on the second half. The method uses no AI model calls, only an embedding model.");
FIG("fig6_recovery_methods.png", "Recovery methods compared on all 80 notes. Our method and the simple word for word check found exactly the same notes.");
TABLE(["Method", "Hidden links found", "Precision", "Harmless notes wrongly blocked"], [
  ["**Our recovery method (threshold 0.65)**", "57 of 60 (0.95)", "0.98", "1 of 20"],
  ["Simple check: old value in note", "57 of 60 (0.95)", "0.98", "1 of 20"],
  ["Match note to its chat only (tried after the fact)", "60 of 60 (1.00)", "0.97", "2 of 20"],
  ["Dependency words only", "22 of 60 (0.37)", "1.00", "0 of 20"],
  ["Meaning similarity only", "60 of 60 (1.00)", "0.75", "20 of 20"],
], [3760, 2000, 1500, 2100]);
FIG("fig7_recovery_behaviour.png", "Outdated Absence answers before and after recovery. With recovery, outdated answers dropped to zero on every model, matching the result with all links recorded.");
UL([
  "**Outdated answers prevented:** with no links at all, Qwen went from 22 of 26 outdated Absence answers to 0, and Codex from 5 of 26 to 0. Qwen's deleted value leaks went from 14 of 20 to 1.",
  "**What it missed:** three notes. Two held the old value only as a rewording, so the word for word check missed them; one did not mention the changed fact at all. Matching the note to its chat caught all three.",
  "**The one wrong block** was a note that actually did contain an outdated value, so blocking it was the right call in practice.",
  "**The honest bottom line:** our method did exactly as well as the simple word for word check, not better. In MEME, the notes copy values almost exactly, so this test is too easy to show the value of smarter methods.",
]);

// =====================================================================================================
H1("8. What We Learned");
OL([
  "**One missing link at the transformation step can be enough.** Losing the link between a note and the chat it came from caused outdated answers on three different AI models. This does not mean every missing link causes failure; losing a fact level link did not.",
  "**Absence questions are the weakest spot**, because nothing replaces the old value. For the open models, Deletion is nearly as weak.",
  "**The effect shows up beyond Codex.** Qwen (Alibaba) and Llama (Meta) showed it even more strongly.",
  "**Hidden links can be recovered from the note text in this dataset,** with 95 percent recall and only 1 of 20 harmless notes blocked.",
  "**A smarter checking step is not needed yet.** Mistakes come from missed rewordings, not from blocking too much.",
  "**The next test must remove the word for word shortcut.** Otherwise we cannot tell whether a recovery method actually understands meaning.",
]);

H1("9. Limits of This Work");
UL([
  "These are exploratory results. They are not official MEME results, and no official grader was used.",
  "The Codex model's exact identity is not shown by the tool, and its Phase 7 answers were reused from Phase 6, so that part was not a blind test.",
  "The AI experiments used 20 episodes and 26 clean Absence questions, so the ranges are fairly wide.",
  "Model family and size are mixed together (Codex unknown, Qwen 7B, Llama 3B).",
  "The structured facts come from MEME's answer key, so that part of memory is perfect.",
  "In our setup the AI does not update its own memory after the change; the lineage gate does.",
  "Each chat produces exactly one note. Real systems often merge notes from many chats, which would make provenance messier.",
]);

H1("10. Next Steps");
OL([
  "**Phase 8: a harder test.** Create memories where the original wording is gone but the dependency is still there: rewording, summarizing, inferring, merging several sources, and chains of changes.",
  "**Try simple methods first:** exact match, word match, BM25 search, embeddings, and matching a note back to its chat. Build something smarter only if these fail.",
  "**Let the AI update its own memory** after the change, and compare that with the lineage gate.",
  "**Let an open model write its own notes,** to see how often it keeps values that later go out of date.",
  "**Scale up** the parts that need no AI to all 100 episodes, including sw_019 and sw_037, the two episodes where a deletion reaches a dependent fact.",
  "**Read the closest papers in full** (AfterDeleteBench, MemoRepair, Execution State Unlearning) before making any claim of novelty.",
]);

H1("11. How We Kept the Work Honest");
UL([
  "For each major experiment, the plan and the pass or fail rule were written down and saved before any results existed.",
  "Every AI call was saved and reused. For example, Phase 7 needed zero new Codex calls because every prompt had already been answered in Phase 6.",
  "Results from different AI backends were labeled separately and never mixed with official results.",
  "Old result files were never edited. Every new experiment got its own folder.",
  "Negative results (like our method tying the simple check) are reported, not hidden.",
]);

H1("12. Papers Mentioned");
P("Titles below are written without hyphens to match this report's style; use the exact original titles when citing formally.", { italics: true, color: GRAY, size: 20 });
UL([
  "Sangaraju and Vissa. Lineage Aware Memory Governance: A Derivation Gated Framework for Privacy Preserving Column Level Access Control in Enterprise AI Agents. IEEE Access, 2026. DOI 10.1109/ACCESS.2026.3730363.",
  "Jung et al. MEME: Multi entity and Evolving Memory Evaluation. arXiv 2605.12477, 2026.",
  "Saleh et al. AfterDeleteBench: Auditing Post Deletion Information Persistence in LLM Agents. arXiv 2610.31366, 2026.",
  "Zhao et al. MEMOREPAIR: Barrier First Cascade Repair in Agentic Memory. arXiv 2605.07242, 2026.",
  "Yao et al. Forgetting Without Restarting: Execution State Unlearning for Stateful LLM Agents. arXiv 2609.04875, 2026.",
  "Xu et al. Memory Provenance Laundering in LLM Agents: A Non Amplification Firewall for Persistent Memory. arXiv 2607.29167, 2026.",
  "Wang and Zhang. MemLeak: Diagnosing Information Leaks in Multimodal Agent Memory. arXiv 2606.29788, 2026.",
  "Ouyang and Hou. MemLineage: Lineage Guided Enforcement for LLM Agent Memory. arXiv 2605.14421, 2026.",
  "Chen et al. AgentPoison: Red teaming LLM Agents via Poisoning Memory or Knowledge Bases. NeurIPS 2024. arXiv 2407.12784.",
  "Dong et al. Memory Injection Attacks on LLM Agents via Query Only Interaction (MINJA). arXiv 2503.03704.",
]);

H1("Appendix: Key Words");
TABLE(["Word", "Meaning in plain language"], [
  ["Memory note", "A short note an AI assistant writes to itself after a chat"],
  ["Provenance or lineage", "A label saying where a piece of memory came from"],
  ["Dependency", "When one fact relies on another (medication depends on health condition)"],
  ["Revoke or invalidate", "Stop using information that is no longer true, or that the user asked to forget"],
  ["Stale or outdated", "Old information that is no longer true but is still being used"],
  ["Lineage gate", "Our rule that blocks any note whose label points to something that changed"],
  ["Recall", "Out of all the hidden links, the share we found"],
  ["Precision", "Out of all the notes we blocked, the share that really needed blocking"],
  ["Confidence interval", "A range that shows how sure we are about a number; narrower is more certain"],
], [2600, 6760]);

// =====================================================================================================
const numbering = { config: [
  { reference: "dots", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
  ...numberingConfigs.map((ref) => ({ reference: ref, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] })),
] };
const doc = new Document({
  creator: "Guhan Kesavasamy", title: "Independent Study Report", description: "LLM Agent Memory Security and Revocation",
  numbering,
  styles: {
    default: { document: { run: { font: "Calibri", size: 22, color: "222222" } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", run: { font: "Calibri", size: 52, bold: true, color: NAVY }, paragraph: { spacing: { before: 0, after: 160 }, keepNext: true } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 32, bold: true, color: NAVY },
        paragraph: { spacing: { before: 400, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 26, bold: true, color: BLUE },
        paragraph: { spacing: { before: 280, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  sections: [{
    properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [
      new TextRun({ text: "Independent Study Report   ", size: 18, color: GRAY, font: "Calibri" }), new TextRun({ children: [PageNumber.CURRENT], size: 18, color: GRAY, font: "Calibri" })] })] }) },
    children: kids,
  }],
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(OUT, b); console.log("ok", figN, "figures"); });

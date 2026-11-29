"""Report figures. Every number is read from the repository result files (no hand typed values).
Text on figures avoids hyphens and dashes on purpose (house style for this report)."""
import csv, json, sys
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

REPO = Path(sys.argv[1]); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
INK, MUTED, GRID, SURF = "#222222", "#5b6573", "#e3e7ed", "#ffffff"
MODEL = {"codex": ("Codex", "#2a78d6"), "qwen": ("Qwen 2.5 7B", "#eb6834"), "llama": ("Llama 3.2 3B", "#1baf7a")}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5, "axes.edgecolor": "#c9d3e0", "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.titleweight": "bold", "axes.titlesize": 12,
                     "axes.titlecolor": INK, "axes.spines.top": False, "axes.spines.right": False})
numbers = {}

def finish(fig, name):
    fig.tight_layout(); fig.savefig(OUT / name, dpi=200, facecolor=SURF); plt.close(fig)

def bar_labels(ax, bars, fmt):
    for b in bars:
        h = b.get_height()
        ax.annotate(fmt(h), (b.get_x() + b.get_width() / 2, h), xytext=(0, 3), textcoords="offset points",
                    ha="center", va="bottom", fontsize=9, color=INK)

# ---------------- Figure 1: architecture
fig, ax = plt.subplots(figsize=(10, 4.3)); ax.set_xlim(0, 10); ax.set_ylim(0, 4.3); ax.axis("off")
def node(x, y, w, h, t, fc="#f2f4f7", ec="#c9d3e0", bold=False, color=INK):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=9.5, color=color, fontweight="bold" if bold else "normal", wrap=True)
def arrow(x1, y1, x2, y2, c=MUTED, ls="-"):
    ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", color=c, lw=1.4, linestyle=ls))
top = [("Five chat sessions\n(MEME JSON file)", 0.1), ("Codex writes one\nmemory note per chat", 2.6), ("80 memory notes", 5.1), ("Label: where each\nnote came from", 7.6)]
for t, x in top: node(x, 2.85, 2.2, 0.95, t, bold=t.startswith("Label"), fc="#e8f0f9" if t.startswith("Label") else "#f2f4f7", ec="#2f6fb0" if t.startswith("Label") else "#c9d3e0")
for i in range(3): arrow(top[i][1] + 2.2, 3.32, top[i + 1][1], 3.32)
bot = [("Score with simple\ntext rules", 0.1), ("AI answers the\nquestion", 2.6), ("Prompt: allowed facts\nand allowed notes", 5.1), ("Lineage gate: block notes\nlinked to a changed fact", 7.6)]
for t, x in bot: node(x, 1.25, 2.2, 0.95, t, bold=t.startswith("Lineage"), fc="#e8f0f9" if t.startswith("Lineage") else "#f2f4f7", ec="#2f6fb0" if t.startswith("Lineage") else "#c9d3e0")
for i in range(3, 0, -1): arrow(bot[i][1], 1.72, bot[i - 1][1] + 2.2, 1.72)
arrow(8.7, 2.85, 8.7, 2.2)
node(7.6, 0.1, 2.2, 0.7, "Chat 5: a fact changes\nor is deleted", fc="#ffffff", ec="#a63d32", color="#a63d32")
arrow(8.7, 0.8, 8.7, 1.25, c="#a63d32")
node(4.2, 0.1, 3.0, 0.7, "Fact cards and links from MEME's\nanswer key (always complete)", fc="#ffffff")
arrow(7.2, 0.45, 7.6, 1.4)
finish(fig, "fig1_architecture.png")

# ---------------- Figure 2: Phase 5 lineage completeness
rows = list(csv.DictReader(open(REPO / "results/lineage_ablation/results.csv")))
xs = [float(r["mean_realized_completeness"]) * 100 for r in rows]
fig, ax = plt.subplots(figsize=(8, 4.2))
series = [("recall", "Updates that still worked (recall)", "#1f2a44"), ("Cas_acc", "Cascade questions correct", "#2a78d6"), ("Abs_acc", "Absence questions correct", "#eb6834")]
for key, lab, c in series:
    ys = [float(r[key]) for r in rows]
    ax.plot(xs, ys, marker="o", ms=6, lw=2, color=c, label=lab)
numbers["phase5"] = [(round(float(r["mean_realized_completeness"]) * 100, 1), round(float(r["recall"]), 3), round(float(r["Cas_acc"]), 3), round(float(r["Abs_acc"]), 3), round(float(r["Del_acc"]), 3)) for r in rows]
ax.set_xlim(102, -2); ax.set_ylim(0, 1.05); ax.grid(axis="y", color=GRID); ax.set_xlabel("Percent of dependency links still recorded"); ax.set_ylabel("Share correct")
ax.legend(frameon=False, loc="upper right")
finish(fig, "fig2_phase5.png")

# ---------------- Figure 3: Phase 6 capture
cap = json.load(open(REPO / "results/phase6_codex_exploratory/summary.json"))["results"]["capture"]
items = [("Cascade", cap["Cas/dependent_old_value"]["lenient_rate"]), ("Absence", cap["Abs/dependent_old_value"]["lenient_rate"]), ("Deletion", cap["Del/deleted_value"]["lenient_rate"])]
numbers["phase6_capture"] = {k: round(v, 3) for k, v in items}
fig, ax = plt.subplots(figsize=(6.5, 3.2))
b = ax.barh([k for k, _ in items][::-1], [v * 100 for _, v in items][::-1], color="#2a78d6", height=0.55)
for bar in b: ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2, f"{bar.get_width():.0f}%", va="center", fontsize=10, color=INK)
ax.set_xlim(0, 110); ax.set_xlabel("Percent of questions where a note held the later outdated value"); ax.grid(axis="x", color=GRID)
finish(fig, "fig3_phase6_capture.png")

# ---------------- Figure 4: Phase 7 Absence stale by condition and model
P7 = REPO / "results/phase7_provenance_granularity"
T = {a: json.load(open(P7 / f"results_{a}.json"))["results"]["table"] for a in MODEL}
conds = [("complete", "All links\nrecorded"), ("A_miss1", "One fact\nlink lost"), ("B_miss", "One session\nlink lost"),
         ("B_miss_targeted", "Session link of the\noutdated note lost"), ("no_provenance", "No links\nat all")]
fig, ax = plt.subplots(figsize=(10, 4.4)); w = 0.26
numbers["phase7_abs"] = {}
for j, (a, (lab, col)) in enumerate(MODEL.items()):
    vals, lo, hi = [], [], []
    for c, _ in conds:
        d = T[a]["all_clean/Abs"][f"{c}.stale_answer_lenient"]; e = d["est"] or 0; vals.append(e * 100)
        l, h = d["ci95"]; lo.append(max(0, (e - (l if l is not None else e)) * 100)); hi.append(max(0, ((h if h is not None else e) - e) * 100))
    numbers["phase7_abs"][a] = [round(v / 100, 3) for v in vals]
    xs = [i + (j - 1) * w for i in range(len(conds))]
    bars = ax.bar(xs, vals, w * 0.92, color=col, label=lab, yerr=[lo, hi], capsize=2, error_kw=dict(ecolor="#8c9bb0", lw=1))
    bar_labels(ax, bars, lambda h: f"{h:.0f}")
ax.set_xticks(range(len(conds))); ax.set_xticklabels([l for _, l in conds], fontsize=9.5)
ax.set_ylim(0, 105); ax.set_ylabel("Outdated answers (percent)"); ax.grid(axis="y", color=GRID); ax.legend(frameon=False, ncol=3, loc="upper left")
finish(fig, "fig4_phase7_absence.png")

# ---------------- Figure 5: increase by task type
tasks = [("Abs", "Absence"), ("Del", "Deletion"), ("Cas", "Cascade")]
fig, ax = plt.subplots(figsize=(8, 3.8)); numbers["phase7_delta"] = {}
for j, (a, (lab, col)) in enumerate(MODEL.items()):
    vals = [T[a][f"all_clean/{t}"]["diff[B_miss-complete].stale_answer_lenient"]["est"] * 100 for t, _ in tasks]
    numbers["phase7_delta"][a] = {t: round(v / 100, 3) for (t, _), v in zip(tasks, vals)}
    bars = ax.bar([i + (j - 1) * w for i in range(3)], vals, w * 0.92, color=col, label=lab)
    bar_labels(ax, bars, lambda h: f"+{h:.0f}")
ax.set_xticks(range(3)); ax.set_xticklabels([l for _, l in tasks]); ax.set_ylim(0, 40); ax.grid(axis="y", color=GRID)
ax.set_ylabel("Increase in outdated answers\n(percentage points)"); ax.legend(frameon=False, ncol=3, loc="upper right")
finish(fig, "fig5_phase7_tasks.png")

# ---------------- Figure 6: recovery methods
sig = [json.loads(l) for l in open(REPO / "results/implicit_dependency_recovery/note_signals.jsonl")]
full = [r for r in sig if r["mode"] == "full"]
def prf(flags):
    tp = sum(r["summary_id"] in flags and r["eval_dep_truth"] for r in full); fn = sum(r["summary_id"] not in flags and r["eval_dep_truth"] for r in full)
    fp = sum(r["summary_id"] in flags and not r["eval_dep_truth"] for r in full); tn = sum(r["summary_id"] not in flags and not r["eval_dep_truth"] for r in full)
    return tp / (tp + fn), fp / (fp + tn), tp, fp, fn, tn
methods = [("Our recovery\nmethod", {r["summary_id"] for r in full if r["score"] >= 0.65}),
           ("Simple check:\nold value in note", {r["summary_id"] for r in full if r["S1"] >= 1.0}),
           ("Match note to\nits chat (S3)", {r["summary_id"] for r in full if r["S3"] >= 1.0}),
           ("Dependency\nwords only (S2)", {r["summary_id"] for r in full if r["S2"] >= 0.5}),
           ("Embedding\nsimilarity only", {r["summary_id"] for r in full if r["S4"] >= 0.65})]
numbers["recovery"] = {m.replace("\n", " "): prf(f) for m, f in methods}
fig, axs = plt.subplots(1, 2, figsize=(10, 3.9), sharey=True)
for ax, k, title, col in ((axs[0], 0, "Hidden links found (recall, higher is better)", "#2a78d6"), (axs[1], 1, "Harmless notes wrongly blocked (lower is better)", "#5b6573")):
    vals = [prf(f)[k] * 100 for _, f in methods]
    bars = ax.barh([m for m, _ in methods][::-1], vals[::-1], color=col, height=0.55)
    for bar in bars: ax.text(bar.get_width() + 1.5, bar.get_y() + bar.get_height() / 2, f"{bar.get_width():.0f}%", va="center", fontsize=9.5, color=INK)
    ax.set_xlim(0, 118); ax.grid(axis="x", color=GRID); ax.set_title(title, fontsize=10.5, loc="left")
finish(fig, "fig6_recovery_methods.png")

# ---------------- Figure 7: stale answers before and after recovery
def beh(arm):
    rows = [json.loads(l) for l in open(REPO / f"results/implicit_dependency_recovery/behaviour_{arm}.jsonl")]
    out = {}
    for sc in ("B1", "D"):
        for tau in (None, 0.65):
            per = defaultdict(list)
            for r in rows:
                if r["clean"] and r["task_type"] == "Abs" and r["tau"] == tau and (r["scenario"] == "D" if sc == "D" else r["scenario"].startswith("B1")):
                    per[(r["episode_id"], r["task_index"])].append(float(r["stale_answer"]))
            out[(sc, tau)] = sum(sum(v) / len(v) for v in per.values()) / len(per)
    return out
B = {a: beh(a) for a in MODEL}
numbers["recovery_behaviour"] = {a: {f"{k[0]}_{k[1]}": round(v, 3) for k, v in d.items()} for a, d in B.items()}
fig, axs = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
for ax, sc, title in ((axs[0], "B1", "One session link lost"), (axs[1], "D", "No links at all")):
    for j, (lab, tau, col) in enumerate((("Without recovery", None, "#8c9bb0"), ("With recovery", 0.65, "#2a78d6"))):
        vals = [B[a][(sc, tau)] * 100 for a in MODEL]
        bars = ax.bar([i + (j - 0.5) * 0.36 for i in range(3)], vals, 0.34, color=col, label=lab)
        bar_labels(ax, bars, lambda h: f"{h:.0f}")
    ax.set_xticks(range(3)); ax.set_xticklabels([v[0] for v in MODEL.values()]); ax.set_title(title, fontsize=10.5, loc="left"); ax.grid(axis="y", color=GRID)
axs[0].set_ylabel("Outdated Absence answers (percent)"); axs[0].set_ylim(0, 100); axs[0].legend(frameon=False, loc="upper right")
finish(fig, "fig7_recovery_behaviour.png")

json.dump(numbers, open(OUT / "numbers.json", "w"), indent=1, default=str)
print(json.dumps(numbers, indent=1, default=str))

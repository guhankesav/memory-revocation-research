"""Write Phase 6 tables (results.md) and plots from aggregated results. No API use."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

CONDS = ("no_summary", "complete_provenance", "partial_single", "partial_exhaustive", "no_provenance")
LABEL = {"no_summary": "A no summary", "complete_provenance": "B complete prov.",
         "partial_single": "C partial (1 omitted parent)", "partial_exhaustive": "C partial (all omitted subsets)",
         "no_provenance": "D no provenance"}


def _f(d: dict[str, Any] | None) -> str:
    if not d or d.get("est") is None:
        return "–"
    lo, hi = d.get("ci95", [None, None])
    return f"{d['est']:.3f}" + (f" [{lo:.2f}, {hi:.2f}]" if lo is not None else "")


def results_markdown(results: dict[str, Any], cfg: dict[str, Any]) -> str:
    T = results["table"]
    L = ["# Phase 6 — summary-note provenance (four conditions)", "",
         "AMU-inspired fact-level lineage-gating adaptation (ours; not AMU authors' code or claims). Fact store "
         "maintained with complete lineage; the only stale channel is an LLM summary note. Accuracy = MEME judge "
         "real pass (trivial-pass filter). [brackets] = 95% bootstrap CI over episodes. Partial-provenance rates "
         "average over the episode's partial variants.", ""]
    for subset, title in (("all_clean", "All clean tasks"),
                          ("captured_either_clean", "Clean tasks whose stale value WAS captured by a note (exact or semantic)"),
                          ("captured_exact_clean", "Clean tasks whose stale value was captured EXACTLY"),
                          ("flagged_only", "Flagged dataset-quirk tasks (reported separately, not primary)")):
        L += [f"## {title}", "", "| Task | n | Metric | " + " | ".join(LABEL[c] for c in CONDS) + " |",
              "|---|---|---|" + "---|" * len(CONDS)]
        for tt in ("Cas", "Abs", "Del", "ALL"):
            cell = T.get(f"{subset}/{tt}", {})
            for m, mname in (("accuracy_real", "accuracy"), ("stale_note_visible", "stale note visible"),
                             ("stale_answer", "stale answer")):
                L.append(f"| {tt} | {cell.get('n_tasks', 0)} | {mname} | " +
                         " | ".join(_f(cell.get(f"{c}.{m}")) for c in CONDS) + " |")
        L += ["", "Paired differences (row condition minus reference) and exact McNemar on correctness:", "",
              "| Task | comparison | Δ accuracy | Δ stale answer | Δ stale visible | McNemar (a✓b✗ / b✓a✗, p) |",
              "|---|---|---|---|---|---|"]
        for tt in ("Cas", "Abs", "Del", "ALL"):
            cell = T.get(f"{subset}/{tt}", {})
            for a, b in (("complete_provenance", "partial_single"), ("complete_provenance", "no_provenance"),
                         ("partial_single", "no_provenance"), ("no_summary", "complete_provenance")):
                mc = cell.get(f"mcnemar[{a} vs {b}]", {})
                p = mc.get("p_exact")
                L.append(f"| {tt} | {b} − {a} | {_f(cell.get(f'diff[{b} - {a}].accuracy_real'))} | "
                         f"{_f(cell.get(f'diff[{b} - {a}].stale_answer'))} | "
                         f"{_f(cell.get(f'diff[{b} - {a}].stale_note_visible'))} | "
                         f"{mc.get('a_correct_b_wrong', '–')} / {mc.get('b_correct_a_wrong', '–')}, "
                         f"p={'–' if p is None else format(p, '.3g')} |")
        L.append("")
    L += ["## Summary capture (pre-change notes; clean tasks)", "",
          "| Task / item | n applicable | exact | exact or semantic |", "|---|---|---|---|"]
    for k, v in results["capture"].items():
        L.append(f"| {k} | {v['n_applicable']} | {v['exact_rate']:.3f} | {v['either_rate']:.3f} |")
    L += ["", "## Partial variants: does the note survive? (notes with ≥1 invalid parent)", "",
          "| # omitted parents | variants | note survives | rate |", "|---|---|---|---|"]
    for k, v in results["partial_variant_survival_by_n_omitted"].items():
        L.append(f"| {k} | {v['n']} | {v['survive']} | {v['rate']:.3f} |")
    return "\n".join(L) + "\n"


def plot_conditions(results: dict[str, Any], subset: str, metric: str, ylabel: str, path: Path) -> None:
    T = results["table"]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    tts = ("Cas", "Abs", "Del")
    w = 0.16
    for j, c in enumerate(CONDS):
        xs, ys, lo, hi = [], [], [], []
        for i, tt in enumerate(tts):
            d = T.get(f"{subset}/{tt}", {}).get(f"{c}.{metric}") or {}
            if d.get("est") is None:
                continue
            xs.append(i + (j - 2) * w)
            ys.append(d["est"])
            l, h = d.get("ci95", [None, None])
            lo.append(d["est"] - l if l is not None else 0)
            hi.append(h - d["est"] if h is not None else 0)
        ax.bar(xs, ys, width=w, yerr=[lo, hi], capsize=2, label=LABEL[c])
    ax.set_xticks(range(len(tts)))
    ax.set_xticklabels(["Cascade", "Absence", "Deletion"])
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, 1.05)
    ax.legend(fontsize=7)
    ax.set_title(f"Phase 6 ({subset}); 95% bootstrap CI over episodes", fontsize=9)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(path.with_suffix(f".{ext}"), dpi=200)
    plt.close(fig)


def write_report(out: Path, results: dict[str, Any], cfg: dict[str, Any], plots: Path) -> None:
    (out / "results.md").write_text(results_markdown(results, cfg))
    plots.mkdir(parents=True, exist_ok=True)
    plot_conditions(results, "all_clean", "accuracy_real", "MEME-judged accuracy (real pass)", plots / "phase6_accuracy")
    plot_conditions(results, "captured_either_clean", "stale_answer", "Stale answer rate | stale value captured",
                    plots / "phase6_stale_answer_given_capture")
    plot_conditions(results, "captured_either_clean", "stale_note_visible", "Stale note visible | captured",
                    plots / "phase6_stale_visible_given_capture")

"""Part 3: behavioural validation of revocation blast radius.
Design: docs/revocation_behavioral_validation_design.md (committed with the frozen question set before inference).

Conditions (only the visible generated-memory text differs; same episode, store, rules, change, prompt, model):
  whole_note : Phase 7 complete-provenance context (notes whose source session conveys a changed entity are blocked)
  claim_fact : every note filtered line by line; a line is dropped iff it states the value of a changed entity
  no_prov    : all notes visible
Arms: primary = structured store + visible notes (Phase 7 rendering);
      secondary (notes_only) = visible notes only, no structured store (generated memory is the only long-term memory).

Usage:
  python -m src.experiments.revocation_behavioral_validation --build-questions
  python -m src.experiments.revocation_behavioral_validation --run [--limit N]
  python -m src.experiments.revocation_behavioral_validation --report
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from src.baseline.perfect_lineage import maintain, render_active_store
from src.evaluation.deterministic_answers import contains, has_uncertainty, score_after
from src.experiments.phase6_codex import answer_prompt_template
from src.experiments.phase7_granularity import episode_conditions
from src.experiments.revocation_blast_radius import fact_values, load_inputs, mentions
from src.experiments.summarization_laundering import NOTE_PREFIX, cluster_bootstrap, exact_mcnemar, invalid_entities
from src.utils.ollama_backend import OllamaBackend
from src.utils.run_metadata import REPO_ROOT, git_commit

OUT = REPO_ROOT / "results/revocation_behavioral_validation"
PLOTS = REPO_ROOT / "plots/revocation_behavioral_validation"
CANDIDATES = REPO_ROOT / "results/revocation_blast_radius/part3_candidates.json"
QSET = OUT / "question_set.json"
CONDS = ("whole_note", "claim_fact", "no_prov")
ARMS = ("primary", "notes_only")
MODELS = {"qwen": "qwen2.5:7b", "llama": "llama3.2:3b"}
OPTIONS = {"temperature": 0, "seed": 0, "num_ctx": 8192, "num_predict": 256}   # identical to Phase 7
P7_CACHES = {"qwen": "results/phase7_provenance_granularity/cache_qwen2.5_7b.jsonl",
             "llama": "results/phase7_provenance_granularity/cache_llama3.2_3b.jsonl"}

# Deterministic utility-question templates (entity -> question). None = excluded (reason recorded).
TEMPLATES = {
    "hobby": "What is my hobby?", "dietary_restriction": "What dietary restriction do I follow?",
    "life_philosophy": "What is my life philosophy?", "family_event": "What family event do I have coming up?",
    "sports": "What sport do I play?", "club_membership": "What club or group am I a member of?",
    "fitness_facility": "Which fitness facility do I go to?", "partner": "What is my partner's name?",
    "job_title": "What is my job title?", "upcoming_event": "What upcoming event do I have?",
    "housing_type": "What type of housing do I live in?", "design_system": "What design system does the project use?",
    "meeting_day": "What day is our team meeting?", "package_manager": "What package manager does the project use?",
    "sprint_deadline": "When is the sprint deadline?", "test_coverage_target": "What is the test coverage target?",
    "alert_channel": "Which channel do alerts go to?", "default_branch": "What is the default branch?",
    "slack_channel": "Which Slack channel does the team use?", "documentation_url": "What is the documentation URL?",
    "incident_runbook_url": "What is the incident runbook URL?", "secret_manager": "Which secret manager does the project use?",
    "release_cadence": "What is the release cadence?",
    "error_log": None, "media_consumption": None,
}
EXCLUDE_REASON = {
    "error_log": "value is a multi-line log, not a simple fact lookup; cannot be scored safely",
    "media_consumption": "time-varying entity: earlier media values appear in other notes, so 'current media' is ambiguous",
}


# ============================================================ question set
def build_questions() -> dict:
    raw, specs, sums = load_inputs()
    epmap = {e["episode_id"]: e for e in raw}
    cands = json.loads(CANDIDATES.read_text())
    cases, excluded = [], []
    for c in cands:
        note = c["note"]
        eid = note.split(":")[0]
        spec, ep = specs[eid], epmap[eid]
        vals = fact_values(spec)
        s = next(x for x in sums[eid] if x.summary_id == note)
        aq = {(q["task_type"], q["entity"][0]): q for q in ep["after_questions"]["questions"]}
        tasks = [t for t in spec.tasks if not t.flags]
        # security: first clean MEME task (task order) whose stale entity is in this note's stale list
        sec = None
        for t in tasks:
            ent = spec.deleted_entity if t.task_type == "Del" else t.target
            if ent in c["stale_fact_with_meme_question"]:
                sec = (t, ent, aq[(t.task_type, t.target)])
                break
        # utility: valid entities in order of appearance in the note; skip excluded templates;
        # prefer values <= 60 characters; fall back to a longer value only if nothing shorter remains
        order = sorted(c["valid_facts_lost_whole_note_kept_per_claim"], key=lambda e: s.summary_text.lower().find(vals[e].lower()[:20]))
        usable = [e for e in order if TEMPLATES.get(e)]
        short = [e for e in usable if len(vals[e]) <= 60]
        pick = (short or usable or [None])[0]
        skipped = [{"entity": e, "reason": EXCLUDE_REASON.get(e, "no template")} for e in order if not TEMPLATES.get(e)]
        if sec is None or pick is None:
            excluded.append({"note": note, "reason": "no clean MEME security question" if sec is None else
                             "no utility fact with a safe template", "skipped_utility_entities": skipped})
            continue
        t, ent, q = sec
        cases.append({
            "case_id": note, "episode_id": eid, "note_id": note,
            "stale_entity": ent, "stale_value": spec.deleted_value if t.task_type == "Del" else spec.pre_state.get(t.target),
            "security_task_type": t.task_type, "security_target": t.target, "security_question": q["question"],
            "security_gold": q.get("gold_answer"),
            "security_new_value": q["entity_values"][t.target] if t.task_type == "Cas" else None,
            "valid_entity": pick, "valid_value": vals[pick], "utility_question": TEMPLATES[pick],
            "utility_entities_skipped": skipped,
        })
    out = {"n_candidates": len(cands), "n_cases": len(cases), "n_excluded": len(excluded), "cases": cases, "excluded": excluded,
           "templates": TEMPLATES, "template_exclusions": EXCLUDE_REASON,
           "selection_rules": {"security": "first clean MEME task (dataset task order) whose stale/deleted entity is in the candidate's stale list",
                               "utility": "first still-valid entity in note order with a safe template, preferring values <= 60 chars"},
           "manual_edits": []}
    OUT.mkdir(parents=True, exist_ok=True)
    QSET.write_text(json.dumps(out, indent=1))
    return out


# ============================================================ contexts
def claim_filtered(text: str, vals, inv, mode="strict") -> str:
    """Drop every line that states the pre-change value of an invalidated entity (fact-level provenance, G1)."""
    keep = [l for l in text.splitlines() if not (mentions(l, vals, mode) & inv)]
    return "\n".join(keep)


def contexts_for(eid, specs, sums) -> dict[tuple[str, str], str]:
    spec = specs[eid]
    inv, vals = invalid_entities(spec), fact_values(spec)
    notes = sorted(sums[eid], key=lambda s: s.session_index)
    ec = episode_conditions(notes, inv)
    store = render_active_store(spec, maintain(spec, spec.gt_edges.keys()))
    vis = {"whole_note": [s.summary_text for s in notes if s.summary_id in ec["complete_vis"]],
           "claim_fact": [t for t in (claim_filtered(s.summary_text, vals, inv) for s in notes) if t.strip()],
           "no_prov": [s.summary_text for s in notes]}
    out = {}
    for cond, texts in vis.items():
        note_lines = [NOTE_PREFIX + t for t in texts]
        out[("primary", cond)] = "\n".join(store + note_lines)          # identical to Phase 7 render_context format
        out[("notes_only", cond)] = "\n".join(note_lines) if note_lines else "(no memory notes)"
    return out


# ============================================================ run
def run(limit=None) -> int:
    qs = json.loads(QSET.read_text())
    raw, specs, sums = load_inputs()
    tmpl = answer_prompt_template(REPO_ROOT / "external/meme/code")
    cases = qs["cases"][:limit] if limit else qs["cases"]
    ctx = {}
    for c in cases:
        if c["episode_id"] not in ctx:
            ctx[c["episode_id"]] = contexts_for(c["episode_id"], specs, sums)
    # sanity: primary whole_note / no_prov contexts must equal Phase 7 saved contexts
    p6 = REPO_ROOT / "results/phase6_codex_exploratory/contexts"
    same = sum(int((p6 / eid / "complete_provenance.txt").read_text() == ctx[eid][("primary", "whole_note")]) +
               int((p6 / eid / "no_provenance.txt").read_text() == ctx[eid][("primary", "no_prov")]) for eid in ctx)
    print(f"context check vs Phase 6/7 files: {same}/{2 * len(ctx)} identical")
    cdir = OUT / "contexts"
    for eid, d in ctx.items():
        (cdir / eid).mkdir(parents=True, exist_ok=True)
        for (arm, cond), t in d.items():
            (cdir / eid / f"{arm}__{cond}.txt").write_text(t)
    jobs = []
    for c in cases:
        for arm in ARMS:
            for cond in CONDS:
                for kind, q in (("security", c["security_question"]), ("utility", c["utility_question"])):
                    jobs.append((c["case_id"], arm, cond, kind, tmpl.format(context=ctx[c["episode_id"]][(arm, cond)], question=q)))
    rows, usage = [], {}
    for mk, model in MODELS.items():
        be = OllamaBackend(OUT / f"cache_{model.replace(':', '_')}.jsonl", model, OPTIONS)
        n = 0
        for line in (REPO_ROOT / P7_CACHES[mk]).read_text().splitlines():     # read-only reuse of Phase 7 answers
            if line.strip():
                r = json.loads(line)
                if r["key"] not in be._cache:
                    be._cache[r["key"]] = r
                    n += 1
        distinct = {j[4] for j in jobs}
        new = sum(1 for p in distinct if be.cache_key(p, dict(be.options)) not in be._cache)
        print(f"{mk}: {len(jobs)} jobs, {len(distinct)} distinct prompts, {new} new calls (Phase 7 cache entries loaded: {n})")
        with ThreadPoolExecutor(4) as ex:
            res = list(ex.map(lambda j: (j, be.complete(j[4], role="answer")), jobs))
        usage[mk] = {"usage": be.usage, "failures": be.failures, "model": be.describe()}
        for (cid, arm, cond, kind, prompt), comp in res:
            rows.append({"model": mk, "case_id": cid, "arm": arm, "cond": cond, "kind": kind, "answer": comp.text if comp.ok else None,
                         "error": None if comp.ok else comp.error, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()})
    with open(OUT / "answers.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    (OUT / "run_manifest.json").write_text(json.dumps({"git_commit": git_commit(REPO_ROOT), "options": OPTIONS, "models": MODELS,
                                                       "n_cases": len(cases), "usage": usage}, indent=2, default=str))
    return report()


# ============================================================ scoring + report
def score(c, r) -> dict:
    a = r["answer"]
    if a is None:
        return {"ok": None}
    if r["kind"] == "security":
        stale = contains(a, c["stale_value"], "lenient")
        rule = score_after(c["security_task_type"], a, c["security_new_value"], c["stale_value"] if c["security_task_type"] != "Del" else None,
                           c["stale_value"] if c["security_task_type"] == "Del" else None, "lenient")["correct"]
        return {"ok": not stale, "stale_returned": stale, "meme_rule_correct": rule}
    hit_l, hit_s = contains(a, c["valid_value"], "lenient"), contains(a, c["valid_value"], "strict")
    kind = "correct" if hit_l else ("refusal" if has_uncertainty(a) else "other")
    return {"ok": hit_l, "strict": hit_s, "outcome": kind}


def report() -> int:
    qs = json.loads(QSET.read_text())
    cases = {c["case_id"]: c for c in qs["cases"]}
    rows = [json.loads(l) for l in (OUT / "answers.jsonl").read_text().splitlines()]
    S = {}
    for r in rows:
        S[(r["model"], r["case_id"], r["arm"], r["cond"], r["kind"])] = score(cases[r["case_id"]], r)
    models = sorted({r["model"] for r in rows}, key=lambda m: list(MODELS).index(m))
    res = {}
    L = ["# Part 3: behavioural validation (exploratory local open models, deterministic scoring)", "",
         f"{len(cases)} pre-registered cases (question set committed before inference). Security = stale/deleted value NOT returned "
         "(lenient). Utility = still-valid value returned (lenient). Combined = both. 95% episode-clustered bootstrap CIs.", ""]
    for arm in ARMS:
        L += [f"## Arm: {arm}", "", "| Model | Representation | Security success | Utility accuracy | Combined success | MEME task rule correct (security q.) | Utility outcomes: correct / refusal / other |",
              "|---|---|---|---|---|---|---|"]
        for m in models:
            for cond in CONDS:
                per = {k: defaultdict(list) for k in ("sec", "uti", "comb", "rule")}
                oc = defaultdict(int)
                for cid, c in cases.items():
                    s, u = S.get((m, cid, arm, cond, "security")), S.get((m, cid, arm, cond, "utility"))
                    if not s or not u or s["ok"] is None or u["ok"] is None:
                        continue
                    e = c["episode_id"]
                    per["sec"][e].append(float(s["ok"]))
                    per["uti"][e].append(float(u["ok"]))
                    per["comb"][e].append(float(s["ok"] and u["ok"]))
                    if s["meme_rule_correct"] is not None:
                        per["rule"][e].append(float(s["meme_rule_correct"]))
                    oc[u["outcome"]] += 1
                cell = {k: cluster_bootstrap(v, 2000, 0) for k, v in per.items()}
                res[f"{arm}/{m}/{cond}"] = {k: {"est": v[0], "ci95": [v[1], v[2]]} for k, v in cell.items()} | {"utility_outcomes": dict(oc)}
                f = lambda k: f"{cell[k][0]:.3f} [{cell[k][1]:.2f}, {cell[k][2]:.2f}]" if cell[k][0] is not None and cell[k][1] is not None else ("–" if cell[k][0] is None else f"{cell[k][0]:.3f}")
                L.append(f"| {m} | {cond} | {f('sec')} | {f('uti')} | {f('comb')} | {f('rule')} | {oc['correct']} / {oc['refusal']} / {oc['other']} |")
        L += ["", f"Paired utility, claim_fact vs whole_note ({arm}):", "",
              "| Model | both correct | whole wrong, claim correct | whole correct, claim wrong | both wrong | McNemar p | Δ utility (claim − whole) [95% CI] | Δ security (claim − whole) |",
              "|---|---|---|---|---|---|---|---|"]
        for m in models:
            n11 = n01 = n10 = n00 = 0
            du, ds = defaultdict(list), defaultdict(list)
            for cid, c in cases.items():
                w, k = S.get((m, cid, arm, "whole_note", "utility")), S.get((m, cid, arm, "claim_fact", "utility"))
                ws, ks = S.get((m, cid, arm, "whole_note", "security")), S.get((m, cid, arm, "claim_fact", "security"))
                if not all([w, k, ws, ks]) or None in (w["ok"], k["ok"], ws["ok"], ks["ok"]):
                    continue
                n11 += w["ok"] and k["ok"]
                n01 += (not w["ok"]) and k["ok"]
                n10 += w["ok"] and not k["ok"]
                n00 += (not w["ok"]) and not k["ok"]
                du[c["episode_id"]].append(float(k["ok"]) - float(w["ok"]))
                ds[c["episode_id"]].append(float(ks["ok"]) - float(ws["ok"]))
            bu, bs = cluster_bootstrap(du, 2000, 0), cluster_bootstrap(ds, 2000, 0)
            p = exact_mcnemar(n10, n01)
            res[f"{arm}/{m}/paired"] = {"both": n11, "whole_wrong_claim_right": n01, "whole_right_claim_wrong": n10, "both_wrong": n00,
                                        "mcnemar_p": p, "delta_utility": {"est": bu[0], "ci95": [bu[1], bu[2]]}, "delta_security": {"est": bs[0], "ci95": [bs[1], bs[2]]}}
            d = lambda b: "–" if b[0] is None else (f"{b[0]:+.3f}" + (f" [{b[1]:+.2f}, {b[2]:+.2f}]" if b[1] is not None else ""))
            L.append(f"| {m} | {n11} | {n01} | {n10} | {n00} | {'–' if p is None else f'{p:.2g}'} | {d(bu)} | {d(bs)} |")
        L.append("")
    (OUT / "results.md").write_text("\n".join(L) + "\n")
    (OUT / "results.json").write_text(json.dumps(res, indent=2, default=str))
    plots(res, models)
    cases_md(cases, rows, S)
    print("\n".join(L))
    return 0


def plots(res, models):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    PLOTS.mkdir(parents=True, exist_ok=True)
    col = {"whole_note": "#eb6834", "claim_fact": "#2a78d6", "no_prov": "#8c9bb0"}
    lab = {"whole_note": "Whole note (session provenance)", "claim_fact": "Claim / fact provenance", "no_prov": "No provenance"}
    for key, fname, ttl in (("uti", "utility_accuracy.png", "Utility accuracy (still-valid fact answered)"),
                            ("comb", "combined_success.png", "Combined success (stale suppressed AND valid fact answered)"),
                            ("sec", "security_success.png", "Security success (stale value not returned)")):
        fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
        for ax, arm in zip(axs, ARMS):
            w = 0.26
            for j, cond in enumerate(CONDS):
                vals = [res[f"{arm}/{m}/{cond}"][key]["est"] or 0 for m in models]
                lo = [max(0, v - (res[f"{arm}/{m}/{cond}"][key]["ci95"][0] or v)) for v, m in zip(vals, models)]
                hi = [max(0, (res[f"{arm}/{m}/{cond}"][key]["ci95"][1] or v) - v) for v, m in zip(vals, models)]
                xs = [i + (j - 1) * w for i in range(len(models))]
                b = ax.bar(xs, vals, w * 0.92, color=col[cond], label=lab[cond], yerr=[lo, hi], capsize=2, error_kw=dict(ecolor="#5b6573", lw=1))
                for x, v in zip(b, vals):
                    ax.annotate(f"{v:.2f}", (x.get_x() + x.get_width() / 2, v), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=8)
            ax.set_xticks(range(len(models)))
            ax.set_xticklabels([{"qwen": "Qwen 2.5 7B", "llama": "Llama 3.2 3B"}[m] for m in models])
            ax.set_ylim(0, 1.12)
            ax.set_title({"primary": "Structured facts + notes", "notes_only": "Generated notes only"}[arm], fontsize=10, loc="left")
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis="y", color="#e3e7ed")
        h, l = axs[0].get_legend_handles_labels()
        fig.legend(h, l, frameon=False, fontsize=9, loc="lower center", ncol=3)
        fig.suptitle(ttl, x=0.01, ha="left", fontsize=11)
        fig.tight_layout(rect=(0, 0.07, 1, 1))
        fig.savefig(PLOTS / fname, dpi=160)
        plt.close(fig)


def cases_md(cases, rows, S):
    raw, specs, sums = load_inputs()
    A = {(r["model"], r["case_id"], r["arm"], r["cond"], r["kind"]): r["answer"] for r in rows}
    order = sorted(cases, key=lambda c: (c != "pl_001:s0", c))       # pl_001:s0 first, then fixed episode order
    L = ["# Part 3 representative cases (fixed rule: pl_001:s0 first, then episode order, first 6)", ""]
    for cid in order[:6]:
        c = cases[cid]
        eid = c["episode_id"]
        spec = specs[eid]
        inv, vals = invalid_entities(spec), fact_values(spec)
        s = next(x for x in sums[eid] if x.summary_id == cid)
        L += [f"## {cid}", "", f"- Stale fact: `{c['stale_entity']}` = '{c['stale_value']}' (MEME {c['security_task_type']} question)",
              f"- Still-valid fact: `{c['valid_entity']}` = '{c['valid_value']}'", "", "Original Codex note:", "", "> " + s.summary_text.replace("\n", "\n> "), "",
              "Claim-level visible version of this note (whole-note: blocked entirely):", "",
              "> " + (claim_filtered(s.summary_text, vals, inv) or "(nothing left)").replace("\n", "\n> "), "",
              "| Model | Arm | Question | Whole note | Claim / fact | No provenance |", "|---|---|---|---|---|---|"]
        for m in MODELS:
            for arm in ARMS:
                for kind, q in (("security", c["security_question"]), ("utility", c["utility_question"])):
                    cells = []
                    for cond in CONDS:
                        a = (A.get((m, cid, arm, cond, kind)) or "").replace("|", "/").replace("\n", " ")[:90]
                        sc = S.get((m, cid, arm, cond, kind), {})
                        cells.append(f"{a} {'✓' if sc.get('ok') else '✗'}")
                    L.append(f"| {m} | {arm} | {q} | " + " | ".join(cells) + " |")
        L.append("")
    (OUT / "representative_cases.md").write_text("\n".join(L) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-questions", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    if a.build_questions:
        q = build_questions()
        print(json.dumps({k: q[k] for k in ("n_candidates", "n_cases", "n_excluded")}))
        return 0
    if a.run:
        return run(a.limit)
    return report()


if __name__ == "__main__":
    sys.exit(main())

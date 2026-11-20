"""Provenance annotation noise (design: docs/provenance_noise_design.md). Deterministic, 0 model calls.

Fine = fact-G1 claims with claim->fact links (frozen Part 1/2 segmentation and true parents). Coarse = session-G4.
FN: each true link removed w.p. p. FP (primary): each claim gets one spurious same-episode link w.p. p.
FP (secondary, per-link): each true link spawns one spurious link (without replacement) w.p. p.

Usage:
  python -m src.experiments.provenance_noise --check
  python -m src.experiments.provenance_noise --curves --levels 0 0.05 0.1 0.2 0.3 [--trials 1000]
  python -m src.experiments.provenance_noise --grid --levels 0 0.05 0.1 0.2 0.3
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict

import numpy as np

from src.experiments.revocation_blast_radius import fact_values, load_inputs, mentions
from src.experiments.revocation_blast_radius_part2 import attach_provenance, make_units
from src.experiments.summarization_laundering import invalid_entities
from src.utils.run_metadata import REPO_ROOT, git_commit

OUT = REPO_ROOT / "results/provenance_noise"
PLOTS = REPO_ROOT / "plots/provenance_noise"
E = 7
COARSE = {"rsr": 1 / 121, "collateral": 114 / 174}
TOL = 0.02


# ============================================================ structure (built once; uses frozen builders)
def build():
    raw, specs, sums = load_inputs()
    claims, mentions_list, notes = [], [], []
    for ep in raw:
        eid = ep["episode_id"]
        spec = specs[eid]
        inv, vals = invalid_entities(spec), fact_values(spec)
        units = attach_provenance(make_units("G1", eid, sums[eid]), "content", vals, inv, "strict")
        base = len(claims)
        for u in units:
            pool = [e for e in vals if e not in u["parents"]]
            claims.append(dict(ep=eid, note=u["notes"][0], parents=list(u["parents"]), k_inv=len(u["bad_parents"]),
                               n_valid=len(u["facts"] - inv), pool_n=len(pool), pool_inv=sum(e in inv for e in pool)))
        sess = sorted(sums[eid], key=lambda s: s.session_index)
        for s in sess:
            nf = mentions(s.summary_text, vals, "strict")
            others = [o for o in sess if o.summary_id != s.summary_id]
            notes.append(dict(ep=eid, note=s.summary_id, blocked=bool(set(s.all_source_entities) & inv),
                              other_bad=sum(bool(set(o.all_source_entities) & inv) for o in others), n_other=len(others)))
            for e in sorted(nf):
                holders = [base + i for i, u in enumerate(units) if u["notes"][0] == s.summary_id and e in u["facts"]]
                mentions_list.append(dict(ep=eid, note=s.summary_id, entity=e, stale=e in inv, holders=holders,
                                          note_idx=len(notes) - 1, guard=sum(claims[h]["k_inv"] for h in holders)))
    return claims, mentions_list, notes, [e["episode_id"] for e in raw]


# ============================================================ simulation
def revoked_fine(claims, rng, T, p_fn, p_fp, fp_model="claim"):
    k = np.array([c["k_inv"] for c in claims])
    kept = rng.binomial(k[None, :].repeat(T, 0), 1 - p_fn) if p_fn > 0 else k[None, :].repeat(T, 0)
    rev = kept > 0
    if p_fp > 0:
        pn = np.array([c["pool_n"] for c in claims])
        pi = np.array([c["pool_inv"] for c in claims])
        if fp_model == "claim":
            add = rng.random((T, len(claims))) < p_fp
            bad = rng.random((T, len(claims))) < (pi / pn)[None, :]
            rev |= add & bad
        else:   # per-link: n_spur ~ Bin(n_true, p); spurious invalid count ~ hypergeometric
            nt = np.array([len(c["parents"]) for c in claims])
            nsp = rng.binomial(nt[None, :].repeat(T, 0), p_fp)
            nsp = np.minimum(nsp, pn[None, :])
            hit = np.zeros_like(nsp)
            for j in range(len(claims)):
                m = nsp[:, j] > 0
                if m.any():
                    hit[m, j] = rng.hypergeometric(pi[j], pn[j] - pi[j], nsp[m, j])
            rev |= hit > 0
            return rev, nsp
    return rev, None


def visibility(mentions_list, rev):
    T = rev.shape[0]
    vis = np.ones((T, len(mentions_list)), dtype=bool)
    for i, m in enumerate(mentions_list):
        if m["holders"]:
            vis[:, i] = ~rev[:, m["holders"]].all(axis=1)
    return vis


def metrics(mentions_list, vis, episodes, drop=None):
    keep = np.array([m["ep"] != drop for m in mentions_list])
    st = np.array([m["stale"] for m in mentions_list]) & keep
    va = ~np.array([m["stale"] for m in mentions_list]) & keep
    rsr = vis[:, st].sum(1) / st.sum()
    coll = (~vis[:, va]).sum(1) / va.sum()
    hid_s = (~vis[:, st]).sum(1)
    lost_per = (~vis[:, va]).sum(1) / np.maximum(hid_s, 1)
    dom = (rsr <= COARSE["rsr"] + TOL) & (coll < COARSE["collateral"])
    return rsr, coll, lost_per, dom


def summ(x):
    return {"mean": float(np.mean(x)), "median": float(np.median(x)), "lo": float(np.percentile(x, 2.5)), "hi": float(np.percentile(x, 97.5))}


def coarse_noisy(notes, mentions_list, rng, T, p_fn, p_fp):
    blocked = np.array([n["blocked"] for n in notes])[None, :].repeat(T, 0)
    if p_fn > 0:
        blocked &= ~(rng.random(blocked.shape) < p_fn)
    if p_fp > 0:
        add = rng.random(blocked.shape) < p_fp
        frac = np.array([n["other_bad"] / n["n_other"] for n in notes])[None, :]
        blocked |= add & (rng.random(blocked.shape) < frac)
    vis = np.ones((T, len(mentions_list)), dtype=bool)
    for i, m in enumerate(mentions_list):
        vis[:, i] = ~blocked[:, m["note_idx"]]
    return vis


def run_point(S, p_fn, p_fp, T, fp_model="claim"):
    claims, ml, notes, eps = S
    rng = np.random.default_rng([E, round(1000 * p_fn), round(1000 * p_fp), {"claim": 0, "link": 1}[fp_model]])
    rev, nsp = revoked_fine(claims, rng, T, p_fn, p_fp, fp_model)
    vis = visibility(ml, rev)
    rsr, coll, lost, dom = metrics(ml, vis, eps)
    out = {"p_fn": p_fn, "p_fp": p_fp, "fp_model": fp_model, "trials": T,
           "rsr": summ(rsr), "collateral": summ(coll), "benign_preservation": summ(1 - coll), "security": summ(1 - rsr),
           "valid_lost_per_stale_removed": summ(lost), "dominance_share": float(dom.mean())}
    loo = []
    for d in eps:
        r, c, _, _ = metrics(ml, vis, eps, drop=d)
        loo.append((float(r.mean()), float(c.mean())))
    out["loo_rsr_range"] = [min(x[0] for x in loo), max(x[0] for x in loo)]
    out["loo_collateral_range"] = [min(x[1] for x in loo), max(x[1] for x in loo)]
    cvis = coarse_noisy(notes, ml, np.random.default_rng([E, 99, round(1000 * p_fn), round(1000 * p_fp)]), T, p_fn, p_fp)
    cr, cc, _, _ = metrics(ml, cvis, eps)
    out["coarse_equal_noise"] = {"rsr": summ(cr), "collateral": summ(cc)}
    # FN redundancy: exposure of stale mentions by number of guarding links
    if p_fn > 0 and p_fp == 0:
        g = np.array([min(m["guard"], 3) for m in ml])
        st = np.array([m["stale"] for m in ml])
        out["fn_exposure_by_guard"] = {str(k): {"n_mentions": int((st & (g == k)).sum()),
                                                "exposure_rate": float(vis[:, st & (g == k)].mean()) if (st & (g == k)).any() else None,
                                                "analytic_p_pow_k": p_fn ** k if k < 3 else None}
                                       for k in (1, 2, 3)}
        # corrected redundancy grouping (disclosed design correction): mentions stated by exactly one claim,
        # grouped by that claim's number of links to invalidated facts (analytic exposure p^k); plus multi-copy mentions
        # (stated by >= 2 claims: exposed if ANY copy stays visible, analytic 1 - prod(1 - p^k_h)).
        corr = {}
        for k in (1, 2, 3):
            sel = np.array([m["stale"] and len(m["holders"]) == 1 and min(claims[m["holders"][0]]["k_inv"], 3) == k for m in ml])
            corr[f"single_copy_k{k}"] = {"n_mentions": int(sel.sum()), "exposure_rate": float(vis[:, sel].mean()) if sel.any() else None,
                                         "analytic": float(np.mean([p_fn ** claims[m["holders"][0]]["k_inv"] for m, s in zip(ml, sel) if s])) if sel.any() else None}
        sel = np.array([m["stale"] and len(m["holders"]) >= 2 for m in ml])
        corr["multi_copy"] = {"n_mentions": int(sel.sum()), "exposure_rate": float(vis[:, sel].mean()) if sel.any() else None,
                              "analytic": float(np.mean([1 - np.prod([1 - p_fn ** claims[h]["k_inv"] for h in m["holders"]]) for m, s in zip(ml, sel) if s])) if sel.any() else None}
        out["fn_exposure_corrected"] = corr
    # FP structure: revocation of valid-only claims by claim size (number of valid facts)
    if p_fp > 0 and p_fn == 0:
        size = np.array([min(c["n_valid"], 3) for c in claims])
        clean = np.array([c["k_inv"] == 0 for c in claims])
        out["fp_revocation_by_claim_size"] = {str(k): {"n_claims": int((clean & (size == k)).sum()),
                                                       "revocation_rate": float(rev[:, clean & (size == k)].mean()) if (clean & (size == k)).any() else None}
                                              for k in (1, 2, 3)}
        if nsp is not None:
            out["fp_revocation_by_spurious_count"] = {}
            for k in (1, 2, 3):
                m = (nsp == k) if k < 3 else (nsp >= 3)
                m &= clean[None, :]
                out["fp_revocation_by_spurious_count"][str(k)] = {"n": int(m.sum()), "revocation_rate": float(rev[m].mean()) if m.any() else None}
    return out


def crossover(points, key, thr, axis):
    pts = sorted(points, key=lambda r: r[axis])
    prev = None
    for r in pts:
        v = r[key]["mean"]
        if v > thr if key == "rsr" else v >= thr:
            if prev is None:
                return {"bracket": [r[axis], r[axis]], "interpolated": r[axis]}
            v0, x0, x1 = prev[key]["mean"], prev[axis], r[axis]
            return {"bracket": [x0, x1], "interpolated": x0 + (thr - v0) * (x1 - x0) / (v - v0)}
        prev = r
    return {"bracket": None, "interpolated": None, "note": f"not reached up to {pts[-1][axis]}"}


def fmt(s):
    return f"{s['mean']:.3f} (median {s['median']:.3f}; 95% {s['lo']:.3f} to {s['hi']:.3f})"


def report_curves(fn, fp, fpl):
    L = ["# Provenance annotation noise: first curves (deterministic, 0 model calls)", "",
         f"Fine = claim->fact provenance (fact-G1). Coarse baseline (frozen, perfect) RSR = {COARSE['rsr']:.3f}, collateral = {COARSE['collateral']:.3f}. "
         f"Tolerance {TOL}. {fn[0]['trials']} trials per level.", "",
         "## False negatives (true links missing)", "",
         "| FN rate | Residual stale rate | Collateral | Security | Valid lost per stale removed | Dominance share | Coarse with equal FN: RSR | LOO RSR range |",
         "|---|---|---|---|---|---|---|---|"]
    for r in fn:
        L.append(f"| {r['p_fn']:.0%} | {fmt(r['rsr'])} | {r['collateral']['mean']:.3f} | {r['security']['mean']:.3f} | {r['valid_lost_per_stale_removed']['mean']:.3f} | "
                 f"{r['dominance_share']:.3f} | {r['coarse_equal_noise']['rsr']['mean']:.3f} | {r['loo_rsr_range'][0]:.3f} to {r['loo_rsr_range'][1]:.3f} |")
    L += ["", "FN exposure of stale mentions by number of guarding links (redundancy):", "",
          "| FN rate | 1 link: n, exposure (analytic p) | 2 links: n, exposure (analytic p^2) | 3+ links: n, exposure |", "|---|---|---|---|"]
    for r in fn:
        if "fn_exposure_by_guard" in r:
            g = r["fn_exposure_by_guard"]
            L.append(f"| {r['p_fn']:.0%} | {g['1']['n_mentions']}, {g['1']['exposure_rate']:.3f} ({g['1']['analytic_p_pow_k']:.3f}) | "
                     f"{g['2']['n_mentions']}, {g['2']['exposure_rate']:.4f} ({g['2']['analytic_p_pow_k']:.4f}) | {g['3']['n_mentions']}, {g['3']['exposure_rate']:.4f} |")
    L += ["", "Corrected redundancy grouping (disclosed correction: a fact stated in several claims is exposed if ANY copy stays visible, "
          "so copies across claims are not redundancy; redundancy is links to invalidated facts within one claim):", "",
          "| FN rate | stated once, claim has 1 invalid link: n, exposure (analytic) | once, 2 links | once, 3+ links | stated in 2+ claims: n, exposure (analytic) |",
          "|---|---|---|---|---|"]
    for r in fn:
        if "fn_exposure_corrected" in r:
            c = r["fn_exposure_corrected"]
            cell = lambda d: "–" if d["exposure_rate"] is None else f"{d['n_mentions']}, {d['exposure_rate']:.4f} ({d['analytic']:.4f})"
            L.append(f"| {r['p_fn']:.0%} | {cell(c['single_copy_k1'])} | {cell(c['single_copy_k2'])} | {cell(c['single_copy_k3'])} | {cell(c['multi_copy'])} |")
    L += ["", "## False positives (spurious same-episode links), primary per-claim model", "",
          "| FP rate | Collateral | Benign preservation | Residual stale rate | Dominance share | Coarse with equal FP: collateral | LOO collateral range |",
          "|---|---|---|---|---|---|---|"]
    for r in fp:
        L.append(f"| {r['p_fp']:.0%} | {fmt(r['collateral'])} | {r['benign_preservation']['mean']:.3f} | {r['rsr']['mean']:.3f} | {r['dominance_share']:.3f} | "
                 f"{r['coarse_equal_noise']['collateral']['mean']:.3f} | {r['loo_collateral_range'][0]:.3f} to {r['loo_collateral_range'][1]:.3f} |")
    L += ["", "Revocation rate of claims that state only valid facts, by claim size (per-claim FP model):", "",
          "| FP rate | 1 valid fact | 2 valid facts | 3+ valid facts |", "|---|---|---|---|"]
    for r in fp:
        if "fp_revocation_by_claim_size" in r:
            s = r["fp_revocation_by_claim_size"]
            L.append(f"| {r['p_fp']:.0%} | " + " | ".join(f"{s[k]['revocation_rate']:.3f} (n={s[k]['n_claims']})" if s[k]['revocation_rate'] is not None else "–" for k in ("1", "2", "3")) + " |")
    L += ["", "## False positives, secondary per-link model", "",
          "| FP rate | Collateral | Revocation rate of clean claims with 1 / 2 / 3+ spurious links |", "|---|---|---|"]
    for r in fpl:
        sc = r.get("fp_revocation_by_spurious_count", {})
        L.append(f"| {r['p_fp']:.0%} | {fmt(r['collateral'])} | " + " / ".join(
            f"{sc[k]['revocation_rate']:.3f}" if sc.get(k, {}).get("revocation_rate") is not None else "–" for k in ("1", "2", "3")) + " |")
    xs = crossover(fn, "rsr", COARSE["rsr"] + TOL, "p_fn")
    xu = crossover(fp, "collateral", COARSE["collateral"], "p_fp")
    L += ["", "## Crossovers (pre-registered)", "",
          f"* Security (fine mean RSR > {COARSE['rsr'] + TOL:.3f}): {xs}",
          f"* Utility (fine mean collateral >= {COARSE['collateral']:.3f}), primary FP model: {xu}"]
    return L, {"security_crossover_fn": xs, "utility_crossover_fp": xu}


def plots(fn, fp):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    PLOTS.mkdir(parents=True, exist_ok=True)
    for pts, axis, key, ylab, fname, ttl, ref, extra in (
            (fn, "p_fn", "rsr", "Residual stale rate", "fn_security_curve.png", "Missing provenance links (false negatives)", COARSE["rsr"], COARSE["rsr"] + TOL),
            (fp, "p_fp", "collateral", "Collateral loss (valid facts hidden)", "fp_collateral_curve.png", "Spurious provenance links (false positives)", COARSE["collateral"], None)):
        fig, ax = plt.subplots(figsize=(6.5, 4.2))
        x = [r[axis] * 100 for r in pts]
        ax.fill_between(x, [r[key]["lo"] for r in pts], [r[key]["hi"] for r in pts], color="#2a78d6", alpha=0.18, label="Fine: 95% of trials")
        ax.plot(x, [r[key]["mean"] for r in pts], marker="o", color="#2a78d6", label="Fine (claim to fact links): mean")
        ax.plot(x, [r["coarse_equal_noise"][key]["mean"] for r in pts], marker="s", ls="--", color="#eb6834", label="Coarse with the same error rate")
        ax.axhline(ref, color="#eb6834", ls=":", label="Coarse, perfect links (frozen)")
        if extra is not None:
            ax.axhline(extra, color="#5b6573", ls="-.", lw=1, label=f"Tolerance (coarse + {TOL})")
        ax.set_xlabel("Provenance error rate (%)")
        ax.set_ylabel(ylab)
        ax.set_title(ttl, fontsize=11, loc="left")
        ax.set_ylim(0, max(0.75, max(r[key]["hi"] for r in pts) * 1.1, max(r["coarse_equal_noise"][key]["mean"] for r in pts) * 1.08))
        ax.legend(frameon=False, fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(color="#e3e7ed")
        fig.tight_layout()
        fig.savefig(PLOTS / fname, dpi=160)
        plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--curves", action="store_true")
    ap.add_argument("--grid", action="store_true")
    ap.add_argument("--levels", type=float, nargs="+", default=[0, 0.05, 0.1, 0.2, 0.3])
    ap.add_argument("--trials", type=int, default=1000)
    a = ap.parse_args(argv)
    if a.grid:
        return grid_main(a.levels, a.trials)
    S = build()
    if a.check:
        r = run_point(S, 0, 0, 1)
        print("p=0: RSR", r["rsr"]["mean"], "collateral", r["collateral"]["mean"], "| true links", sum(len(c["parents"]) for c in S[0]))
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    fn = [run_point(S, p, 0, a.trials) for p in a.levels]
    fp = [run_point(S, 0, p, a.trials) for p in a.levels]
    fpl = [run_point(S, 0, p, a.trials, "link") for p in a.levels if p > 0]
    assert abs(fn[0]["rsr"]["mean"] - 1 / 121) < 1e-12 and abs(fn[0]["collateral"]["mean"] - 7 / 174) < 1e-12, "p=0 does not reproduce Part 1"
    L, cross = report_curves(fn, fp, fpl)
    tag = "curves"
    (OUT / f"{tag}.json").write_text(json.dumps({"meta": {"git_commit": git_commit(REPO_ROOT), "trials": a.trials, "levels": a.levels, "seed_scheme": f"[{E}, 1000*p_fn, 1000*p_fp, model]"},
                                                  "fn": fn, "fp": fp, "fp_per_link": fpl, "crossovers": cross}, indent=2))
    (OUT / f"{tag}.md").write_text("\n".join(L) + "\n")
    plots(fn, fp)
    print("\n".join(L))
    return 0



# ============================================================ FN x FP grid (pre-registered levels 0, 5, 10, 20, 30%)
def run_grid(S, levels, T):
    cells = []
    for pf in levels:
        for pp in levels:
            r = run_point(S, pf, pp, T)
            cells.append({k: r[k] for k in ("p_fn", "p_fp", "rsr", "collateral", "benign_preservation", "dominance_share")})
    return cells


def grid_plots(cells, levels):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    PLOTS.mkdir(parents=True, exist_ok=True)
    n = len(levels)
    def mat(key, sub="mean"):
        M = np.zeros((n, n))
        for c in cells:
            i, j = levels.index(c["p_fn"]), levels.index(c["p_fp"])
            M[i, j] = c[key][sub] if isinstance(c[key], dict) else c[key]
        return M
    specs = ((mat("rsr"), "grid_heatmap_residual_stale.png", "A. Residual stale rate (mean over 1,000 trials)", "Reds", f"{COARSE['rsr']:.3f} perfect coarse; tolerance {COARSE['rsr'] + TOL:.3f}"),
             (mat("collateral"), "grid_heatmap_collateral.png", "B. Collateral loss (mean over 1,000 trials)", "Blues", f"{COARSE['collateral']:.3f} perfect coarse"),
             (mat("dominance_share"), "grid_dominance_map.png", "Secondary: share of trials where fine dominates perfect coarse", "Greens",
              f"dominates = RSR <= {COARSE['rsr'] + TOL:.3f} and collateral < {COARSE['collateral']:.3f} (pre-registered)"))
    for M, fname, ttl, cmap, note in specs:
        fig, ax = plt.subplots(figsize=(6, 5))
        im = ax.imshow(M, cmap=cmap, origin="lower", vmin=0, vmax=1 if "dominance" in fname else max(0.2, M.max()))
        for i in range(n):
            for j in range(n):
                ax.text(j, i, f"{M[i, j]:.3f}", ha="center", va="center", fontsize=9, color="white" if M[i, j] > (0.6 if "dominance" in fname else M.max() * 0.6) else "black")
        ax.set_xticks(range(n)); ax.set_xticklabels([f"{l:.0%}" for l in levels])
        ax.set_yticks(range(n)); ax.set_yticklabels([f"{l:.0%}" for l in levels])
        ax.set_xlabel("False-positive rate (spurious links)")
        ax.set_ylabel("False-negative rate (missing links)")
        ax.set_title(ttl, fontsize=10, loc="left")
        fig.colorbar(im, ax=ax, shrink=0.8)
        fig.text(0.01, 0.01, note, fontsize=7.5, color="#5b6573")
        fig.tight_layout(rect=(0, 0.03, 1, 1))
        fig.savefig(PLOTS / fname, dpi=160)
        plt.close(fig)


def grid_main(levels, T) -> int:
    S = build()
    cells = run_grid(S, levels, T)
    L = ["# Provenance noise: FN x FP grid (pre-registered levels; 1,000 trials per cell)", "",
         f"Perfect coarse: RSR {COARSE['rsr']:.3f}, collateral {COARSE['collateral']:.3f}. Dominance (secondary, pre-registered): "
         f"RSR <= {COARSE['rsr'] + TOL:.3f} AND collateral < {COARSE['collateral']:.3f}.", "",
         "| FN \\ FP | " + " | ".join(f"{p:.0%}" for p in levels) + " |", "|---|" + "---|" * len(levels)]
    for pf in levels:
        row = [c for c in cells if c["p_fn"] == pf]
        L.append(f"| {pf:.0%} | " + " | ".join(f"RSR {c['rsr']['mean']:.3f} / coll {c['collateral']['mean']:.3f} / dom {c['dominance_share']:.2f}" for c in sorted(row, key=lambda c: c["p_fp"])) + " |")
    (OUT / "grid.md").write_text("\n".join(L) + "\n")
    (OUT / "grid.json").write_text(json.dumps({"meta": {"git_commit": git_commit(REPO_ROOT), "trials": T, "levels": levels}, "cells": cells}, indent=2))
    grid_plots(cells, levels)
    print("\n".join(L))
    return 0



if __name__ == "__main__":
    sys.exit(main())

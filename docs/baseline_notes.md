# Baseline notes — the published AMU system (authors' code; Published AMU baseline reproduction)

Source: `sangaraju1988/Lineage-Aware-Memory` @ `8c03e1648c4373850062460adce5148ec4ea2e4b`
(files `model.py`, `systems.py`, `simulate.py`, `degradation_experiment.py`,
`tpch_experiment.py`, `adversarial_lineage_experiment.py`, `README.md`, `RESULTS.md`).
Everything below describes **what the authors' code does**. Statements about the
paper text are limited to what the repo README/RESULTS.md say about it, because the
IEEE Xplore full text could not be retrieved programmatically (see
`reproduction_log.md`). Where the code and the README disagree, the code wins.

## 0. One-sentence summary

AMU is a **read-time access-control gate** for a shared analytics memory: before an
agent from department D is served a cached metric, the system checks whether the
metric was *computed from* any sensitive column that D is not allowed to see, and if so
refuses to serve it from memory. It is **not** a deletion/revocation mechanism:
nothing in the repo ever deletes, revokes, or invalidates a stored AMU (a grep for
`revok|revoc|delet|forget|unlearn` over all `.py`/`.md` files returns nothing).

## 1. What an Analytical Memory Unit contains (`model.py`)

```python
@dataclass
class AMU:
    metric_name: str          # e.g. "churn_rate"
    value: float              # the cached number
    owner_department: str     # "Finance" | "Marketing" | "Support"
    lineage: Lineage          # how it was computed (see 2)
    epoch: int                # simulated time step
    # derived properties
    sensitivity_tags  = lineage.sensitive_columns()   # lineage cols ∩ SENSITIVE_COLUMNS
    definition_hash   = sha256(sorted tables | sorted cols | filter_logic)[:12]
```

## 2. How lineage is represented

`Lineage = (steps: tuple[LineageStep], filter_logic: str)`, with
`LineageStep = (table: str, columns_used: tuple[str])`.

So lineage is a **flat, column-level provenance record from one AMU back to base-table
columns** ("this number read `customer_pii.income` and `transactions.amount`").
It is *not* a graph between memories: in the published core there are no AMU→AMU
edges, so there is no notion of "descendant memories".

The only memory-to-memory link appears in the **post-publication** addendum
(`adversarial_lineage_experiment.py`, `extension_paper/src/amu_ext/materialization.py`):
a `MaterializationRegistry` maps a materialized `(table, column)` to the upstream
`Lineage` that produced it, and `close_lineage` recursively unions upstream columns
into a downstream AMU's lineage (transitive closure, max depth 8). The authors state
explicitly that closure "can only close what has a recorded upstream link".

## 3. How permissions are represented

Two module-level globals in `model.py`:

* `SENSITIVE_COLUMNS = {"ssn", "email", "income"}`
* `DEPARTMENT_PERMISSIONS: dict[dept, set[column]]` — Finance sees everything;
  Marketing and Support do not see `ssn`, `email`, `income` (Support also lacks the
  transaction/campaign columns).

The `amu-governance` PyPI package (v0.1.2, used by the addendum) replaces these globals
with a `GovernancePolicy` object; `test_package_conformance.py` checks that both give
identical outcomes on 30 seeds (we re-ran it: PASSED).

## 4. How retrieval is allowed or denied (`systems.LineageAwareSystem.request`)

1. Candidates = all stored AMUs with the same `metric_name`, most recent first.
2. A candidate is **blocked** if `sensitivity_tags − permitted(dept) ≠ ∅`.
3. The first non-blocked candidate is served (`reused=True`); if none, the request
   "falls back to fresh compute" (`reused=False`), which is modelled as always safe.

Observation from the code (not a claim made in the paper): the gate only checks
**sensitive** columns (`sensitivity_tags`), not every column in
`DEPARTMENT_PERMISSIONS`. E.g. Support is not permitted `amount`, but a metric derived
from `transactions.amount` and no sensitive column is served to Support. Within the
paper's threat model (protecting the three sensitive columns) this is consistent; it is
just narrower than "column-level permissions" might suggest.

`write()` also flags a **metric-definition conflict** when an AMU with the same
`metric_name` but a different `definition_hash` from a different department exists.

## 5. What "complete lineage" means

Lineage is complete when every column that the derivation actually read is recorded in
the AMU's `Lineage`. The README states: "The safety guarantee requires
completeness=1.0 (Assumption 1 in the paper)."

Operationally, in `degradation_experiment.py`, completeness `c` means: **for each
lineage step independently, keep `k = max(1, round(len(columns) * c))` of its columns,
chosen uniformly at random** (seeded), before the AMU is stored. A shadow copy of the
true `sensitivity_tags` is kept for scoring.

Important: this is the fraction of **columns per provenance record**, not the fraction
of **derivation edges in a graph**. Because at least one column per step is always
kept and steps have 2–4 columns, small changes in `c` round to the same `k` — which
is why `c = 0.75, 0.9, 0.95` all give 0 % leak on the synthetic schema.

## 6. Which experiment measures lineage completeness

`degradation_experiment.py` → `degradation_results.json` → `figures/fig5_degradation.*`
(README: "Lineage-completeness degradation sweep"; 5 levels {0.5, 0.75, 0.9, 0.95, 1.0}
× 30 seeds × 2 schemas). The README labels this "(New)" and calls it "Figure 5".
**Not verified:** whether this figure is in the published IEEE Access version or
was added to the repo afterwards.

Leak definition in that experiment: a request is a leak iff the truncated gate passes
**and** the true sensitivity tags would have blocked it. Rates are % of all 120
events per run.

## 7. Metrics the authors report

| Metric | Definition in code |
|---|---|
| Leak rate | % of requests whose served AMU has sensitive columns outside the requester's permissions |
| Memory reuse rate | % of requests served from memory instead of fresh compute |
| Conflict recall | % of ground-truth new definition conflicts flagged by `write()` (authors call it "partly tautological") |
| Blocked count | # requests where ≥1 candidate was gated (diagnostic; definition changed post-publication, see `reproduction_log.md`) |
| Runtime (µs) | `benchmark_runtime.py` |
| Storage overhead | `storage_overhead_measurement.py` (3.93× mean, measured) |
| Fuzzy conflict detection P/R/F1 | `fuzzy_experiment.py`, 43 pairs, bootstrap CI |
| Significance | Bootstrap 95 % CI + Mann–Whitney U (`stats_analysis.py`) |

The docstring of `simulate.py` lists a `false_block_rate`, but the code never computes it.

## 8. Assumptions required for the security guarantee

From the README/RESULTS.md and the code:

1. **Lineage completeness (Assumption 1)**: every column read is recorded.
2. **Honest/untampered lineage**: covered by the paper's threat T5 ("malicious or
   buggy lineage fabrication"), which the degradation experiment simulates.
3. **Correct sensitivity tagging**: `SENSITIVE_COLUMNS` must list every sensitive column.
   A derived feature that *encodes* income without being named `income` is not caught.
   The authors flag this themselves in RESULTS.md.
4. **No unregistered materialization**: a value persisted as a new column and reused
   downstream loses its sensitivity unless a provenance edge is registered. In the
   addendum this gives a 32.7 % leak with the stock gate and 0 % with closure.
5. **Fresh compute is safe**: the fallback path is assumed to respect permissions.
6. The 0 % leak result is "a formal guarantee (Theorem 1), not an empirical finding".
   The gate and the leak metric use the same tags, so 0 % holds by construction
   under assumptions 1–5.

## 9. What this means for our research question

* The AMU idea we can legitimately borrow is **derivation gating**: decide whether
  a memory may be used from its recorded provenance, and accept that the decision is
  only as good as the provenance.
* Their completeness experiment is the closest published analogue of our question,
  but it degrades **column lists**, not **memory→memory derivation edges**. It
  measures **access leaks**, not **post-revocation survival**.
* Their own addendum shows the failure mode we care about: information surviving
  through an unrecorded derivation step (the materialization boundary). Their fix,
  transitive closure, assumes the edge was recorded.

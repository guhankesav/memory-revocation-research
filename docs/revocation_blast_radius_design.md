# Revocation blast radius: provenance granularity vs. collateral loss (design, pre-registered)

> Status: design committed **before** any Part 1 result. One feasibility count was computed first and is disclosed
> in §7. AMU-inspired fact-level lineage-gating adaptation (ours). Controlled MEME setting; no novelty claim.

## 1. Question

When one LLM-generated memory holds both information that becomes stale and information that stays valid, and the
system can only revoke whole memory units, how much valid information is lost, and how does that change with the
granularity at which provenance is stored?

Hypothesis under test (not assumed): coarse provenance creates a security–utility tradeoff. Revoking whole notes
removes stale state but also hides co-located valid facts. Finer provenance reduces that loss at the cost of more
provenance metadata.

## 2. Data (reused, nothing regenerated)

* The 80 Codex notes from Phase 6 (`results/phase6_codex_exploratory/summaries.jsonl`), 20 episodes (pl_001–010,
  sw_001–010). No new notes and no model calls for Part 1.
* Invalidated entities per episode: `invalid_entities(spec)`, i.e. complete-lineage maintenance of the structured store
  (root update + recomputed/uncertain dependents + deleted entity). This is the same definition Phase 7 uses.

## 3. Unit of measurement: a fact mention

A **fact mention** is a pair (memory unit, entity). It exists when the entity's pre-change value (from the structured
store, `spec.pre_state`, length ≥ 4, not "none"/"deleted") appears in the unit's text under the **strict** matcher of
`src/evaluation/deterministic_answers.py` (normalized phrase, or all content tokens). Lenient matching is reported as
a sensitivity check.

* **Invalid mention:** the entity is invalidated by the change. It should be hidden after revocation.
* **Valid mention:** the entity is not invalidated. It should stay visible.

Limitations, fixed in advance: values that a note paraphrases beyond the matcher are not counted. Rule statements
("if X changes, Y becomes Z") carry replacement values, not pre-change values, so they are not fact mentions; they
stay visible in every representation, consistent with the store's rule semantics (rules are never revoked).

## 4. Representations compared

| Row | Memory unit | Provenance recorded per unit | Unit revoked iff |
|---|---|---|---|
| No provenance | note | none | never |
| Note-level, session edge | note | 1 link: note → source session | session conveys an invalidated entity (Phase 7 B) |
| Note-level, entity edges | note | note → every entity its session conveys | any recorded entity invalidated (Phase 6/7 "complete") |
| Claim-level, bullets | bullet / line of the note | claim → entities whose values the claim states | any linked entity invalidated |
| Claim-level, sentences | sentence or `;`-clause within a bullet | same | same |
| Entity/fact oracle | single fact mention | 1 link to its entity | the entity is invalidated |

**Claim splitting** is deterministic: newline/bullet boundaries, then sentence ends (`. ` followed by an uppercase
letter or end of text) and semicolons. No LLM. A claim with no fact mention gets no parent and stays visible. Such
claims are counted and listed. A fact mention found in the whole note but in no single claim (split across a
boundary) is counted as a **split loss** and reported. It stays visible under claim-level revocation.

The two note-level rows give identical revocation decisions (asserted in Phase 7). They differ only in link count.

## 5. Metrics (all on fact mentions; episode-clustered bootstrap, 2,000 resamples, seed 0)

* **Residual stale rate (RSR)** = invalid mentions still visible / invalid mentions.
* **Benign memory preservation (BMP)** = valid mentions still visible / valid mentions.
* **Global collateral loss** = 1 − BMP = valid mentions hidden / all valid mentions.
* **Revocation blast radius (RBR)** = valid mentions hidden inside *affected* units / valid mentions inside affected
  units. An affected unit is one that contains ≥ 1 invalid mention.
  *Note:* at note level, RBR is ≈ 1 by construction whenever affected notes are revoked. It measures "how much of the
  co-located valid content goes down with the stale content". Global collateral and the next two metrics carry the
  comparison across representations.
* **Collateral per revoked stale mention** = valid mentions hidden / invalid mentions hidden.
* **Share of revoked content that was valid** = valid hidden / (valid hidden + invalid hidden).
* **Metadata cost:** number of memory units, provenance links, mean parents per unit, and serialized size in bytes of
  the provenance records (`json.dumps` of unit_id → parents).
* **Single point of failure:** for each provenance link, the number of invalid mentions that become visible if that
  one link is lost (computed per representation; mean over links that guard ≥ 1 invalid mention, plus the maximum).

## 6. Decision rules (pre-registered)

* **Blast radius is real** if note-level global collateral ≥ 0.20.
* **Claim-level helps** if claim-level (bullets) global collateral is ≥ 0.10 lower than note-level **and** its RSR is
  ≤ 0.10. If claim-level and note-level differ by < 0.05 in global collateral → **stop** (no added complexity).
* Part 2 (consolidation G1–G4) runs only if both hold. Part 3 (behavioural, small curated subset) runs only if Part 2
  shows a monotone or clearly interpretable trend.

## 7. Disclosed feasibility count (computed before this design was committed)

With the strict matcher:
* 57 of 80 notes are mixed (≥ 1 invalid and ≥ 1 valid mention).
* There are 121 invalid and 174 valid mentions in total.
* 114 valid mentions sit in notes that note-level provenance blocks.

These counts motivated running the experiment. They are recomputed by the committed code.

## 8. Part 2 sketch (gated)

Build memory units from the same fact mentions by deterministic grouping within each source note:
G1 = one fact per unit, G2 ≈ 2, G3 ≈ 4, G4 = whole session note, G5 (optional) = all of an episode's notes in one unit.
Grouping order = the fact's order of appearance in the note. Each unit's provenance = the union of its facts'
entities. Same metrics as §5. Report what happens; do not fit a curve.

## 9. Outputs

`results/revocation_blast_radius/` (per-unit and per-mention tables, `results.json`, `results.md`, flagged claims),
`plots/revocation_blast_radius/`, `docs/revocation_blast_radius_findings.md`.
Code: `src/experiments/revocation_blast_radius.py`. Deterministic; 0 model calls.

## 10. Claim discipline

Use the wording "in this controlled evolving-memory setting" and "we observe a tradeoff between provenance
granularity, stale-state removal and preservation of valid co-located memory". Avoid "coarse provenance is always
unsafe" and "claim-level provenance solves revocation". Do not call the metrics novel.

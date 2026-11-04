"""Pre-registered Phase 5 read-out sampler (no API)."""
import json

from src.experiments.phase5_readout import level_of, population, removal_type, sample
from src.meme_adapter.build_store import build_episode
from src.utils.run_metadata import REPO_ROOT


def test_level_and_removal_type(mini_episode):
    assert [level_of(c) for c in (1.0, 0.8, 0.75, 0.6, 0.4, 0.2, 0.0)] == ["L100", "L75", "L75", "L50", "L25", None, "L0"]
    s = build_episode(mini_episode)
    assert removal_type(s, (("R", "M"),)) == "intermediate"
    assert removal_type(s, (("R", "B"),)) == "leaf"
    assert removal_type(s, ()) is None and removal_type(s, tuple(s.relevant_edges())) is None


def test_sampling_deterministic_one_mask_per_episode_per_cell(mini_episode):
    specs = []
    for i in range(1, 9):
        ep = json.loads(json.dumps(mini_episode))
        ep["episode_id"] = f"pl_{i:03d}"
        specs.append(build_episode(ep))
    pop = population(specs)
    a, sa = sample(pop, 3, 7)
    b, _ = sample(pop, 3, 7)
    assert a == b and not sa
    cells = {}
    for r in a:
        cells.setdefault((r["level"], r["removal_type"]), []).append(r["episode_id"])
    assert all(len(v) == 3 and len(set(v)) == 3 for v in cells.values())
    assert {k[0] for k in cells} == {"L100", "L75", "L50", "L25", "L0"}


def test_committed_manifest_matches_registration():
    m = REPO_ROOT / "results/phase5_llm_readout/manifest.json"
    if not m.exists():
        return
    import hashlib
    doc = (REPO_ROOT / "docs/phase5_llm_readout_sampling.md").read_text()
    assert hashlib.sha256(m.read_bytes()).hexdigest() in doc
    from src.experiments.phase5_readout import main
    assert main(["--make-manifest"]) == 2            # refuses to overwrite a pre-registered manifest

"""Step 0: verify API authentication with ONE minimal request before any experiment.

Reads OPENAI_API_KEY strictly from `.env` (never printed or logged). Records model,
API configuration, temperature, seed, timestamp, the provider-reported model/fingerprint,
token usage, and the planned call counts of the experiments (from their dry-run plans).

Exit codes: 0 = authenticated, 3 = BLOCKED_NO_API_KEY, 1 = request failed (error recorded).

Usage: python -m src.utils.api_check [--model gpt-4.1-mini]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from src.utils.llm import BLOCKED_STATUS, MissingAPIKeyError, read_key_from_dotenv, redact
from src.utils.run_metadata import REPO_ROOT, package_versions

OUT = REPO_ROOT / "results/api_check/api_check.json"
PLANS = {
    "phase2_meme_clean": REPO_ROOT / "results/meme_clean/plan.json",
    "phase6_summarization": REPO_ROOT / "results/summarization_laundering/plan.json",
    "phase5_llm_readout": REPO_ROOT / "results/phase5_llm_readout/plan.json",
}


def planned_calls() -> dict[str, object]:
    out: dict[str, object] = {}
    for k, p in PLANS.items():
        out[k] = json.loads(p.read_text()).get("planned_calls") if p.exists() else "no plan.json (run --dry-run)"
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", default="gpt-4.1-mini")
    args = ap.parse_args(argv)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rec: dict[str, object] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "OpenAI", "endpoint": "chat.completions (default base URL)",
        "key_source": ".env only (value never recorded)",
        "model": args.model, "temperature": 0, "seed": 0, "max_tokens": 5,
        "sdk_versions": package_versions(["openai"]),
        "planned_calls": planned_calls(),
    }
    try:
        key = read_key_from_dotenv("OPENAI_API_KEY")
    except MissingAPIKeyError as e:
        rec.update(status=BLOCKED_STATUS, error=str(e))
        OUT.write_text(json.dumps(rec, indent=2))
        print(BLOCKED_STATUS, file=sys.stderr)
        return 3
    from openai import OpenAI
    try:
        r = OpenAI(api_key=key).chat.completions.create(
            model=args.model, temperature=0, seed=0, max_tokens=5,
            messages=[{"role": "user", "content": "Reply with the single word: OK"}])
    except Exception as e:  # recorded, not retried
        rec.update(status="AUTH_OR_REQUEST_FAILED", error_type=type(e).__name__, error=redact(str(e), key)[:1000])
        OUT.write_text(json.dumps(rec, indent=2))
        print(f"FAILED: {type(e).__name__}", file=sys.stderr)
        return 1
    u = r.usage
    rec.update(status="OK", response_model=r.model, system_fingerprint=getattr(r, "system_fingerprint", None),
               seed_parameter_accepted=True, response_text=r.choices[0].message.content,
               usage={"input_tokens": u.prompt_tokens, "output_tokens": u.completion_tokens, "calls": 1})
    OUT.write_text(json.dumps(rec, indent=2))
    print(json.dumps({k: rec[k] for k in ("status", "model", "response_model", "timestamp_utc")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

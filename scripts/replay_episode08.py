#!/usr/bin/env python3
"""Replay Episode 08's published aggregate without private benchmark inputs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


SCHEMA = "token-by-token.episode08.public-aggregate.v1"


def load_projection(path: Path) -> dict:
    if not path.is_file():
        raise ValueError(f"projection is not a regular file: {path}")
    if path.stat().st_size > 5_000_000:
        raise ValueError("projection exceeds the 5 MB replay limit")
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read projection: {exc}") from exc
    if not isinstance(document, dict) or document.get("schema") != SCHEMA:
        raise ValueError(f"expected schema {SCHEMA}")
    required = ("study_design", "headline", "matched_mixed_service", "denominators", "cost")
    missing = [name for name in required if name not in document]
    if missing:
        raise ValueError(f"missing required fields: {', '.join(missing)}")
    return document


def summarize(document: dict) -> dict:
    aggregate = document["headline"]["aggregate"]
    rates = {
        f"{row['arm']}@{row['rate_rps']:g}rps": f"{row['service_pass']}/{row['blocks']}"
        for row in document["matched_mixed_service"]
    }
    return {
        "schema": "token-by-token.episode08.replay-summary.v1",
        "complete_matched_pairs": document["study_design"]["primary_population"]["complete_matched_pairs"],
        "planned_matched_pairs": document["study_design"]["original_plan"]["paired_blocks"],
        "tp2_minus_replicas_visible_tpot_ms_per_token": aggregate["mean_tp2_minus_replicas_ms"],
        "relative_visible_tpot_reduction_percent": aggregate["relative_reduction_percent"],
        "service_pass_blocks": rates,
        "mixed_offers": document["denominators"]["mixed_offers"],
        "mixed_valid": document["denominators"]["mixed_valid"],
        "full_campaign_modeled_usd": document["cost"]["full_campaign_modeled_usd"],
        "billing_basis": document["cost"]["basis"],
        "qualification": document["headline"]["qualification"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projection", type=Path)
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args()
    try:
        result = summarize(load_projection(args.projection))
    except ValueError as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(f"Seven complete pairs from eight planned; result is descriptive.")
        print(f"TP2 minus replicas visible TPOT: {result['tp2_minus_replicas_visible_tpot_ms_per_token']:.3f} ms/token")
        print(f"Relative reduction: {result['relative_visible_tpot_reduction_percent']:.1f}%")
        print("Service-pass blocks: " + ", ".join(f"{key} {value}" for key, value in result["service_pass_blocks"].items()))
        print(f"Campaign cost: ${result['full_campaign_modeled_usd']:.4f} modeled, not a settled invoice")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import copy
import json
import math
import pytest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from experiment_plan import TEMPLATES, canonical_digest, validate_plan  # noqa: E402


def valid_plan():
    return json.loads((ROOT / "tests/fixtures/experiment-plan.valid.json").read_text())


def test_catalog_is_exact_canonical_zero_through_sixteen():
    catalog = json.loads((ROOT / "public-data/contracts/episode-catalog.v2.json").read_text())
    assert [episode["number"] for episode in catalog["episodes"]] == list(range(17))
    assert catalog["episodeNumbering"]["version"] == "episode-catalog.v2"
    assert catalog["episodeNumbering"]["oldToCurrent"] == {
        str(old): new for old, new in enumerate((0, 1, 2, 12, 13, 14, 15, 7, 3, 4, 5, 6, 8, 9, 10, 11, 16))
    }
    assert [episode["previousNumber"] for episode in catalog["episodes"]] == [0, 1, 2, 8, 9, 10, 11, 7, 12, 13, 14, 15, 3, 4, 5, 6, 16]
    assert catalog["episodes"][0]["evidence"] == "Exploratory recorded study"
    assert catalog["episodes"][1]["evidence"] == "Recorded exploratory H200 runtime comparison at tested loads; maximum sustainable rate not measured"
    assert catalog["episodes"][3]["evidence"].startswith("Recorded exploratory study")
    assert catalog["episodes"][4]["evidence"].startswith("Recorded descriptive latency study")
    assert all(
        episode["evidence"].startswith("Planned")
        for episode in catalog["episodes"]
        if episode["status"] == "planned"
    )
    mapping = catalog["episodeNumbering"]["oldToCurrent"]
    assert sorted(map(int, mapping)) == list(range(17))
    assert sorted(mapping.values()) == list(range(17))
    assert all(mapping[str(e["previousNumber"])] == e["number"] for e in catalog["episodes"])
    assert_catalog_native_capabilities(catalog)
    assert {TEMPLATES[f"episode-{n}-" + {11:"model-internals",12:"lora-qlora",13:"jev-decisions"}[n]]["track"] for n in (11,12,13)} == {"model","training","decision"}
    assert {
        template_id for template_id, template in TEMPLATES.items() if template["version"] == 3
    } == {
        "episode-4-speculative",
        "episode-5-moe",
        "episode-6-serving-tuneup",
        "episode-8-single-node-parallelism",
    }
    assert all(template["version"] in {2, 3} for template in TEMPLATES.values())



def assert_catalog_native_capabilities(catalog):
    """Recorded Episode08/09/10 guides expose aggregate learning, not native templates."""
    episodes = catalog["episodes"][1:]
    references = [e["templateId"] for e in episodes if "templateId" in e]
    assert len(references) == len(set(references))
    assert set(references) <= set(TEMPLATES)
    assert set(TEMPLATES) - set(references) == {"episode-15-saturation", "episode-9-multi-node-parallelism", "episode-8-single-node-parallelism"}
    aggregate_only = [e for e in episodes if "templateId" not in e]
    assert [e["number"] for e in aggregate_only] == [8, 9, 10]
    diagnostic = aggregate_only[2]
    assert diagnostic["status"] == "available"
    assert diagnostic["guide"] == "episodes/10-kv-cache-correctness/README.md"
    assert "aggregate arithmetic replay" in diagnostic["evidence"]
    assert "native rerun not public" in diagnostic["evidence"]
    assert (ROOT / diagnostic["guide"]).is_file()
    episode = aggregate_only[1]
    assert episode["status"] == "available"
    assert episode["guide"] == "episodes/09-kv-cache-quantization/README.md"
    assert "aggregate arithmetic replay" in episode["evidence"]
    assert "native rerun not public" in episode["evidence"]
    guide = ROOT / episode["guide"]
    text = guide.read_text()
    for verifier in ("verify.py", "verify-validity.py"):
        assert (guide.parent / verifier).is_file()
        assert f"python3 episodes/09-kv-cache-quantization/{verifier}" in text


def test_catalog_rejects_unknown_native_template_reference():
    catalog = json.loads((ROOT / "public-data/contracts/episode-catalog.v2.json").read_text())
    catalog["episodes"][8]["templateId"] = "unknown-native-template"
    with pytest.raises(AssertionError):
        assert_catalog_native_capabilities(catalog)


def test_catalog_rejects_false_kv_native_capability():
    catalog = json.loads((ROOT / "public-data/contracts/episode-catalog.v2.json").read_text())
    # Even a real legacy template cannot turn the aggregate-only KV guide into
    # a native benchmark. Preserve the saturation implementation unreferenced.
    catalog["episodes"][9]["templateId"] = "episode-15-saturation"
    with pytest.raises(AssertionError):
        assert_catalog_native_capabilities(catalog)


def test_valid_plan_and_deterministic_digest():
    plan = valid_plan()
    assert validate_plan(plan) == []
    assert canonical_digest(plan) == canonical_digest(copy.deepcopy(plan))
    changed = copy.deepcopy(plan); changed["workload"]["requests"] += 1
    assert canonical_digest(plan) != canonical_digest(changed)


def test_unknown_keys_and_tampered_safety_are_rejected():
    plan = valid_plan(); plan["endpoint_url"] = "anything"
    assert validate_plan(plan)
    plan = valid_plan(); plan["execution_authorized"] = True
    assert "Safety constants were changed." in validate_plan(plan)


def test_wrongly_typed_import_fields_are_rejected_without_crashing():
    plan = valid_plan(); plan["optimizations"]["draft_model_id"] = 7
    assert validate_plan(plan)
    plan = valid_plan(); plan["quality"]["require_schema_validity"] = "yes"
    assert validate_plan(plan)
    plan = valid_plan(); plan["model"]["template_id"] = ""
    assert validate_plan(plan)


def test_nonfinite_ranges_and_incompatible_combinations_are_rejected():
    plan = valid_plan(); plan["slos"]["ttft_ms"] = math.nan
    assert validate_plan(plan)
    plan = valid_plan(); plan["hardware"]["gpu_count"] = 0
    assert validate_plan(plan)
    plan = valid_plan(); plan["optimizations"]["speculative_method"] = "draft_model"
    assert validate_plan(plan)
    plan = valid_plan(); plan["workload"]["arrival_rate_rps"] = 1
    assert validate_plan(plan)
    plan = valid_plan(); plan["optimizations"]["attention_backend"] = "magic"
    assert validate_plan(plan)


def test_money_is_decimal_string_and_unknown_compatibility_stays_unverified():
    plan = valid_plan(); plan["cost"]["desired_budget_usd"] = 5.0
    assert validate_plan(plan)
    registry = json.loads((ROOT / "public-data/contracts/capabilities.v1.json").read_text())
    assert all(item["verifiedOn"] is None for item in registry["capabilities"])
    assert any(item["state"] == "requires_preflight" for item in registry["capabilities"])


def test_schema_is_closed_and_declares_planning_constants():
    schema = json.loads((ROOT / "schemas/experiment-plan.schema.json").read_text())
    assert schema["additionalProperties"] is False
    assert schema["properties"]["planning_only"]["const"] is True
    assert schema["properties"]["execution_ready"]["const"] is False
    assert schema["properties"]["execution_authorized"]["const"] is False

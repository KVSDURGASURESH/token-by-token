from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "public-data/episode-08-aggregate.v1.json"
SCRIPT = ROOT / "scripts/replay_episode08.py"


def load_module():
    spec = importlib.util.spec_from_file_location("replay_episode08", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_replay_summary_preserves_partial_study_boundary():
    module = load_module()
    projection = module.load_projection(DATA)
    summary = module.summarize(projection)
    assert summary["complete_matched_pairs"] == 7
    assert summary["planned_matched_pairs"] == 8
    assert summary["service_pass_blocks"]["tp2@4rps"] == "7/7"
    assert summary["service_pass_blocks"]["replicas@4rps"] == "4/7"
    assert "descriptive" in summary["qualification"]


def test_projection_is_aggregate_only():
    projection = json.loads(DATA.read_text())
    text = DATA.read_text().lower()
    assert len(projection["aggregate_cells"]) == 112
    assert len(projection["depth_windows"]) == 42
    assert "request_id" not in text
    assert "endpoint" not in text or '"endpoint_client": "not_included"' in text
    assert "raw prompt" not in text


def test_rejects_wrong_schema(tmp_path: Path):
    module = load_module()
    hostile = tmp_path / "wrong.json"
    hostile.write_text('{"schema":"other"}')
    try:
        module.load_projection(hostile)
    except ValueError as exc:
        assert "expected schema" in str(exc)
    else:
        raise AssertionError("wrong schema was accepted")

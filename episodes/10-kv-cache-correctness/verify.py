"""Verify the integrity and arithmetic of the Episode 10 diagnostic package."""

import csv
import hashlib
import json
import math
import re
import stat
from decimal import Decimal, localcontext
from pathlib import Path


FILES = {'reader-exercise.md', 'exercise-cases.json', 'aggregate.json', 'diagnostic-cell-goodput.csv', 'check_exercise.py', 'quality.csv', 'README.md', 'graph-data.json', 'current.json', 'telemetry-summary.json', 'cost.json', 'recovery.json', 'telemetry-series.json', 'exercise.py', 'effective-config.json', 'verify.py', 'terminal.json', 'make_exercise.py', 'exercise-oracle.json'}
HEX_DIGEST = re.compile(r"[0-9a-f]{64}")
DECIMAL_AMOUNT = re.compile(r"[0-9]{1,6}(?:\.[0-9]{1,40})?")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON member")
    return result


def read_json(data):
    def reject_constant(_):
        raise ValueError("nonfinite JSON number")

    return json.loads(data, object_pairs_hook=unique_object, parse_constant=reject_constant)


def fields(obj, names):
    require(type(obj) is dict and obj.keys() == set(names.split()), "unexpected object fields")


def exact(obj, expected):
    fields(obj, " ".join(expected))
    for key, value in expected.items():
        require(type(obj[key]) is type(value) and obj[key] == value, f"invalid {key}")


def count(number, max_value):
    require(type(number) is int and 0 <= number <= max_value, "invalid count")
    return number


def verify_manifest(folder):
    expected = FILES | {"evidence-manifest.json"}
    require({p.name for p in folder.iterdir()} == expected, "unexpected package entries")
    data = {}
    for name in expected:
        path = folder / name
        metadata = path.lstat()
        require(stat.S_ISREG(metadata.st_mode) and metadata.st_size <= 8_000_000,
                f"invalid package file {name}")
        data[name] = path.read_bytes()

    manifest = read_json(data["evidence-manifest.json"])
    fields(manifest, "schema_version evidence_class files source_sha256")
    require(manifest["schema_version"] == "episode10.public_manifest.v1", "manifest version")
    require(manifest["evidence_class"] == "recorded_diagnostic", "manifest class")
    sources = manifest["source_sha256"]
    fields(sources, "reviewed_projection recovery_projection terminal_projection current_evidence effective_configuration")
    require(sources["terminal_projection"] == hashlib.sha256(data["terminal.json"]).hexdigest(), "terminal source binding")
    for digest in sources.values():
        require(type(digest) is str and HEX_DIGEST.fullmatch(digest), "invalid source digest")

    rows = manifest["files"]
    require(type(rows) is list and len(rows) == len(FILES), "manifest file count")
    remaining = set(FILES)
    for row in rows:
        fields(row, "file bytes sha256")
        name = row["file"]
        require(type(name) is str and name in remaining, "unexpected or repeated manifest path")
        remaining.remove(name)
        require(count(row["bytes"], 8_000_000) == len(data[name]), f"size mismatch for {name}")
        require(row["sha256"] == hashlib.sha256(data[name]).hexdigest(),
                f"digest mismatch for {name}")
    return read_json(data["aggregate.json"])


def verify_schedule(schedule):
    fields(schedule, "diagnosis validation acceptance confirmation warmup all")
    expected = {
        "diagnosis": (128, 128),
        "validation": (64, 0),
        "acceptance": (16, 0),
        "confirmation": (384, 0),
        "warmup": (92, 32),
    }
    for phase, (scheduled, offered) in expected.items():
        exact(schedule[phase], {
            "scheduled": scheduled, "offered": offered, "unoffered": scheduled - offered,
        })
    exact(schedule["all"], {
        field: sum(schedule[phase][field] for phase in expected)
        for field in ("scheduled", "offered", "unoffered")
    })


def verify_diagnosis(diagnosis, schedule):
    fields(diagnosis, "P0 P1")
    qualified = []
    caps = 0
    for prompt, arm in diagnosis.items():
        fields(arm, "strata scheduled offered transport_valid correct finished_incorrect_valid_json capped timeout latency_all latency_correct")
        require(arm["strata"].keys() == {"lookup_4096", "lookup_24576", "sort_4096", "sort_24576"},
                "unexpected strata")
        for stratum in arm["strata"].values():
            fields(stratum, "scheduled correct capped finished_incorrect_valid_json")
            require(count(stratum["scheduled"], 16) == 16, "stratum size")
            require(sum(count(stratum[key], 16) for key in
                        ("correct", "capped", "finished_incorrect_valid_json")) == 16,
                    "stratum outcome denominator")
        scheduled = sum(row["scheduled"] for row in arm["strata"].values())
        correct = sum(row["correct"] for row in arm["strata"].values())
        capped = count(arm["capped"], scheduled - correct)
        exact({key: value for key, value in arm.items() if key not in {"strata", "latency_all", "latency_correct"}}, {
            "scheduled": scheduled, "offered": scheduled, "transport_valid": scheduled,
            "correct": correct, "finished_incorrect_valid_json": sum(
                row["finished_incorrect_valid_json"] for row in arm["strata"].values()
            ),
            "capped": capped, "timeout": 0,
        })
        require(capped == sum(row["capped"] for row in arm["strata"].values()), "stratum cap sum")
        for population, denominator in (("latency_all", scheduled), ("latency_correct", correct)):
            metrics = arm[population]
            fields(metrics, "ttft_ms tpot_ms e2e_ms")
            for row in metrics.values():
                fields(row, "eligible excluded p50 p95")
                require(count(row["eligible"], denominator) + count(row["excluded"], denominator)
                        == denominator, "latency eligibility denominator")
                if row["eligible"]:
                    require(all(type(row[key]) in (int, float) and math.isfinite(row[key])
                                for key in ("p50", "p95")) and 0 <= row["p50"] <= row["p95"],
                            "invalid latency quantiles")
                else:
                    require(row["p50"] is None and row["p95"] is None, "unavailable latency quantiles")
        if all(row["correct"] >= 15 for row in arm["strata"].values()):
            qualified.append(prompt)
        caps += capped
    require(sum(arm["offered"] for arm in diagnosis.values()) == schedule["diagnosis"]["offered"],
            "diagnosis offer count")
    require(not qualified, "diagnostic stop contradicts prompt qualification")
    return caps


def verify_cost(cost):
    fields(cost, "compute_modeled_usd storage_upper_usd modeled_total_usd contingency_usd conservative_total_usd provider_billed_usd billing_status")
    require(cost["provider_billed_usd"] is None and cost["billing_status"] == "unposted_at_read",
            "billing status")
    amounts = {}
    for key in ("compute_modeled_usd", "storage_upper_usd", "modeled_total_usd",
                "contingency_usd", "conservative_total_usd"):
        text = cost[key]
        require(type(text) is str and DECIMAL_AMOUNT.fullmatch(text), "invalid USD amount")
        amounts[key] = Decimal(text)
    with localcontext() as context:
        context.prec = 50
        rounding_tolerance = Decimal("1e-26")
        require(abs(amounts["compute_modeled_usd"] + amounts["storage_upper_usd"]
                    - amounts["modeled_total_usd"]) <= rounding_tolerance, "modeled total")
        require(abs(amounts["modeled_total_usd"] + amounts["contingency_usd"]
                    - amounts["conservative_total_usd"]) <= rounding_tolerance, "conservative total")


def verify_aggregate(data):
    fields(data, "schema_version episode protocol status configuration schedule diagnosis paired_correctness diagnosis_capped warmup_capped selected_prompt confirmation cleanup cost observability")
    exact({key: data[key] for key in ("schema_version", "episode", "protocol", "status")}, {
        "schema_version": "episode10.diagnostic_aggregate.v1", "episode": 10,
        "protocol": "EP10-KV-CORRECTNESS-PROMPT-R1", "status": "stopped_diagnostic",
    })
    exact(data["configuration"], {
        "model": "Qwen/Qwen3-32B", "model_revision": "9216db5781bf21249d130ec9da846c4624c16137",
        "gpu": "NVIDIA H200", "gpu_count": 1, "engine": "SGLang", "engine_version": "0.5.23",
        "flashinfer_version": "0.7.2", "weight_dtype": "BF16", "kv_dtype": "BF16",
        "bf16_allocated_kv_buffer_bytes": 38658899968, "bf16_logical_cache_slots": 147456,
        "tensor_parallel_degree": 1, "request_concurrency": 16, "engine_max_running": 16,
        "mixed_chunk": False, "output_cap_tokens": 1024,
    })
    verify_schedule(data["schedule"])
    caps = verify_diagnosis(data["diagnosis"], data["schedule"])
    pairs = data["paired_correctness"]
    fields(pairs, "lookup_4096 lookup_24576 sort_4096 sort_24576")
    for key, pair in pairs.items():
        fields(pair, "both_correct neither_correct p0_only p1_only")
        require(sum(count(value, 16) for value in pair.values()) == 16, "paired denominator")
        for prompt in ("P0", "P1"):
            require(pair["both_correct"] + pair[f"{prompt.lower()}_only"]
                    == data["diagnosis"][prompt]["strata"][key]["correct"], "paired correctness")
    require(count(data["diagnosis_capped"], 128) == caps, "diagnosis cap total")
    count(data["warmup_capped"], data["schedule"]["warmup"]["offered"])
    require(data["selected_prompt"] is None, "stop cannot select a prompt")
    exact(data["confirmation"], {
        "status": "unoffered_after_diagnostic_stop", "planned_pairs": 6,
        "observed_pairs": 0, "fp8_offered": 0, "goodput_ratio": None,
        "ratio_ci95": None, "measured_fp8_geometry": None,
    })
    exact(data["cleanup"], {"permanent_deletion_verified": True})
    exact(data["observability"], {"passed_queries": 10, "native_sampling": "one cell-end snapshot per recorded cell, after drain"})
    verify_cost(data["cost"])


def verify_recovery(data):
    require(data["status"] == "failed_canary_qualification", "recovery status")
    populations = data["populations"]
    for row in populations.values():
        require(all(type(value) is int and value >= 0 for value in row.values()), "recovery counts")
        require(row["scheduled"] == row["offered"] + row["unoffered"], "recovery denominator")
        require(row["offered"] == row["qualified_correct"] + row["failed"], "recovery outcomes")
    require(populations["S"]["qualified_correct"] == 6 and populations["S"]["offered"] == 8
            and data["canary_required_correct"] == 8, "canary result")
    require(sum(row["correct"] for row in data["canary_by_stratum"].values()) == 6
            and sum(row["offered"] for row in data["canary_by_stratum"].values()) == 8,
            "canary strata")
    require(all(populations[key]["offered"] == 0 for key in ("D", "V", "A", "C")),
            "unreached recovery stages")
    require(sum(row["unoffered"] for key, row in populations.items() if key != "warmup") == 592
            and populations["warmup"]["unoffered"] == 92, "unoffered recovery schedule")
    exact(data["confirmation"], {"pairs": 0, "ratio": None, "confidence_interval": None,
                                 "optimization_claim_allowed": False})
    first, second = data["failure_signatures"]
    require(first["returned_codes"] + first["omissions"] == first["required_codes"] == 32
            and first["completion_tokens"] + first["unused_generation_budget"] == 4096
            and first["finish_reason"] == "stop" and first["remaining_codes_ordered"] is True,
            "omission signature")
    require(second["finish_reason"] == "length" and second["reasoning_tokens"]
            == second["completion_tokens"] == 4096 and second["final_characters"] == 0,
            "reasoning exhaustion signature")
    require(data["lifecycle"]["permanent_deletion_verified"] is True, "recovery cleanup")
    cost = data["cost"]
    with localcontext() as context:
        context.prec = 50
        total = Decimal(cost["recovery_compute_modeled_usd"]) + Decimal(cost["recovery_storage_modeled_usd"])
        require(total == Decimal(cost["recovery_compute_plus_storage_modeled_usd"]), "recovery cost")
        require(total + Decimal(cost["recovery_fixed_contingency_usd"])
                == Decimal(cost["recovery_guard_upper_including_contingency_usd"]), "recovery guard")
        require(abs(total + Decimal(cost["prior_compute_plus_storage_modeled_usd"])
                    - Decimal(cost["cumulative_compute_plus_storage_modeled_usd"])) < Decimal("1e-26"),
                "cumulative cost")


def verify_terminal(data):
    require(data["schema"] == "episode10.public-terminal-projection.r3"
            and data["protocol_id"] == "EP10-SCHEMA-BUDGET-R3"
            and data["status"] == "preflight_checker_error_no_inference", "terminal identity")
    exact(data["execution"], {
        "allocations": 1, "retries": 0, "engine_starts": 0, "warmup_offers": 0,
        "measured_offers": 0, "scored_rows": 0, "scheduled_offers": 976,
        "unoffered": 976, "observed_model_failures": 0, "observed_accuracy": None,
    })
    require([(r["phase"], r["scheduled"]) for r in data["phases"]] ==
            [("warmup", 112), ("P", 16), ("D", 256), ("V", 64), ("A", 16), ("C", 512)], "phase schedule")
    for rows in (data["phases"], data["by_phase_arm_stratum"]):
        require(sum(r["scheduled"] for r in rows) == 976, "terminal denominator")
        for r in rows:
            require(r["scheduled"] == r["unoffered"] and r["observed_accuracy"] is None
                    and all(r[k] == 0 for k in ("offered", "terminal", "correct", "observed_failures")), "unoffered population")
    p = data["primary"]
    require(p["available"] is False and p["ratio"] is None and p["ci95"] is None
            and p["completed_pairs"] == 0 and p["planned_pairs"] == 8, "missing primary")
    require(all(data["missingness"][k] is None for k in
                ("TTFT", "E2E", "p95", "p99", "final_TPOT", "native_KV_density", "throughput")), "missing metrics")
    require(data["permanent_deletion_verified"] is True, "terminal cleanup")
    require(all(data["suitability"][k] is False for k in
                ("substantial_benchmark_goal_met", "compression_comparison_available",
                 "improvement_claim_allowed", "standalone_success_episode_supported")), "claim bounds")
    f = data["post_terminal_correction"]
    require(f["native_checks_pending"] is True and f["focused_regression"]["native_CUDA_not_verified"] is True
            and f["focused_regression"]["status"] == "pass" and f["new_paid_actions"] is False
            and f["actual_benchmark_outcome_changed"] is False, "CPU correction limits")
    cost = data["cost"]
    require(cost["posted_run_invoice_usd"] is None and cost["usd_per_correct"] is None, "invoice/denominator unavailable")
    with localcontext() as context:
        context.prec = 50
        def near(left, key):
            require(abs(left - Decimal(cost[key])) <= Decimal("1e-26"), key)
        new = Decimal(cost["compute_modeled_usd"]) + Decimal(cost["storage_upper_modeled_usd"])
        near(new, "new_time_based_modeled_usd")
        near(new + Decimal(cost["new_fixed_non_time_allowance_usd"]), "new_full_conservative_modeled_usd")
        total = new + Decimal(cost["previous_attributed_compute_storage_modeled_usd"])
        near(total, "combined_time_based_models_excluding_all_fixed_allowances_usd")
        near(total + Decimal(cost["new_fixed_non_time_allowance_usd"]), "combined_prior_time_cost_plus_new_full_model_usd")


def verify_current(folder):
    data = read_json((folder / "current.json").read_bytes())
    require(data["schema"] == "episode10.public-package.current.r8"
            and data["protocol_id"] == "EP10-SCHEMA-BUDGET-R3"
            and data["operational_revision"] == "checker-fix-r1", "current identity")
    manifest = read_json((folder / "evidence-manifest.json").read_bytes())
    require(data["source_public_evidence_sha256"] == manifest["source_sha256"]["current_evidence"], "current source")
    pop = data["populations"]
    expected = {"P": (16, 12, 2, 2), "D": (256, 180, 33, 43),
                "V": (64, 46, 12, 6), "A": (16, 9, 5, 2), "C": (0, 0, 0, 0),
                "warmup": (48, 13, 26, 9)}
    for phase, (offered, correct, wrong, capped) in expected.items():
        row = pop[phase]
        require((row["offered"], row["correct"], row["normal_stop_wrong"], row["capped"])
                == (offered, correct, wrong, capped), "phase outcomes")
        require(row["scheduled"] == row["offered"] + row["unoffered"]
                and row["terminal"] == offered == correct + wrong + capped
                and row["timeout"] == row["transport_or_usage_invalid"] == 0, "phase denominator")
        if offered == 0:
            require(row["correct_over_offered"] is None and row["correct_over_scheduled"] is None,
                    "unoffered accuracy unavailable")
        for key in ("scheduled", "offered", "correct", "unoffered", "capped", "normal_stop_wrong"):
            require(sum(r[key] for r in data["phase_arm_stratum"] if r["stage"] == phase) == row[key],
                    "stratum denominator")
    measured = [pop[p] for p in ("P", "D", "V", "A")]
    require(sum(r["offered"] for r in measured) == 352
            and sum(r["correct"] for r in measured) == 247
            and pop["C"]["unoffered"] + pop["warmup"]["unoffered"] == 576, "current totals")
    audit = data["schema_semantic_and_budget_audit"]["measured"]
    require(audit["normal_stop_schema_exact"] == audit["normal_stops"] == 299
            and audit["normal_stop_wrong"] == 52 and audit["capped"] == 53
            and audit["capped_with_whitespace_run_gt100"] == 53, "format vs semantics")
    q = data["qualification"]
    require(q["validation_observed"] == {"lookup:4096": 15, "lookup:24576": 15,
                                        "sort:4096": 10, "sort:24576": 6}
            and q["validation_required_per_stratum"] == 15 and q["validation_passed"] is False,
            "fresh validation failure")
    require(q["acceptance_observed"] == {"BF16": 5, "FP8": 4}
            and q["acceptance_required_per_arm"] == 8 and q["acceptance_passed"] is False,
            "acceptance failure")
    require(q["primary_available"] is False and q["primary_ratio"] is None
            and q["primary_ci95"] is None and q["confirmation_quality"] is None
            and all(v is None for v in q["confirmation_empirical_deltas"].values()), "no primary")
    cells = data["diagnostic_cell_metrics"]
    require(len(cells) == 12 and sum(r["offered"] for r in cells) == 352, "cell denominator")
    for row in cells:
        require(row["metric_status"] == "diagnostic_only" and row["timing_valid"] is True
                and row["offered"] == row["terminal"] == row["correct"] + row["normal_stop_wrong"] + row["capped"],
                "diagnostic cell")
        require(math.isclose(row["goodput"], row["correct"] / row["seconds"], rel_tol=1e-12), "cell rate")
    native = data["native_cache_audit"]
    require(len(native) == 12, "native cells")
    for row in native:
        bf16 = row["arm"] == "BF16"
        slots, bytes_per_slot, padding = (147456, 262144, 4194304) if bf16 else (294912, 131072, 2097152)
        require(row["slots"] == slots and row["logical_payload_bytes"] == slots * bytes_per_slot == 36 * 1024**3,
                "logical cache arithmetic")
        require(row["deduplicated_physical_bytes"] == row["logical_payload_bytes"] + padding
                and row["padding_alignment_bytes"] == padding and row["tensor_views"] == 128
                and row["unique_storages"] == 64 and row["native_byte_audit_verified"] is True,
                "deduplicated physical bytes")
        require(row["scale_numeric_values"] is None and row["scale_metadata_bytes"] is None
                and row["allocator_overhead_bytes"] is None, "unobserved cache metadata")
    require(sum(r["accept_at_budget3072"] for r in native) == 44
            and sum(r["accept_before_budget3072"] for r in native) == 308, "measured closure counts")
    life = data["lifecycle"]
    require(life["permanent_deletion_verified"] is True and life["full_export_integrity_passed"] is True
            and life["engine_starts"] == 12 and life["actual_offers"] == 400, "lifecycle")
    cost = read_json((folder / "cost.json").read_bytes())
    require(cost == data["cost"] and cost["invoice_usd"] is None
            and cost["confirmation_dollar_per_correct"] is None
            and cost["old_contingencies_are_incurred_expense"] is False, "current cost scope")
    with localcontext() as context:
        context.prec = 70
        def amount(key):
            return Decimal(cost[key])
        def near(left, key):
            require(abs(left - amount(key)) <= Decimal("1e-25"), key)
        time = amount("current_gpu_modeled_usd") + amount("current_storage_upper_modeled_usd")
        near(time, "current_time_based_modeled_usd")
        near(time + amount("current_fixed_allowance_usd"), "current_full_conservative_modeled_usd")
        near(amount("earlier_attributed_time_before_failed_R3_usd") + amount("failed_original_R3_time_usd"),
             "pre_current_time_models_including_failed_R3_usd")
        total = time + amount("pre_current_time_models_including_failed_R3_usd")
        near(total, "cumulative_time_models_excluding_all_allowances_usd")
        reserve = amount("current_fixed_allowance_usd") + amount("failed_original_R3_allowance_separate_usd")
        near(total + reserve, "cumulative_time_models_plus_latest_two_allowances_usd")
        near(total + reserve + amount("old_original_and_recovery_contingencies_usd"),
             "alternative_all_time_plus_all_four_fixed_reserves_usd")
        near(amount("current_full_conservative_modeled_usd") / Decimal(247),
             "current_full_model_with_allowance_usd_per_correct_measured")
    config = read_json((folder / "effective-config.json").read_bytes())
    require(hashlib.sha256((folder / "effective-config.json").read_bytes()).hexdigest()
            == manifest["source_sha256"]["effective_configuration"], "configuration source binding")
    require(len(config["server_cells"]) == 12
            and {r["cell_id"] for r in config["server_cells"]} == {r["cell_id"] for r in cells}, "observed config cells")
    for row in config["server_cells"]:
        args = row["observed_server_args"]
        require(args["dtype"] == "bfloat16" and args["tp_size"] == args["dp_size"] == 1
                and args["context_length"] == 32768 and args["schedule_policy"] == "fcfs"
                and args["constrained_json_disable_any_whitespace"] is False
                and row["actual_decode_graph_batches"] == [1, 2, 4, 8, 12, 16], "recorded runtime configuration")
    for key, cap, budget in (("measured", 4096, 3072), ("warmup", 1024, 64)):
        rows = config["frozen_request_settings"][key]
        require(len(rows) == 1 and rows[0]["max_tokens"] == cap
                and rows[0]["custom_params"]["thinking_budget"] == budget and rows[0]["seed"] == 1909,
                "frozen request settings")
    graph = read_json((folder / "graph-data.json").read_bytes())
    require(graph["diagnostic_cell_goodput"] == cells and graph["quality"] == data["phase_arm_stratum"]
            and graph["native_bytes"] == native and graph["primary"] == {"available": False, "ci95": None, "ratio": None}
            and graph["historical_noncausal"] is True, "graph data source agreement")
    for filename, expected_rows in (("diagnostic-cell-goodput.csv", cells), ("quality.csv", data["phase_arm_stratum"])):
        with (folder / filename).open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        require(len(rows) == len(expected_rows), "CSV rows")
        for row, expected_row in zip(rows, expected_rows):
            for key in row:
                value = expected_row[key]
                if value is None:
                    require(row[key] == "", "missing CSV value")
                elif type(value) is float:
                    require(math.isclose(float(row[key]), value, rel_tol=1e-12), "CSV number")
                else:
                    require(row[key] == str(value), "CSV source agreement")
    summaries = read_json((folder / "telemetry-summary.json").read_bytes())
    require(summaries == data["telemetry_summary"] == graph["telemetry_summary"], "telemetry summary source")
    telemetry = read_json((folder / "telemetry-series.json").read_bytes())
    require(telemetry["interpolation"] is False and telemetry["mechanism_attribution_qualified"] is False,
            "telemetry claim boundary")
    native_keys = set("arm capacity_tokens cell_id elapsed_seconds free_tokens kind producer_resolution_ns queued_requests running_requests stage used_tokens".split())
    gpu_keys = set("arm cell_id device_used_bytes elapsed_seconds kind power_watts producer_resolution_ns stage utilization_percent".split())
    allowed_cells = {r["cell_id"] for r in cells}
    for sample in telemetry["samples"]:
        require(sample.keys() in (native_keys, gpu_keys) and sample["cell_id"] in allowed_cells
                and type(sample["elapsed_seconds"]) in (int, float) and sample["elapsed_seconds"] >= 0,
                "sanitized relative-time sample")
    require(len(telemetry["samples"]) == sum(r["native_samples"] + r["gpu_samples"] for r in summaries),
            "telemetry sample denominator")


if __name__ == "__main__":
    try:
        folder = Path(__file__).resolve().parent
        verify_aggregate(verify_manifest(folder))
        verify_recovery(read_json((folder / "recovery.json").read_bytes()))
        verify_terminal(read_json((folder / "terminal.json").read_bytes()))
        verify_current(folder)
    except (OSError, ValueError, TypeError, AttributeError, KeyError, RecursionError) as error:
        raise SystemExit(f"Episode 10 verification failed: {error}") from None
    print("PASS: current/historical integrity, qualification, cache bytes, configuration, diagnostic/telemetry and lifecycle cost arithmetic")

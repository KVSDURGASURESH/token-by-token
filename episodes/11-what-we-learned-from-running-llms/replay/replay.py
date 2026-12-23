"""Replay the recorded Episode 11 aggregate comparisons with Python 3.10+."""
import argparse
import itertools
import json
from pathlib import Path
from statistics import mean

EVIDENCE = Path(__file__).with_name("evidence.json")
ARM_IDS = "ABCD"
HISTORY_IDS = "RU"
BLOCK_IDS = (1, 2, 3, 4)


def average_cells(blocks):
    cells = []
    for arm, history in itertools.product(ARM_IDS, HISTORY_IDS):
        selection = [blocks[(number, arm, history)] for number in BLOCK_IDS]
        cached_ids = set().union(*(row["cached_input_ids_histogram"] for row in selection))
        if len(cached_ids) != 1:
            raise ValueError("Expected one observed cached-ID count for each arm and history.")
        cells.append({
            "arm": arm,
            "history": history,
            "first_text_ms": round(mean(row["first_text_ms"] for row in selection), 2),
            "added_pause_ms": round(mean(added_pause(row) for row in selection), 2),
            "correct_arrivals": sum(row["correct_arrivals"] for row in selection),
            "native_cached_ids_per_arrival": int(cached_ids.pop()),
        })
    return cells


def added_pause(row):
    return row["burst_mean_max_gap_ms"] - row["quiet_mean_max_gap_ms"]


def paired_differences(blocks, number):
    comparisons = {}
    for metric in ("T", "P"):
        def value(arm, history):
            row = blocks[(number, arm, history)]
            return row["first_text_ms"] if metric == "T" else added_pause(row)

        for arm in "AC":
            comparisons[f"{metric}_{arm}_R_minus_U"] = value(arm, "R") - value(arm, "U")
        for arm in "ABC":
            comparisons[f"{metric}_D_minus_{arm}_R"] = value("D", "R") - value(arm, "R")
        comparisons[f"{metric}_C_minus_A_R"] = value("C", "R") - value("A", "R")
        for enabled, disabled in (("B", "A"), ("D", "C")):
            recurring = value(enabled, "R") - value(disabled, "R")
            unrelated = value(enabled, "U") - value(disabled, "U")
            comparisons[f"{metric}_{enabled}_minus_{disabled}_U"] = unrelated
            comparisons[f"{metric}_{enabled}_minus_{disabled}_interaction"] = recurring - unrelated
    return comparisons


def recovery_label(values, first_text_margin, pause_margin):
    for arm in "AC":
        if (abs(values[f"T_{arm}_R_minus_U"]) > first_text_margin
                or abs(values[f"P_{arm}_R_minus_U"]) > pause_margin):
            return "inconclusive_off_history_drift"
    if values["T_C_minus_A_R"] <= 0 or values["P_C_minus_A_R"] >= 0:
        return "tradeoff_not_reproduced"
    if values["T_D_minus_C_R"] > -first_text_margin or values["P_D_minus_A_R"] > -pause_margin:
        return "practical_recovery_targets_not_met"
    first_text = values["T_D_minus_A_R"]
    added_pause_ms = values["P_D_minus_C_R"]
    if first_text <= 0 and added_pause_ms <= 0:
        return "full_recovery"
    if first_text <= first_text_margin and added_pause_ms <= pause_margin:
        return "within_margin"
    return "partial_gains"


def replay(evidence):
    if evidence.get("schema") != "token-by-token.capstone-replay.v1" or evidence.get("episode") != 11:
        raise ValueError("Expected Episode 11 aggregate evidence.")
    blocks = {(row["block"], row["arm"], row["history"]): row for row in evidence["blocks"]}
    if len(evidence["blocks"]) != len(blocks) or set(blocks) != set(itertools.product(BLOCK_IDS, ARM_IDS, HISTORY_IDS)):
        raise ValueError("Expected one burst/quiet pair for each block, arm and history.")
    for row in blocks.values():
        expected = evidence["study"]["workload"]["arrivals_per_burst"]
        if not expected == sum(row["cached_input_ids_histogram"].values()) == row["correct_arrivals"]:
            raise ValueError("Burst arrival coverage does not match the recorded workload.")
        if row["foreground_streams_per_replay"] != evidence["study"]["workload"]["foreground_per_replay"]:
            raise ValueError("Foreground coverage does not match the recorded workload.")
    for column in ("first_text_ms", "burst_mean_max_gap_ms", "quiet_mean_max_gap_ms"):
        if not all(0 <= row[column] < float("inf") for row in blocks.values()):
            raise ValueError(f"Invalid milliseconds in {column}.")
    cells = average_cells(blocks)
    paired = [paired_differences(blocks, number) for number in BLOCK_IDS]
    comparisons = {}
    for contrast in paired[0]:
        values = [block[contrast] for block in paired]
        comparisons[contrast] = {
            "block_differences_ms": values,
            "mean_ms": mean(values),
            "range_ms": [min(values), max(values)],
            "leave_one_block_out_ms": [mean(values[:i] + values[i + 1:]) for i in range(len(values))],
        }

    margins = (evidence["recovery"]["first_text_margin_ms"], evidence["recovery"]["added_pause_margin_ms"])
    label = recovery_label({name: stats["mean_ms"] for name, stats in comparisons.items()}, *margins)
    leave_one_out = [
        recovery_label({name: stats["leave_one_block_out_ms"][i] for name, stats in comparisons.items()}, *margins)
        for i in range(len(BLOCK_IDS))
    ]
    for stats in comparisons.values():
        for field, value in stats.items():
            stats[field] = [round(item, 2) for item in value] if isinstance(value, list) else round(value, 2)
    return {"cells": cells, "comparisons": comparisons, "recovery": {
        "classification": label, "leave_one_block_out": leave_one_out,
        "fragile": any(candidate != label for candidate in leave_one_out),
    }}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Check the supplied publication summaries.")
    args = parser.parse_args()
    try:
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        result = replay(evidence)
        if args.verify:
            recorded = {field: evidence[field] for field in ("cells", "comparisons")}
            recorded["recovery"] = {key: evidence["recovery"][key] for key in result["recovery"]}
            if result != recorded:
                raise ValueError("Replayed results differ from the supplied summaries.")
            print("Verified 8 cells, 20 paired contrasts, 4 omitted-block verdicts and the primary verdict.")
            return
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, TypeError, KeyError, ValueError) as error:
        parser.exit(1, f"Episode 11 replay failed: {error}\n")


if __name__ == "__main__":
    main()

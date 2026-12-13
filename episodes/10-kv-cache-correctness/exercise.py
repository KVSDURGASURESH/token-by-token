"""Synthetic sorting fixture and strict grader. Uses the Python standard library."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def decode(text):
    def reject(value):
        raise ValueError("nonfinite number")
    return json.loads(text, object_pairs_hook=unique, parse_constant=reject)


def generate(seed, count):
    require(1 <= count <= 128, "choose 1 through 128 cases")
    cases = []
    for index in range(count):
        prefix = f"public-sort-v1/{seed}/{index}"
        records = [{"rank": 100 + item * 27,
                    "code": hashlib.sha256(f"{prefix}/{item}".encode()).hexdigest()[:8]}
                   for item in range(32)]
        records.sort(key=lambda row: hashlib.sha256((prefix + row["code"]).encode()).digest())
        require(len({row["code"] for row in records}) == 32, "code collision")
        cases.append({"id": f"case-{index:03d}", "records": records,
                      "instruction": "Return only a JSON array of all 32 CODE strings ordered by numeric RANK ascending, each exactly once.",
                      "context": "Neutral background. " * (8 if index % 2 == 0 else 2048)})
    return {"schema": "synthetic-sort.v1", "seed": seed, "cases": cases}


def oracle(case):
    require(set(case) == {"id", "records", "instruction", "context"}, "case fields")
    rows = case["records"]
    require(type(rows) is list and len(rows) == 32, "32 records required")
    for row in rows:
        require(set(row) == {"rank", "code"} and type(row["rank"]) is int
                and type(row["code"]) is str, "record format")
    require(len({row["rank"] for row in rows}) == len({row["code"] for row in rows}) == 32,
            "unique ranks and codes required")
    return [row["code"] for row in sorted(rows, key=lambda row: row["rank"])]


def verdict(expected, response):
    if response is None:
        return {"correct": False, "missing": True, "capped": False, "omitted": 32}
    require(set(response) == {"id", "final", "finish_reason", "completion_tokens", "reasoning_tokens",
                             "latency_seconds", "cost_usd", "track"}, "response fields")
    require(response["track"] in ("model-only", "tool-assisted"), "track")
    require(response["finish_reason"] in ("stop", "length", "error"), "finish reason")
    require(type(response["final"]) is str, "final must contain original final text")
    for name in ("completion_tokens", "reasoning_tokens"):
        require(type(response[name]) is int and response[name] >= 0, name)
    require(response["reasoning_tokens"] <= response["completion_tokens"], "token accounting")
    for name in ("latency_seconds", "cost_usd"):
        require(type(response[name]) in (int, float) and math.isfinite(response[name])
                and response[name] >= 0, name)
    try:
        answer = decode(response["final"])
        valid = type(answer) is list and all(type(item) is str for item in answer)
    except ValueError:
        answer, valid = None, False
    values = answer if valid else []
    return {"correct": valid and answer == expected and response["finish_reason"] == "stop",
            "missing": False, "capped": response["finish_reason"] == "length",
            "valid_json": valid, "returned": len(values), "omitted": len(set(expected) - set(values)),
            "extras": len(set(values) - set(expected)), "duplicates": len(values) - len(set(values)),
            "exact": valid and answer == expected,
            **{key: response[key] for key in ("finish_reason", "completion_tokens", "reasoning_tokens",
                                              "latency_seconds", "cost_usd", "track")}}


def grade(cases, responses):
    require(set(cases) == {"schema", "seed", "cases"} and cases["schema"] == "synthetic-sort.v1",
            "case schema")
    require(type(responses) is list and 1 <= len(cases["cases"]) <= 128, "case/response list")
    ids = [case["id"] for case in cases["cases"]]
    require(len(set(ids)) == len(ids), "duplicate case")
    indexed = {}
    for row in responses:
        require(row["id"] in ids and row["id"] not in indexed, "unknown or duplicate response")
        indexed[row["id"]] = row
    rows = [{"id": case["id"], **verdict(oracle(case), indexed.get(case["id"]))}
            for case in cases["cases"]]
    require(len({row["track"] for row in responses}) <= 1, "grade tracks separately")
    return {"evidence_class": "reader_supplied_synthetic_exercise", "seed": cases["seed"],
            "scheduled": len(rows), "offered": len(responses),
            "correct": sum(row["correct"] for row in rows),
            "capped": sum(row["capped"] for row in rows), "missing": sum(row["missing"] for row in rows),
            "rows": rows}


def selfcheck():
    cases = generate("selfcheck", 8)
    require(cases == generate("selfcheck", 8), "determinism")
    expected = oracle(cases["cases"][0])
    base = {"id": "case-000", "final": json.dumps(expected), "finish_reason": "stop",
            "completion_tokens": 300, "reasoning_tokens": 0, "latency_seconds": 0,
            "cost_usd": 0, "track": "tool-assisted"}
    require(verdict(expected, base)["correct"], "exact fixture")
    variants = [{"final": json.dumps(expected[:-1])},
                {"final": json.dumps(expected[:-1] + [expected[0]])},
                {"final": json.dumps(list(reversed(expected)))},
                {"final": "prose " + json.dumps(expected)},
                {"finish_reason": "length"}, {"final": ""},
                {"final": json.dumps(expected + ["extra"])}]
    for delta in variants:
        require(not verdict(expected, {**base, **delta})["correct"], "negative fixture")
    require(grade(cases, [])["missing"] == 8, "missing offers")
    try:
        grade(cases, [base, base])
    except ValueError:
        pass
    else:
        raise ValueError("duplicate accepted")
    print("PASS: synthetic selfcheck only; deterministic cases, exact fixture, seven wrong/capped variants, missing and duplicate responses")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("cases")
    make.add_argument("--seed", required=True)
    make.add_argument("--count", type=int, default=8)
    make.add_argument("--output", type=Path, required=True)
    score = commands.add_parser("grade")
    score.add_argument("--cases", type=Path, required=True)
    score.add_argument("--responses", type=Path, required=True)
    score.add_argument("--output", type=Path, required=True)
    commands.add_parser("selfcheck")
    args = parser.parse_args()
    if args.command == "selfcheck":
        selfcheck()
        return
    if args.command == "cases":
        result = generate(args.seed, args.count)
    else:
        result = grade(decode(args.cases.read_text()), decode(args.responses.read_text()))
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as error:
        raise SystemExit(f"Exercise failed: {error}") from None

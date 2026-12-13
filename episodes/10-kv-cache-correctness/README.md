# More cache slots, but the quality gate still failed

The corrected Episode 10 campaign exercised BF16 and FP8 key-value (KV) caches with BF16 model weights. It produced useful diagnostic evidence, then failed the declared semantic qualification. The planned confirmation never ran. There is **no qualified FP8 optimization result**, primary ratio or confidence interval.

## Current recorded result

Twelve engine starts on one NVIDIA H200 offered 352 measured requests and 48 unscored warmups. All 400 offered requests terminated, without timeouts or invalid transport/usage. Of the measured responses, **247 were correct, 52 stopped normally with wrong answers, and 53 reached the 4,096-token total cap**. Every one of the 299 normal-stop measured responses matched the answer-free schema; valid format did not guarantee correct content.

| Phase | BF16 correct/offered | FP8 correct/offered | Interpretation |
| --- | ---: | ---: | --- |
| Development P | 12/16 | Unoffered | Diagnostic |
| Four paired D blocks | 86/128 | 94/128 | Diagnostic |
| Fresh validation V | 46/64 | Not scheduled | Failed |
| Fresh acceptance A | 5/8 | 4/8 | Both failed |
| Confirmation C | Unoffered | Unoffered | Primary unavailable |

Validation required at least 15/16 in each stratum. Lookup achieved 15/16 at both lengths; sorting achieved 10/16 short and 6/16 long. Acceptance required 8/8 in each arm. Both acceptance arms completed before the declared stop. Confirmation's 512 measured requests and 64 warmups were unoffered, not model failures or 0% accuracy. The four D pairs cannot substitute for eight C pairs. The requested confirmation benchmark remains incomplete.

All 53 measured capped responses had final-channel whitespace runs over 100 characters, with a maximum of 63,298. This is an observed failure signature, not proof that trimming whitespace would repair semantics. Wrong normal stops included missing, spurious, duplicate and misordered values; cause counts overlap. Preserve all failures, elapsed time and consumed tokens. Do not hardcode gold membership or ordering into the schema.

## What the cache audit establishes

Both caches held **38,654,705,664 logical bytes (36 GiB)**: BF16 had 147,456 usable slots at 262,144 bytes/slot; logical FP8/e4m3fn had 294,912 at 131,072 bytes/slot. Deduplicating 128 tensor views over 64 unique storages gives physical storage of 38,658,899,968 bytes for BF16 and 38,656,802,816 for FP8, including 4,194,304 and 2,097,152 padding bytes respectively. Summing each view's storage double-counts. FP8's raw storage is uint8; its logical dtype is float8_e4m3fn. These are cache buffers, not whole-device VRAM. Numeric scales and separate scale/allocator overhead remain unobserved.

In the D cells, FP8 sampled maximum occupancy of 255,120–281,904 tokens, above BF16's 147,456-slot pool; BF16 maxima were 142,240–147,328. Sampled running requests reached 16 for FP8 and 11–12 for BF16. Correct goodput was higher in all four FP8 D cells. These finite diagnostics are consistent with use of extra token space; they do not establish doubled serving capacity, quality equivalence or a confirmed optimization gain.

[Diagnostic cell data](diagnostic-cell-goodput.csv), [quality denominators](quality.csv), [graph data](graph-data.json), [sanitized telemetry samples](telemetry-series.json) and [telemetry summaries](telemetry-summary.json) retain failure-inclusive windows from first actual offer through last terminal, including dispatch and drain. All offered cells passed timing/dispatch checks. Native queue sampling met 95% coverage at 200 ms source cadence. GPU polling was dense, but the averaging interval was unreported, so causal mechanism attribution remains unavailable. Samples are observed, not interpolated.

All-terminal and correct-only latency populations are separate in [current.json](current.json). Correct-only latency is selected; pooled p95 is descriptive. First received reasoning/generated content and first final content have separate TTFT measures. P99 and exact final TPOT are unavailable.

## Recorded configuration and checker correction

[effective-config.json](effective-config.json) contains only allowlisted observations from all 12 started cells plus frozen measured/warmup request settings. This is a record, not a launch recipe. Qwen3-32B used BF16 weights, context length 32,768, FCFS scheduling, chunked prefill 4,096, static memory fraction 0.8 and page size 16. Tensor parallelism and data parallelism degrees were each 1. Data parallelism serves independent requests with full-model replicas; tensor parallelism splits model tensors/computation across GPUs. Inference request-level data parallelism differs from training's synchronized gradient updates.

Radix cache and mixed chunking were disabled. Observed decode CUDA graph batches were 1, 2, 4, 8, 12 and 16; the literal prefill backend field was disabled. The configuration retains all graph flags and null fields rather than inferring absent metadata. The grammar backend was XGrammar with strict thinking enabled. Measured requests used temperature 0.6, top-p 0.95, top-k 20, seed 1909, a total cap of 4,096 and an in-think budget of 3,072. Warmups used a total cap of 1,024 and in-think budget 64. Answer constraints specify shape, not gold values.

The earlier preflight checker wrongly rejected an allowed early reasoning close. The free source/CPU correction is now supplemented by four actual native feature tests and offered native mask/closure records. Measured records show 44 at-budget closures and 308 earlier closures, with final grammar active. Usage reached 3,073 reasoning tokens on 44 responses, consistent with counting the forced closing token too. Early closure is allowed; semantic qualification still failed. Historical [terminal.json](terminal.json) preserves the separate zero-offer attempt, not the current outcome.

## Full lifecycle accounting

The current compute/storage time model is **$7.9932571**, or **$8.2432571** including its $0.25 allowance. It includes setup, warmups, failed/capped work, export and cleanup through verified permanent deletion. Provisional balance movement was $7.8802902; no attributed invoice is available.

Prior time models total $2.8591009, including the failed original R3 once. Combined time models are $10.8523580. Including the failed-R3 and current $0.25 allowances gives $11.3523580; adding the older $0.50 contingencies gives an alternative $11.8523580. Allowances and contingencies are assumptions, not incurred fees or taxes. Current whole-lifecycle modeled cost per 247 correct diagnostic responses is about $0.03337 with its allowance. Confirmation cost per correct request is undefined. Exact accounting is in [cost.json](cost.json).

## Reproduce the learning exercise

The [four fresh instructional cases](reader-exercise.md) are separate from campaign evidence. No model outputs or success rate are supplied. Keep [teacher gold](exercise-oracle.json) out of the model request. The cases teach lookup, sorting and independent checks of format, cardinality and semantics; they do not reproduce served-token lengths, runtime or performance.

To regenerate fixtures without altering this integrity-checked package, copy `make_exercise.py` to a separate empty directory and run it there. Compare its two JSON outputs byte-for-byte with the bundled [cases](exercise-cases.json) and oracle. Save each first actual parsed final array in a JSON object keyed by case ID outside the package, retain missing/capped outcomes as incomplete, and run:

```sh
python3 -I -B check_exercise.py ../reader-outputs.json
```

The checker includes every planned case in the denominator and reports format, cardinality and exact semantics separately. A finite exercise score is not a production reliability or optimization result. The earlier eight/32-case synthetic sorting client below remains a separate optional learning challenge.

## Historical context, kept separate

P0/P1 scored 24/64 and 22/64; both had sorting 0/32. The later reasoning canary scored 6/8. The original failed R3 offered zero requests. The corrected campaign has correct sorting answers, but cases, prompts, reasoning/schema settings, sampling, caps and sample sizes changed. This is not a causal historical comparison. Historical aggregate files below remain unchanged.

## Historical original diagnosis: can clearer instructions recover correct answers?

Episode 09 left open whether FP8 key-value (KV) caching could preserve useful work. Episode 10 first tested whether a clarification could establish a reliable BF16 baseline. A Qwen3-32B server on one H200 processed matched lookup and sorting tasks at two input lengths. P0 kept the original instructions. P1 clarified the requested output fields and counts. Both used BF16 weights and cache, with mixing off. The same 64 cases ran under each prompt across four paired blocks at closed-loop concurrency 16.

| Task | Input tokens | P0 exact correct | P1 exact correct |
| --- | ---: | ---: | ---: |
| Lookup | 4,096 | 13/16 | 13/16 |
| Lookup | 24,576 | 11/16 | 9/16 |
| Sorting | 4,096 | 0/16 | 0/16 |
| Sorting | 24,576 | 0/16 | 0/16 |
| **Total** | | **24/64** | **22/64** |

A correct request needed the exact ordered JSON array, the native stop reason, and a complete stream with consistent usage. Neither prompt reached 15/16 in every task and length group. The protocol stopped before independent validation. FP8 acceptance and paired confirmation never ran, so that historical protocol left FP8 cache capacity, quantization effects and correct-request throughput unmeasured.

The run offered 128 diagnosis requests and 32 unscored warmups. Four diagnosis responses and one warmup reached the 1,024-token cap. The other 78 incorrect diagnosis responses were valid JSON and stopped normally. The diagnosis did not isolate the cause of the sorting failure. The full schedule includes 524 unoffered requests after the stop. Those include 464 scored requests and 60 warmups. The aggregate includes descriptive p50 and p95 latency in milliseconds with eligible and excluded counts for all diagnosis work and correct-only work. TTFT is time from send to first content. End-to-end latency runs from send to terminal response. TPOT measures elapsed time from first to last content divided by output tokens minus one. Ten recorded Grafana queries passed. Request panels include warmups, and native panels use eight cell-end snapshots after drain.

The modeled charge through verified permanent deletion was $1.62 including the storage allowance. The conservative total was $1.87 including a $0.25 contingency. Provider billing was unposted at reconciliation.

## Verify this package

With Python 3.10 or later, run this from the package directory.

```sh
python3 -I -B verify.py
```

The verifier checks the manifest, historical and current count/cost arithmetic, distinct protocol stops, native byte arithmetic, recorded configuration and the sanitized diagnostic/telemetry projections. The package contains 20 files and uses the Python standard library. It rechecks public aggregate arithmetic and instructional fixtures. Native inference and re-scoring of the sealed campaign require private inputs and runtime. Manifest hashes support byte-integrity checks against the selected copy.

## Historical recovery outcome

The bundled R thinking, sampling and 4,096-token completion profile scored **6/8** on a new canary. Lookup at both input lengths and short sorting scored 2/2 each. Long sorting scored 0/2. This small canary had a higher observed score than the earlier diagnosis, on different cases, allocation, sample size and generation settings. It establishes neither an improvement estimate nor an isolated effect of thinking.

The required 8/8 gate failed. Held-out validation and every optimization arm remained unoffered. A long-sort answer stopped normally with 31 of 32 codes, all 31 in order, despite 1,537 unused completion tokens. Another used all 4,096 tokens in reasoning and returned no final answer. Each expected compact answer fit in 264 tokens. The underlying failure cause remains unresolved. Grammar alone cannot enforce complete membership, and raising the cap alone has not fixed the omission.

The recovery offered eight scored requests and four warmups, with warmups scoring 3/4 diagnostically. It retained 592 unoffered measured requests and 92 unoffered warmups. Recovery compute/storage was modeled at $0.64935279605, or $0.89935279605 with its separate contingency. At that historical stage, cumulative modeled compute/storage was about $2.27 including the earlier allocation; the latest cumulative estimate is above. Both allocations were permanently deleted. Billing remains unposted. Recovery data are in recovery.json.

## Reader challenge

Reach 100% exact correctness on the eight specified synthetic cases below, then freeze your approach and test 32 fresh cases with a new seed. Keep the oracle unchanged. Publish all wrong, omitted, capped and missing outcomes alongside completion and reasoning tokens, latency and cost. A perfect finite test score still needs broader validation for production reliability.

This small exercise generates public synthetic sorting tasks with 32 unique codes and numeric ranks. Its short/long background text is measured in characters. It does not reproduce the frozen private tasks, their tokenizer lengths, lookup workload or native runtime. The selfcheck solves fixtures programmatically to test the grader. That result is fixture evidence only.

Run these commands from the package directory with Python 3.10 or later. Write generated files in a separate directory so the package integrity verifier can continue to enforce its file allowlist.

```sh
python3 -I -B exercise.py selfcheck
python3 -I -B exercise.py cases --seed challenge-v1 --count 8 --output ../challenge-cases.json
python3 -I -B exercise.py grade --cases ../challenge-cases.json --responses ../challenge-responses.json --output ../challenge-report.json
python3 -I -B exercise.py cases --seed fresh-reader-chosen-seed --count 32 --output ../fresh-cases.json
python3 -I -B exercise.py grade --cases ../fresh-cases.json --responses ../fresh-responses.json --output ../fresh-report.json
```

Supply one response per offered case in a JSON list. Each response has this shape. Replace final with the exact unmodified final-answer text from your experiment and replace the example measurements with your recorded values.

```json
[{"id":"case-000","final":"[]","finish_reason":"stop","completion_tokens":2,"reasoning_tokens":0,"latency_seconds":0.5,"cost_usd":0.001,"track":"model-only"}]
```

The example empty array fails. A successful response must contain all 32 codes exactly once in rank order and have finish_reason stop. Markdown wrappers, added prose, omitted or duplicate codes, wrong order, capped responses and absent answers fail. Missing response rows remain in the scheduled denominator. Duplicate or unknown response IDs are rejected.

Use your own inference integration if you choose to call a model. Record model/revision, prompt/template, sampling, total and reasoning/final budgets, tokenizer, concurrency and provider accounting with your results. This package supplies generation and grading only. Existing public client rehearsal commands have no supported native Episode 10 inference path.

Investigate count and membership checks, extraction versus sorting versus serialization, and reasoning versus final-answer budgets as untested hypotheses. Keep model-only and tool-assisted system results in separate runs. If tools sort or validate before final output, record that assistance, every model call and its costs. Freeze the model-only track to one scored response per case, with no hidden retries, answer repair or extraction from reasoning. Further attempts need separate experiment identities and retained failed rows. Freeze before generating the fresh seed, retain every fresh case, and report any tuning after inspection as a new experiment.

## What’s next

Episode 11, **Slurm and Kubernetes orchestration**, is planned. A dependable BF16 baseline for these structured tasks remains an open scientific question. The separately planned two-host tensor-parallelism study remains unexecuted.

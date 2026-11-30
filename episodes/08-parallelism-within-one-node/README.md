# Episode 08 — Parallelism within one node

This package replays the reviewed aggregate evidence for a same-host comparison of data parallelism (DP) and tensor parallelism (TP). Both used two H100 SXM 80 GB GPUs in total, Qwen3-30B-A3B at BF16 and SGLang 0.5.23.

## Layouts compared

DP was compared with TP as two ways to use the same two-GPU budget:

- DP used two independently launched full-model engines, each configured with TP=1 and DP=1. Each GPU served different requests with its own queue and KV state, and a least-outstanding-request gateway routed each request to one engine. This is request-level DP serving, not a native single-process SGLang `--dp 2` launch. The immutable aggregate key for this arm is `replicas`.
- TP used one engine configured with TP=2 and DP=1: major model tensors were sharded across the two GPUs, and both GPUs cooperated on each request and generated tokens while exchanging intermediate results over the GPU interconnect. The immutable aggregate key for this arm is `tp2`.

DP and TP can be combined in other systems. This experiment compared only the two recorded layouts above. Communication time, bandwidth, transfer volume and collective counts were not measured, so the package does not attribute the observed latency difference to a specific communication mechanism.

## What was measured

The original study planned eight paired blocks and two separate communication-trace legs. Seven matched blocks completed. Block 8 is retained as supplementary evidence because its TP leg was interrupted; neither trace leg ran. The public headline is therefore descriptive and does not claim the predeclared eight-pair estimate or confidence interval.

Across the seven complete pairs, TP's equal-weighted mean block-median visible TPOT was 0.750 ms/output token lower than the DP result, a 17.7% reduction relative to the DP mean. At 4 requests/s, TP passed the joint service targets in 7/7 matched windows and DP passed 4/7. Both arms passed 7/7 at 0.5 and 2 requests/s.

These results apply to the recorded host, model, runtime, workload and static allocations. They do not show that TP is universally better, and the unrun traces cannot attribute the latency difference to inter-GPU communication or any single mechanism.

## Workload and denominators

- Inputs were measured at exactly 1,024 and 6,144 tokens. Mixed windows used a 75%/25% class mix.
- Valid primary requests produced 512 measured output tokens. The request cap was also 512; that equality was observed here and is not assumed by the replay.
- Isolated service used 32 requests per arm per block. Mixed load used 240-second windows at 0.5, 2 and 4 offered requests/s.
- Mixed traffic was open loop with a 256-request client in-flight ceiling. That ceiling qualified client dispatch; it is separate from the servers' 32-request total runtime capacity. The DP gateway chose the least-outstanding server and alternated ties.
- Each input class needed at least 95% of offers to jointly meet scheduled TTFT ≤2,000 ms, visible TPOT ≤50 ms/output token and largest visible gap ≤250 ms. Each window also required at least 99% valid completion.
- The seven-pair primary population contains 22,288 offers and 22,283 valid requests. Five invalid mixed requests remain in offered and service denominators.
- Incoming-request TTFT and visible streaming gaps are separate metrics. Qualified load and service-pass status are separate from client dispatch qualification.

## Replay

Requires Python 3.11 or newer and no third-party packages:

```bash
python3 scripts/replay_episode08.py public-data/episode-08-aggregate.v1.json
python3 scripts/replay_episode08.py public-data/episode-08-aggregate.v1.json --json
```

This is an aggregate replay. It does not ship raw prompts, raw per-request rows, a client for an existing endpoint, model weights, the private native harness or provider-launch automation. A passing replay reproduces the published arithmetic and boundaries; it does not reproduce native GPU performance.

The timing workload was length-controlled streaming generation. Deterministic semantic known-answer smoke passed 4/8 cases in each arm; its task-validity result remains separate from transport/token timing, and private prompt text and case-level details are not distributed.

## Cost and provenance

The full campaign cost is approximately $49.9975, modeled from compute plus a disk allowance. It is not a settled invoice. Wallet recharge is not counted as experimental expense, and this public-package preparation added $0 of GPU spend.

The JSON projection binds the retained aggregate-ledger hashes. Private archives, prompts, endpoints, account/provider identifiers, regions and raw failure frames remain excluded. Report a mismatched digest or schema as a provenance failure rather than substituting another source.

## Troubleshooting and rollback

- A schema error means the replay and projection versions do not match; use the script and data from the same reviewed package.
- A missing-field error means the data is incomplete and must not be interpreted.
- Unsupported endpoint or native-launch requests are outside this package; do not infer those capabilities from replay success.
- Roll back by reverting the Episode 08 files together. Do not retain a new script with old data or new data with an old receipt.

Package ownership and release integration remain with the Token by Token maintainers. Push, merge, repository visibility and release require separate authorization and live default-branch verification.

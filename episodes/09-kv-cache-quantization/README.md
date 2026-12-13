# Twice the KV slots. Where’s the useful work?

The original Qwen3-8B/H100 study logged 262,144 BF16 versus 524,288 FP8 KV slots at fixed cache memory. Its baseline failed quality. That allocation result does not establish twice the useful serving capacity, and is not a newly measured 32B allocation gain.

A separate Qwen3-32B/H200 study collected 256 fresh requests across four matched blocks. Exact correct counts were 22/23/23/22 out of 64 for BF16/off, FP8/off, BF16/mixed and FP8/mixed. Every condition scored 0/32 sorting. No reliable quality-preserving optimization benefit or general FP8 degradation is established. Historical episodes' timing validity and semantic correctness are distinct; this package makes no claim that all prior episodes passed a uniform quality test.

## Read and reproduce the published arithmetic

Requirements: Python 3.10 or later; standard library only. From the repository root:

```sh
python3 episodes/09-kv-cache-quantization/verify.py
python3 episodes/09-kv-cache-quantization/verify-validity.py
python3 -m unittest discover -s tests -p 'test_episode09_public_package.py' -v
```

[Study methods and metrics](STUDY-README.md) define request populations, four-block rates, output caps, TPOT versus token ITL, full campaign cost and reproduction limits. [Validity and failure audit](VALIDITY-README.md) explains all-64 oracle reconstruction, substantive wrong arrays and unresolved model causes. [32B results/configuration](primary-32b-aggregate.json), [original 8B projection](original-8b-aggregate.json) and [sanitized validity counts](publication-validity.json) keep the two studies separate. The evidence manifest binds every local file and accepted aggregate source identities without exposing private source paths.

The verifier reproduces aggregate arithmetic and checks file integrity. It does not reconstruct private task prompts, replay saved responses, recompute every statistic, execute an endpoint client or launch a native GPU benchmark. The exact workload/scorer, raw streams and native runtime/runner closure are private and not distributed. No paid path or credential setup is offered. A passing replay is not native reproducibility or scientific quality qualification.

## Operator decision and open question

Count correct work and qualify the baseline before adopting a serving optimization. The independent audit validates every frozen primary oracle, while the cause of model failure remains unproved. Prompt/template consistency does not attest the internal server token IDs or reasoning state. Incorrect and capped work remains in the reported rate denominator.

**Can we keep the memory savings—and get more correct work?**

[Episode10](../10-kv-cache-correctness/README.md) follows this question with a separate KV-cache correctness diagnostic: its qualification failed, and no primary optimization result is available. The reviewed two-host design is preserved unexecuted in the [unnumbered future queue](../../docs/roadmap.md#unnumbered-deferred-future-queue), because exact topology and a priced launch window remain unverified. Historical evidence retains the planning labels that applied when it was recorded. Current campaign resource upper is $16.1016 including all 13 allocations and cleanup, with billing pending; it is not an invoice. Historical cumulative estimates are not added to it.

## Ownership, revisions and release

The episode coordinator routes scientific review to Evidence & Story and package review to Public Package. Keep accepted data immutable; on verification failure retain the candidate and issue a corrected revision. The aggregate manifests contain no secrets, provider handles, raw examples or native launch recipes. Only the finite public allowlist belongs in a release; private receipts and source-bound operational proof are excluded.

This directory is a local release candidate. Publication, push, merge, deployment and media replacement require their existing separate authority and predecessor checks. No remote default-branch, live dashboard or CI completion is claimed by the local verifier. Preserve supported historical study identities and accepted series assets.

# Token by Token — Inference Lab roadmap

**Token by Token** is the working name for this learning series; **Inference Lab** is its tagline. Episodes 00, 01, and 03 have recorded public studies. Episode 04 has recorded descriptive latency measurements, but every speed difference remains pending task-specific output adjudication and is not a correctness or losslessness claim. Episode 02 and Episodes 05 onward are **planned**. This roadmap does not authorize GPU spending or claim that planned integrations or experiments already exist.

This is the canonical sixteen-part map of future work. The main serving path is **measurement → equal-work baseline → single-GPU optimization and capacity → parallelism → routing and operations**. Sections 12–14 are companion studies to take alongside that path, not prerequisites for the next optimization experiment. The roadmap supports the [three capstone project families](capstone-projects.md); it does not create a fourth project.

## Evidence contract for every stage

Benchmarking and quality evaluation answer different questions and must travel together.

- **Benchmarking** measures resource use and service behavior: TTFT, TPOT, end-to-end latency, throughput, SLO-qualified goodput, memory, errors and cost under a declared workload.
- **Quality evaluation** measures whether an output or decision is useful and correct: task accuracy, semantic correctness, citation support, abstention, schema compliance and task-specific acceptance thresholds.

A faster configuration that fails the quality gate is not a winner. A quality comparison with uncontrolled prompts, decoding or workloads does not explain runtime behavior. Each measured lab therefore fixes the work contract, records both result classes and reports tradeoffs rather than collapsing them into one score.

For service experiments, preserve request and repetition IDs, input/output token counts, stop reasons, stream-event timestamps, warmup state, errors and request class. Record the exact model, tokenizer/template hashes, image digest, harness commit, runtime flags, hardware and pricing basis. Capture runtime queue, prefill, decode, KV-cache and scheduler counters when exposed, plus host, GPU and network telemetry at a documented sampling interval. Correlate request traces with OpenTelemetry, service metrics in Prometheus/Grafana and GPU counters from DCGM where supported. A missing metric stays unavailable with its reason.

Pooled percentiles, per-repetition percentiles and confidence intervals are different objects. Use uncertainty estimates appropriate to independent repetitions. Do not claim that a fixed sample count automatically makes p99 reliable, and never reconstruct request distributions from aggregate p50/p95/p99.

Packaging, accelerator visibility, reproducible inputs and bounded cleanup are prerequisites for every paid experiment. Episode 14 is a dedicated reliability/containment study, not the first time those prerequisites are checked. New speculative and MoE profiles remain unverified until model/runtime compatibility and the full local execution path are demonstrated.

## The experiment map

**Numbering provenance:** this is `episode-catalog.v2`, effective 2026-10-02. Historical evidence, handoffs and result packs keep the Episode 0–16 numbers recorded under `episode-catalog.v1`; use the explicit old-to-current map in `public-data/contracts/episode-catalog.v2.json` when comparing them with this roadmap. On November 12, 2026, the planned saturation study moved from slot 15 to Episode 07. The intervening planned topics each moved one slot later. Versioned rehearsal presets and stored results retain their original numbers.

### 1. Measurement and quality contracts

Choose a use case and declare its output contract, quality gate, latency SLO, memory ceiling and budget. Create deterministic natural-stop and fixed-output workload modes, raw-request export and a repetition policy. Keep schema validity separate from semantic correctness.

**Evidence:** versioned workload and quality sets, declared thresholds and denominators, exact provenance, raw per-request records and a report schema that can retain failed or inconclusive results.

### 2. Equal-work runtime baseline

Compare the same model, corpus, template, output contract and sampling settings across an HF/PyTorch control, vLLM and SGLang where compatible. Randomize or counterbalance execution order. Keep cold start separate from steady state, and compare output-length distributions before interpreting throughput.

**Evidence:** selected images and kernels, tokenizer/template hashes, per-repetition TTFT and end-to-end latency, output lengths, stop reasons, correctness checks, errors, device telemetry and attributable cost.

### 3. Prefix reuse

Within each runtime, compare cache enabled and disabled where supported. Control exact shared-prefix ratios and separate cold from warm behavior. Keep the model revision, tenant or isolation context, tokenizer, adapters and other eligibility conditions fixed. Exact-token reuse is not semantic caching.

**Evidence:** eligible and reused tokens, cache-hit definition, KV capacity, evictions or recomputation, prefill duration, TTFT and SLO-qualified goodput. Reset cache state between the appropriate arms.

### 4. Speculative decoding

Compare a target-only baseline with a runtime-verified compatible draft or proposal path. Hold model, quality contract and workload fixed; record proposal acceptance, draft/verification overhead and memory. Test short and longer outputs separately. Structured-output compatibility is a separate control, not an assumed speedup.

**Evidence:** accepted tokens per step, target/draft/verification time, TTFT/TPOT, delivered token counts, task correctness, memory and full cost.

**Recorded Episode 04 disposition:** the valid vLLM and clean SGLang recovery projections each contain 72 paired primary comparisons across three draft configurations and two output classes. Descriptive median TPOT and end-to-end latency improved in every tested speculative cell, while TTFT was mixed and often regressed. Draft misses rose at more aggressive settings. Exact-output hashes differed in both runtimes and the task-specific oracle was unavailable, so all speed differences remain pending output adjudication; no setting is accepted as lossless, correct, or eligible for provider-serving selection. The earlier main-store SGLang HTTP-400 responses are setup-failure/RCA evidence only and are excluded from performance results. See the [allowlisted Episode 04 package](../episodes/04-speculative-decoding/README.md).

### 5. Mixture-of-experts inference

Fix one supported MoE model and runtime. Establish a single-device or minimum-fit baseline; vary only supported routing/batching settings with quality held fixed. Record total versus active parameters and expert routing skew. A dense-versus-MoE comparison is contextual unless output quality and work can be matched; it is not an architecture winner claim.

**Evidence:** total/active parameter basis, router/expert utilization, expert imbalance, memory residency, token throughput, TTFT/TPOT tails, output quality and cost.

### 6. Serving tune-up: prefill interference and batch invariance

The main study measures how a burst of long prompts affects active streams at two SGLang prefill chunk sizes. The second study compares SGLang batch invariance OFF and ON and uses separate GPU traces to investigate its cost. Hold delivered work fixed within each study. Attention backend and precision comparisons remain future work.

**Evidence:** effective settings, queue/prefill/decode timings by class, starvation/KV counters, verified kernel dispatch, memory, quality, latency, throughput and cost.

### 7. Prefill and decode disaggregation

Recorded Episode07 compares colocated and split prefill/decode serving under matched NVLink steady, burst and sustained-load conditions. Its [recorded aggregate guide](../episodes/07-prefill-and-decode-disaggregation/README.md) supports arithmetic replay; native rerun is not public. Preserve those recorded results rather than queuing a duplicate planned disaggregation study.

**Retained saturation planning note (no new publication slot assigned here):**

Replay the same mixed workload on one H200 with SGLang, increasing the offered arrival rate independently of completions. Find the highest tested rate that meets the first-token and streaming-pause targets, then compare batch invariance OFF and ON at a matched rate near that boundary. Use Episode 06 to choose and document the fixed scheduling configuration.

**Evidence:** predeclared TTFT/TPOT/end-to-end SLOs, warmup policy, request schedule, achieved rate, errors, client CPU/network load, latency distributions and cost per qualifying unit of work.

**Dashboard backlog:** add campaign-level quoted, accrued and reconciled cost with
coverage and billing basis; phase-level setup, warmup, measurement, retry and collection
allocation; cost per valid request, per one million delivered output tokens and per
qualified concurrent-user-hour; and performance-versus-cost views. A comparison may
select at most three episode views. It must deduplicate shared campaign charges and
measurements, disclose allocation assumptions, gate ratios on compatible denominators,
and show **Unavailable** rather than zero when evidence is incomplete.

### 8. Parallelism within one node

Recorded same-host request-level DP versus TP on the same two H100s: seven complete paired blocks. Aggregate replay is public; native reproduction is unavailable. Other DP/TP/PP/EP combinations are possible extensions, not additional recorded results. See the [recorded Episode08 guide](../episodes/08-parallelism-within-one-node/README.md).

**Evidence:** Seven complete paired blocks; the interrupted eighth TP leg is supplementary and the two communication-trace legs were unrun. Published aggregate replay verifies arithmetic, not native performance or a causal communication mechanism.

### 9. KV-cache quantization

Two separate recorded studies compare BF16 and FP8 KV caches with BF16 model weights. The original Qwen3-8B/H100 run logged 262,144 versus 524,288 KV slots at fixed cache memory, but failed baseline quality; this does not establish twice the useful serving capacity or a 32B allocation gain. The Qwen3-32B/H200 follow-up recorded 22/23/23/22 correct requests out of 64 for BF16/off, FP8/off, BF16/mixed and FP8/mixed, with 0/32 sorting in every condition. No reliable quality-preserving optimization benefit or general FP8 degradation is established; model-failure causes remain unproved. The [Episode09 guide](../episodes/09-kv-cache-quantization/README.md) offers aggregate arithmetic and integrity verification, not native benchmark reproduction.

**Evidence:** Exact per-arm cache identity and capacity, strict streamed-response validation, per-item correctness, paired-block goodput and uncertainty, quality non-inferiority, latency eligibility, finite-batch capacity bounds and full campaign cost including cleanup.

### 10. KV-cache correctness diagnostics

The [Episode10 guide](../episodes/10-kv-cache-correctness/README.md) records the corrected Qwen3-32B/H200 campaign:247 correct,52 wrong normal stops and53 capped responses among352 measured requests. All299 normal-stop responses matched the answer-free schema. Validation46/64 and acceptance5/8 BF16,4/8 FP8 failed qualification, leaving confirmation unoffered. BF16 and FP8 had147456 and294912 slots at36GiB logical cache each; higher correct goodput in four FP8 diagnostic cells is descriptive, not a qualified optimization result. The package provides aggregate arithmetic verification, sanitized observed telemetry/configuration and separate fresh instructional fixtures, not native benchmark reproduction.

**Evidence:** Quality denominators including all failures/caps, separate historical protocols, diagnostic cell windows, native logical/physical cache-byte audits, observed graph settings, latency eligibility and complete lifecycle cost through verified deletion. No primary ratio or confidence interval is available.

The displaced two-host study is preserved in the unnumbered future queue below.

### 11. What We Learned from Running LLMs

**S1E11 · The Inference Lab finale — recorded.** The [episode guide](../episodes/11-what-we-learned-from-running-llms/README.md) combines the season's separate findings with a matched prefix-cache/prefill-profile experiment: four main blocks on one H200, Qwen3-30B-A3B BF16 and SGLang 0.5.21. At 512-token chunks with recurring history, cache off/on moved first text from 582.40 to 140.59 ms and added streaming pause from 10.46 to 11.24 ms. Unrelated-history first text stayed near 581 ms. All 128 main burst answers were exact.

**Evidence:** Client event clocks, paired burst-minus-quiet streaming gaps, block variation, exact answer qualification, effective settings and lifecycle cost through verified deletion. The two chunk profiles also change prefill graph size. The public package replays sanitized aggregate arithmetic; it cannot rerun native GPU measurements. Earlier quality follow-ups and multi-node work remain open.

### 12. Model internals: weights to optimization

Use a small inspectable model to trace stored weights through embeddings, attention, the forward pass and logits. Then trace the backward pass through gradients, optimizer state and parameter updates. Connect these mechanisms to memory and compute costs without presenting the small-model exercise as a large-model benchmark.

**Evidence:** reproducible tensor-shape and parameter-count walkthroughs, attention inspection, gradient checks and optimizer-state accounting.

### 13. LoRA and QLoRA with held-out evaluation

Hold the dataset, prompt format, training budget and evaluation set fixed while comparing LoRA with QLoRA. In both cases the base weights remain frozen and low-rank adapters are trained; QLoRA quantizes the frozen base while gradients flow through it to the adapters. Record trainable parameters, base-weight precision, adapter configuration, peak memory, training time and checkpoint lineage. Evaluate both adapters on held-out task quality and serving behavior; successful training or lower loss alone does not establish improvement.

**Evidence:** deterministic lineage, learning curves, memory/time measurements, held-out quality results, uncertainty across repetitions where practical and inference cost for accepted adapters.

### 14. Jev and LLMs on labeled decision tasks

Compare Jev by TypeSafe AI with selected LLM approaches on the same labeled classification, routing or scoring tasks. Use Jev's typed decision forms, such as Choice, Score and Noul, only where they match the task contract. Define the decision inputs, allowed outputs, ground truth and scoring rules before running either system. Report decision accuracy, calibration where applicable, abstention or invalid outcomes, latency and cost. Keep this study separate from general text-generation rankings because it tests decision behavior under a shared task contract.

**Evidence:** versioned labeled task set, adapter or API configuration, exact decision schema, per-example outcomes, aggregate metrics with uncertainty and an error analysis. Product-specific integration details remain contingent on the selected Jev interface and version.

### 15. Packaging, accelerator preflight and memory containment

Build reproducible serving containers and verify the NVIDIA container runtime/CDI path, driver/library compatibility, model loading and streaming contract. Create controlled accelerator-not-visible and memory-pressure drills. Locate a repeatable KV-cache or OOM boundary and verify at least one admission, rejection or recovery control.

**Evidence:** immutable manifests and digests, compatibility matrix, effective launch flags, failure signatures, memory telemetry, client-visible behavior and verified recovery state.

### 16. Release gates, recovery and capstone synthesis

Combine promising settings for the declared use case and test interactions against the original baseline. Record regressions and reject configurations that miss the quality, latency or budget gate. Exercise cold/warm behavior, bounded admission, an intentionally bad candidate, rollback and recovery. Build a reproducible release candidate with dependency inventory, image/model digests and verified artifact provenance; record a controlled reliability drill for each selected failure mode. Trace retrieval through generation when the RAG capstone is ready, then produce the portfolio report and public demo from verified evidence.

**Evidence:** fixed workload and gates, repeated measurements, rejected configurations, immutable release manifest, pre-promotion rejection, recovery time, retained failure evidence, end-to-end traces and successful cleanup. A local mock validates gate logic only; it does not validate production availability, autoscaling or provider billing.

## Current status

**Measured or verified in the Episode 0 candidate:** sanitized historical aggregates, the native dashboard, metric/schema checks, synthetic offline rehearsal and a manual existing-endpoint benchmarking path. Each capability is labeled with its actual validation status in the package.

**Recorded but unresolved:** Episode 04 has allowlisted descriptive runtime measurements, complete speculative telemetry for the valid projections, verified cleanup, and an unresolved output-quality gate. Its speed differences are not accepted optimization wins until task-specific adjudication is available.

**Planned:** Episodes 05 onward in the revised order. Earlier episodes recording a setting does not count as an isolated test of it. TensorRT-LLM can join after its model, image, launch, streaming and output-validation contracts pass. NVIDIA Triton Inference Server is a planned deployment comparison with its execution backend identified explicitly; it is distinct from the Triton attention backend recorded in Episode 0. TGI remains a compatibility candidate only if its selected version fits the intended scope. No backend receives a chart entry for a run that never happened.

Each later topic can produce a concept post and a measured lab note. Do not publish a claimed result before the experiment exists. The minimum useful contribution is one named hypothesis, one reproducible configuration, one interpretable chart, and a report that includes a failed or inconclusive result when that is what happened.

## Technical references

- [NVIDIA parallelism guide](https://docs.nvidia.com/megatron-core/developer-guide/latest/user-guide/parallelism-guide.html): DP, TP, PP and EP.
- [Hugging Face PEFT](https://huggingface.co/docs/transformers/peft): frozen base weights, trainable adapters and quantized adaptation.
- [TypeSafe AI: Jev](https://docs.typesafe.ai/introduction): typed decision primitives and their outputs.
- [Slurm and Kubernetes](https://slurm.schedmd.com/kubernetes.html) and [Kubernetes workload controllers](https://kubernetes.io/docs/concepts/workloads/controllers/): scheduling and service roles.

These sources define mechanisms and interfaces. The experiments and acceptance criteria above are our proposed learning plan.

## Unnumbered deferred future queue

**Two-host parallelism — unexecuted:** The reviewed original Episode09 design remains unchanged:two RTX A6000 Ampere48GB GPUs per host, tensor parallelism within a bridged NVLink host versus across hosts with InfiniBand. Exact GPU placement, bridge, transport/link speed and priced availability remain unverified. Its historical template identity and scientific contract remain retained; it has no new assigned numbered slot or run authority. The prefill/decode disaggregation topic remains recorded in Episode07 rather than planned again.

S1E11 closes The Inference Lab. Inside the Model begins at **S2E01** (stable repository identifier 12), followed by S2E02 (13) and S2E03 (14). Historical paths and CLI identifiers remain stable. The Systems Lab is future work; no season number is assigned to it.

### Slurm and Kubernetes orchestration — The Systems Lab, unexecuted


Use Slurm for representative queued batch training, scheduled experiments and tightly coordinated multi-node jobs. Use Kubernetes for representative long-running services, platform APIs, deployment controllers, autoscaling and serving orchestration. Validate GPU discovery and allocation with the NVIDIA GPU Operator/device plugin, then study GitOps-managed KServe and Ray Serve deployment, with operators such as KubeRay managing the relevant cluster lifecycle. Run a metrics-driven autoscaling load test and a controlled scaling incident; use measured SLO capacity and recorded prices to build a capacity plan. Compare these platform choices separately from runtime engines such as vLLM, SGLang and TensorRT-LLM. Treat these as common strengths rather than exclusive boundaries: Kubernetes can schedule training, and Slurm environments can host inference services.

**Evidence:** comparable job and service definitions plus an explicit decision based on queue semantics, gang scheduling, topology awareness, failure recovery, service discovery, rollout control and operator burden. Keep platform health evidence separate from engine benchmarks.

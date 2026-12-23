# What We Learned from Running LLMs

**Token by Token · The Inference Lab · S1E11 · Season finale**

We cut the extra pause in a streaming reply from 43.0 milliseconds to 5.3. At the same time, people sending new prompts waited almost twice as long for the first text to appear.

Both results came from the [same four matched bursts](../07-prefill-and-decode-disaggregation/README.md). We had separated the work of reading prompts from the work of writing replies. Whether the change felt faster depended on which side of the conversation you were on.

## Can we make both waits shorter?

The finale replayed four long arrivals while eight replies were already streaming. We crossed 4,096- and 512-token prefill chunks with prefix caching off/on and recurring/unrelated history on one H200, using Qwen3-30B-A3B in BF16 and SGLang 0.5.21.

At 512-token chunks with recurring history, cache off → on moved first text from **582.40 to 140.59 ms**, while added streaming pause moved from **10.46 to 11.24 ms**. With unrelated history, first text stayed near 581 ms. These are equal means of four main block summaries, not pooled request percentiles or a sustainable-capacity test.

All **80 replays** qualified: 16 pilot and 64 main. All **1,240 scheduled requests** passed their role checks; **160 burst answers** were exact, including **128 in the main comparison**. Fixed-length load and priming checks are distinct from scored burst-answer correctness.

The two chunk profiles also changed prefill CUDA graph max_bs (4,096/512). Decode max_bs stayed 256. Within-profile cache toggles held graph settings fixed; cross-profile differences do not isolate chunk size alone. The MoE checkpoint was fixed throughout; this is not a dense-versus-MoE comparison.

| Main recurring-history summary | First text (ms) | Added pause above quiet (ms) |
| --- | ---: | ---: |
| 4,096 · cache off | 347.66 | 69.02 |
| 4,096 · cache on | 98.70 | 63.05 |
| 512 · cache off | 582.40 | 10.46 |
| 512 · cache on | 140.59 | 11.24 |

The single attempt ended in verified permanent deletion after **50m 54s**. Verified prepaid account debit was **$4.50**, with a separate **$4.51** model. Itemized billing reconciliation remains open; neither the $8 ceiling nor a partial later billing row replaces the account debit.

Read the [recorded dashboard](https://tokenbytoken.org/episodes/11-what-we-learned-from-running-llms/) for controls, matched-block differences, configuration and limits. The [offline replay](replay/README.md) verifies aggregate arithmetic with Python's standard library:

```bash
cd episodes/11-what-we-learned-from-running-llms/replay
shasum -c SHA256SUMS
python3 -I -S replay.py --verify
python3 -I -S replay.py
```

The public package does not run native GPU benchmarks, create resources or measure an endpoint. It contains sanitized aggregates, not raw paid-run data or the private harness. Benchmark harness credit: [AgentBench by MiraStack Labs](https://mirastacklabs.ai/).

## Lessons brought into the finale

## Whose wait are we shortening?

Imagine reading an answer when four people paste long documents into the same service. The GPU has to keep producing your next words while it reads their documents.

In [Episode 06](../06-serving-tune-up-scheduling-and-precision/README.md), we let the engine read fewer prompt tokens at a time. Across eight paired blocks on an H200, the added pause for existing streams fell by **57.6 ms**. The new arrivals paid for it. Their median wait for first visible text rose from **353 to 629 ms** across 32 arrivals per setting.

In Episode 07, we changed the layout instead. Across the four NVLink burst blocks, the mean of the per-window median waits for new arrivals rose from **215.5 to 425.4 ms**. The replies already underway got the smoother experience described above. The PCIe hosts failed the peer-access check, so we have no PCIe performance results to compare.

I would put two charts next to each other before tuning a chat service. One would show how long a new arrival waits for text. The other would show the longest gap someone sees while reading an answer. A single tokens-per-second number can hide both.

## Did the faster system do the same work?

Our [equal-work baseline](../02-equal-work-runtime-baseline/README.md) ran 144 measured requests. Both engines missed the quality requirement on the output-heavy task in every block. We could time them, but we could not name a winner.

The [mixture-of-experts comparison](../05-mixture-of-experts-inference/README.md) shows what changes when that check passes. Two specific checkpoints answered the same constrained JSON tasks on one H200. All 1,536 primary answers passed. The dense checkpoint delivered 1.65 valid requests per second and the mixture-of-experts checkpoint delivered 5.07. That is a reason to test the second checkpoint on a similar workload. It says little about how every dense and sparse model will compare.

The unfinished case is [speculative decoding](../04-speculative-decoding/README.md). Drafting several tokens ahead shortened generation in the measured settings. Output hashes differed in 46 of 72 vLLM pairs and 64 of 72 SGLang pairs. Different text can still be equally good. Without a task-specific check, we cannot tell how often it was.

## How much useful work did the extra memory buy?

In [Episode 09](../09-kv-cache-quantization/README.md), the 8B model fit twice as many key-value cache slots in a fixed memory budget. In [Episode 10](../10-kv-cache-correctness/README.md), the 32B model's cache held **147,456 slots in BF16 and 294,912 in FP8** in the same 36 GiB of logical storage. The engine even used some of that extra space.

Then we checked the answers.

| Outcome | Measured requests |
| --- | ---: |
| Correct | 247 |
| Stopped normally with a wrong answer | 52 |
| Reached the generation cap | 53 |
| **Total** | **352** |

Every normally stopped response followed the requested format. Fifty-two still had the wrong content. On fresh acceptance cases, BF16 scored 5/8 and FP8 scored 4/8. Each needed 8/8. The confirmation run never started.

We can stand behind the memory arithmetic. We still need a dependable baseline before claiming more correct answers per second. The long runs of whitespace in the capped answers give us something to investigate. Fixing that symptom alone would leave the 52 wrong, normally stopped answers unexplained.

## What I would use again

Each row keeps the workload and limits of its own study. The season has no pooled speedup or engine ranking.

| Episode | What the evidence supports | Where I would stop |
| --- | --- | --- |
| [00](../00-warm-up/README.md) and [01](../01-measure-what-matters/README.md) | Track output rate and user wait separately at each tested load. | The highest tested concurrency does not establish sustainable capacity. |
| [02](../02-equal-work-runtime-baseline/README.md) | Compare delivered output before ranking runtimes. | The comparison failed qualification. |
| [03](../03-prefix-reuse/README.md) | With repeated prefixes, the 95th percentile wait for first content fell from 8.486 to 3.476 seconds across three same-GPU pairs, 150 requests per setting. | Caching and hybrid alignment changed together. We cannot assign the entire gain to caching. |
| [04](../04-speculative-decoding/README.md) | Drafting ahead improved measured generation timing in these tests. | Output quality remains open. |
| [05](../05-mixture-of-experts-inference/README.md) | Count valid requests per second for the two checkpoints under the same constraints. | A checkpoint comparison cannot isolate architecture alone. |
| [06](../06-serving-tune-up-scheduling-and-precision/README.md) and [07](../07-prefill-and-decode-disaggregation/README.md) | Measure both incoming waits and interruptions to active replies. | A change can help one group while delaying the other. |
| [08](../08-parallelism-within-one-node/README.md) | At four requests per second on two H100s in one host, tensor parallelism met the joint targets in 7/7 windows and data parallelism in 4/7. | At 0.5 and 2 requests per second both passed 7/7. The study never crossed a host boundary. |
| [09](../09-kv-cache-quantization/README.md) and [10](../10-kv-cache-correctness/README.md) | Smaller cache entries doubled logical slots. | The quality checks leave useful capacity unresolved. |

In Episode 08, data parallelism meant two full copies serving different requests. Tensor parallelism split the work inside one model across the two GPUs. Moving that second GPU to another machine changes the communication path. We have yet to test it.

The two-host comparison and the Slurm and Kubernetes study we previewed are both on the [Systems Lab agenda](../../docs/roadmap.md#unnumbered-deferred-future-queue).

## Next season · Inside the Model

We changed the precision of the cache while keeping the model weights fixed. So when you download a model, **which parts are already in the file, and which parts only exist after you type a prompt?**

In [S2E01](https://tokenbytoken.org/episodes/12-model-internals-weights-to-optimization/), we’ll open a small checkpoint, count the weights, and follow the first prompt into memory.

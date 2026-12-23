# Episode 11 · What We Learned from Running LLMs

This is the offline aggregate replay for the Token by Token Inference Lab finale. It recomputes the eight main result cells, the 20 paired comparisons and the recovery verdict from the 32 recorded burst/quiet block pairs in the distribution.

## Run the replay

In this directory, use Python 3.10 or later. The replay uses the standard library and requires no network, service credentials or GPU.

```sh
python3 replay.py --verify
python3 replay.py
```

The first command checks the included published-value summaries. The second prints recomputed outcomes, paired block differences, ranges and leave-one-block-out estimates as JSON. A missing, edited or malformed aggregate can produce a nonzero exit. To recover, extract a fresh copy of the distribution and check the file digests in `SHA256SUMS`.

## Read the aggregates

The four arms combine 4,096- or 512-token prefill chunks with radix caching off or on. History `R` means a recurring prefix. History `U` means unrelated prefixes. In each pair, the burst adds four prompts during eight streaming replies. The quiet run keeps the same setup and foregoes those arrivals.

- **First text** is the median arrival send-to-first-visible-text time per burst. The summary gives equal weight to each of the four block medians.
- **Added pause** subtracts the quiet replay's mean maximum visible gap from the paired burst replay's mean maximum visible gap across eight active streams. Both source means are present. Negative comparison deltas favor the first named arm on the relevant outcome.
- **Cache treatment** is the recorded native count of reused input IDs. Recurring cache-on arrivals reused 5,120 input IDs each. Unrelated cache-on arrivals shared only three template IDs. Cache-off arrivals reported zero.
- **Recorded profile** includes the different CUDA prefill graph sizing for the two chunk sizes. Cache on/off keeps that graph profile fixed within each chunk size.
- **Uncertainty** is descriptive across the four pairs. The recovery label uses predeclared 25 ms and 5 ms reporting margins. It changes for two leave-one-block-out combinations.
- **Cost** is a verified $4.50 prepaid account debit and a separate $4.51 rate estimate through permanent deletion. The itemized provider charge was pending at evidence close.

The counts include a 16-replay pilot. The 64 main replays feed the paired comparisons. Exact answers were checked for the burst arrivals. Other requests had their respective phase checks.

The distribution supplies aggregate evidence and an offline calculation. Native GPU execution, external endpoint measurement and independent verification of the raw telemetry require other inputs. Episode 12, Inside the Model, follows on the Token by Token site. Future Systems Lab orchestration studies remain unexecuted.

The Token by Token maintainers own this episode package. The source license and distribution checksums are included.

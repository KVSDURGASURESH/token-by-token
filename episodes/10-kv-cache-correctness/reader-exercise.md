# Four fresh cases: instructional exercise only

This is a finite human/model exercise, not benchmark evidence. No inference was run for these cases, and no model answer or success rate is supplied. Cases are fresh deterministic fixtures, separate from the sealed campaign. They do not reproduce4096/24576 served-token input lengths, sampling, concurrency or time windows and cannot support a throughput or historical comparison.

Run `python3 make_exercise.py` to reproduce exactly two48-record lookup cases (retrieve16values in requested order) and two32-code sorting cases (lexicographic order). `exercise-cases.json` contains inputs and an answer-free schema; `exercise-oracle.json` contains teacher-computed gold, never model observations. Keep gold out of the model request. Read the four inputs yourself or ask a model once per case using the final JSON array only. Preserve the first answer and record a missing/capped answer as incomplete; do not retry or edit it into a success.

Save a JSON object mapping each case's id to its actual parsed final array in `reader-outputs.json`, then run `python3 check_exercise.py reader-outputs.json`. The checker reports format, cardinality and exact semantics separately for every planned case, including missing ones. No output file is provided as if a reader/model completed it.

Try to explain why a well-formed32-item array can contain duplicates, omit a needed value, or have wrong ordering. Discuss why grammar shape and finite-case correctness do not establish a population quality or optimization claim. If an answer fails, inspect it before making a new identified exercise revision; retain this result and its failures.

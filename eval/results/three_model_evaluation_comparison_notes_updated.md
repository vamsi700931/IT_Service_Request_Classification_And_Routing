# Three-model evaluation comparison

## Scope and method
- Models: Groq `openai/gpt-oss-20b`, local Ollama `qwen2.5:1.5b`, and local Ollama `deepseek-r1:1.5b`.
- Four tasks, using the prompt versions shown in the CSV.
- The same 21-case golden dataset was used. Priority and Team Recommender each evaluated 17 applicable cases and skipped 4.
- Qwen2.5 summary metrics below were verified against the five uploaded summary JSON files. Priority prompt versions are not fully aligned across models: GPT-OSS used v1.0.0, while Qwen2.5 and DeepSeek-R1 used v1.1.0. The CSV reports the actual version for each run. Treat Priority cross-model comparisons as version-confounded; do not attribute all differences solely to model choice.
- DeepSeek metrics were verified against its four uploaded summary JSON files and four detailed JSONL files.
- GPT-OSS metrics are from the previously completed evaluation summaries.

## Metric interpretation
- First-pass schema validity and after-repair schema validity are separate metrics.
- Field accuracy and exact-match rate are distinct. Field accuracy averages evaluated fields; exact match requires all evaluated fields for a case to match.
- Do not average task-level field accuracies across different tasks into one overall accuracy score.
- Latency values are task-level P50/P95 values. Do not average P50/P95 across tasks to claim a model-wide latency percentile.
- GPT-OSS was accessed through Groq; Qwen2.5 and DeepSeek were run locally through Ollama. Provider and hardware differences affect latency comparability. Record local hardware details separately.
- The Groq Qwen3.8 27B experiment was incomplete due provider daily token quota and is not included in this three-model comparison.

## Qwen2.5 Priority prompt-version comparison
| Metric | v1.0.0 | v1.1.0 |
|---|---:|---:|
| First-pass schema validity | 88.24% | 88.24% |
| After-repair schema validity | 88.24% | 94.12% |
| Mean field accuracy | 66.67% | 75.00% |
| Exact-match rate | 60.00% | 68.75% |
| P50 latency | 10.14 sec | 9.89 sec |
| P95 latency | 44.91 sec | 48.59 sec |

The v1.1.0 rationale-length instruction improved after-repair validity, field accuracy and exact match in this run. It did not change first-pass validity. Keep both versions' results for reproducibility.

## DeepSeek detailed failure analysis
### Extractor
Six cases remained invalid: REQ-1006, REQ-1009, REQ-1013, REQ-1014, REQ-1019 and REQ-1020.
- `affected_users` was emitted as text such as `All IT staff`, `Unknown`, or `null` instead of an integer/null.
- `workaround_available` was emitted as JSON null instead of one of the allowed enum values.
- In all six cases, repair requests exceeded DeepSeek's 4,096-token context window (requests approximately 4,398–4,414 tokens). Repair could not run successfully. This is a context-window/configuration constraint in addition to initial output-format errors.

### Category Classifier
Two cases remained invalid:
- REQ-1014: malformed/truncated JSON, also malformed after repair.
- REQ-1016: category incorrectly set to `OUT_OF_SCOPE` (not an allowed category enum); repair repeated the category error and also exceeded the rationale maximum length.

### Priority Classifier
Two cases remained invalid:
- REQ-1008: no parseable JSON on first pass or repair.
- REQ-1020: no parseable JSON on first pass; repair output omitted required `escalation_required` and `confidence` fields.

### Team Recommender
Six cases remained invalid:
- REQ-1001 and REQ-1021: no parseable JSON on first pass or repair.
- REQ-1002: unsupported escalation recipient values on first pass and repair.
- REQ-1005: null escalation recipient; repair also produced a recommended action shorter than the schema minimum.
- REQ-1013: malformed JSON; repair used an unsupported assigned-team enum value.
- REQ-1020: repair violated the business rule requiring an escalation recipient when escalation is required.

## Comparative findings
- GPT-OSS 20B had the strongest schema reliability across the four tasks and highest field accuracy in three tasks.
- Qwen2.5 1.5B was the faster local model in all four task-level P50 comparisons and had the strongest field accuracy for Priority Classification.
- DeepSeek-R1 1.5B achieved competitive Category field accuracy and high conditional field accuracy on Team Recommender, but schema validity and latency were weak, particularly on Team Recommender.
- A sensible model routing recommendation from this evidence is GPT-OSS as the high-reliability reference where hosted inference is available, Qwen2.5 as the preferred local model/fallback, and DeepSeek as a comparative model rather than the default production model.
- These are empirical results from this test setup, not a claim that one model is universally superior.

## Data limitations
- GPT-OSS Team Recommender mean prompt/completion token values are included in the retained comparison: 1,530 prompt tokens and 133.65 completion tokens.
- Latency comparisons are not fully hardware-controlled: GPT-OSS ran through Groq, while Qwen and DeepSeek ran on the user's local Ollama environment.
- Exact-match rates are included from the supplied summaries. Qwen Extractor exact match is 0%; Category 53.33%; Priority v1.1.0 68.75%; Team Recommender 88.24%.

## Priority version alignment caveat
The retained GPT-OSS Priority run (`summary_20261204_153941.json`) records prompt version 1.0.0. The Qwen2.5 v1.1.0 result is `summary_20261204_174526.json`; the DeepSeek-R1 v1.1.0 result is `summary_20261204_185056.json`. The corrected comparison CSV records 1.0.0 for GPT-OSS. A strictly controlled model-only comparison would require a new GPT-OSS v1.1.0 run; no such result is claimed here.

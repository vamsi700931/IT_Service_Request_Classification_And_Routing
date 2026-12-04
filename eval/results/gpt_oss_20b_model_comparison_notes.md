# GPT-OSS 20B Evaluation Consolidation

## Scope
Four task-specific evaluations were completed using `openai/gpt-oss-20b` through Groq.

## Consolidated execution counts
- Task evaluations: 76
- Skipped task-case instances: 8
- First-pass schema-valid outputs: 75/76 (98.68%)
- After-repair schema-valid outputs: 76/76 (100.00%)

The 8 skips are task-specific exclusions in the Priority Classifier and Team Recommender evaluations. They are not model execution failures.

## Task-level results

| Task | Prompt version | Evaluated | Skipped | First-pass validity | After-repair validity | Mean field accuracy | Exact match | P50 (s) | P95 (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Extractor | 1.3.0 | 21 | 0 | 100.00% | 100.00% | 54.50% | 0.00% | 28.01 | 30.05 |
| Category classifier | 1.1.0 | 21 | 0 | 100.00% | 100.00% | 97.62% | 95.24% | 17.66 | 19.64 |
| Priority classifier | 1.0.0 | 17 | 4 | 94.12% | 100.00% | 67.65% | 58.82% | 13.52 | 18.72 |
| Team recommender | 1.0.0 | 17 | 4 | 100.00% | 100.00% | 100.00% | 100.00% | 11.49 | 12.94 |

## Interpretation
- Schema validity is distinct from task correctness. The combined first-pass schema-valid rate is high, and all executed outputs were schema-valid after repair.
- Category classification and team recommendation have the strongest task-level accuracy in this dataset.
- Priority classification is schema-valid after repair, but its field accuracy is lower and warrants further analysis.
- Extraction has 100% schema validity but lower field accuracy; exact-match rate is 0%, reflecting strict exact matching of structured/free-text outputs.
- Do not average task field-accuracy percentages into a single cross-task score: each task evaluates different fields and has a different output schema.
- Do not calculate an overall P50/P95 from these summary files; raw per-case latency records would be needed.

## Model comparison limitation
These files contain completed GPT-OSS 20B evaluations only. Qwen and DeepSeek results must be described separately as partial/pilot evidence, not as completed comparable evaluations. No model ranking across providers is supported yet.

## Source summary files
- `summary_20261204_152607.json` — Request Extractor v1.3.0
- `summary_20261204_153437.json` — Category Classifier v1.1.0
- `summary_20261204_153941.json` — Priority Classifier v1.0.0
- `summary_20261204_154255.json` — Team Recommender v1.0.0

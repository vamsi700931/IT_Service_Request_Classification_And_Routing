# IT Service Request Classification and Routing

## Project overview
This project evaluates a versioned prompt-registry workflow for classifying and routing simulated employee IT service requests. It contains four prompt roles: request extraction, category classification, priority classification, and support-team recommendation. Prompt definitions are YAML files; input/output contracts are implemented with Pydantic v2.

All golden cases are synthetic. Do not add real employee names, credentials, customer data, or other personal/confidential information to the test corpus.

## Requirements
- Python 3.11
- Ollama installed and running for local model evaluation
- Groq API key only when evaluating the hosted GPT-OSS model
- Internet access for initial package/model downloads

## Setup (Windows PowerShell)
```powershell
# From the project root
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks virtual-environment activation, use `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` for the current terminal, then activate again.

## Configure local models
Start Ollama and pull the models used in the retained comparison:
```powershell
ollama pull qwen2.5:1.5b
ollama pull deepseek-r1:1.5b
ollama list
```

## Configure Groq
Set the API key in the current PowerShell session (do not commit it):
```powershell
$env:GROQ_API_KEY = "YOUR_GROQ_API_KEY"
```
The Groq client reads `GROQ_API_KEY` from the environment. GPT-OSS model identifier used in the evaluation is `openai/gpt-oss-20b`.

## Validate the golden set and run tests
```powershell
python eval/validate_golden_cases.py
python -m pytest -q
```
The project test suite currently contains 42 tests; the audited copy passed all 42 tests in the review environment.

## Run evaluations
The evaluator accepts optional filters and otherwise evaluates all registered prompt versions and configured model variants. A complete run can make many model calls and consume hosted quota. The retained three-model comparison is based on the existing timestamped artefacts under `eval/results/`; do not rerun it merely to inspect those results.

Example: evaluate one specific prompt version and model:
```powershell
python -m eval.evaluate --prompt-id IT_PRIORITY_CLASSIFIER --version 1.1.0 --model qwen2.5:1.5b
```

Example: a small smoke run (first two golden cases) for one model:
```powershell
python -m eval.evaluate --prompt-id IT_CATEGORY_CLASSIFIER --version 1.1.0 --model qwen2.5:1.5b --case-limit 2
```

To evaluate the configured registry in full, after confirming Ollama is running and `GROQ_API_KEY` is set:
```powershell
python -m eval.evaluate
```

Each run writes timestamped per-case JSONL, summary JSON, and summary CSV files under `eval/results/`. The evaluator records first-pass and after-repair schema validity separately. Preserve the original run artefacts; a new run creates new timestamped files.

## Prompt token count
The root-level `token_count.py` counts the latest version of each distinct prompt's YAML `template` field using the Hugging Face `Qwen/Qwen2.5-1.5B-Instruct` tokenizer, without special tokens.
```powershell
python token_count.py
```
The measured output is retained in `reports/prompt_token_counts.csv`: 3,463 + 2,231 + 1,777 + 1,421 = **8,892 template tokens** across four prompts. This count excludes YAML metadata and schema files.

## Repository map
- `registry/prompts/`: versioned prompt YAML definitions
- `registry/`: registry and prompt rendering/validation API
- `schemas/`: Pydantic input/output schemas and business validators
- `data/`: synthetic golden cases and business rules
- `models/`: Groq and Ollama model clients
- `eval/`: evaluation, validation and prompt-version comparison utilities
- `eval/results/`: retained timestamped evaluation evidence and comparison tables
- `tests/`: automated tests
- `reports/`: prompt token-count evidence

## Interpretation and limitations
- The golden set has 21 synthetic cases; Priority and Team Recommender evaluate 17 applicable cases and skip four cases whose expected outputs are not applicable.
- First-pass schema validity is distinct from after-repair schema validity. Repair does not erase first-pass failures.
- Field accuracy and exact-match rate are different metrics. Exact match requires all evaluated fields for a case to match.
- Task-level latency percentiles must not be averaged across tasks to produce a model-wide percentile.
- GPT-OSS was accessed through Groq; Qwen2.5 and DeepSeek-R1 were run locally through Ollama. These are not hardware-controlled latency comparisons. Exact local hardware and model quantisation were not captured in the retained summaries.
- Groq Qwen3.8 27B testing was incomplete due to provider quota exhaustion and is not included in the final three-model comparison.
- Priority comparison version note: the retained GPT-OSS priority run used prompt v1.0.0, while the retained Qwen2.5 and DeepSeek-R1 priority runs used v1.1.0. This difference is explicitly shown in the corrected comparison CSV and should be considered when interpreting cross-model results.
- Hosted inference billing/cost was not captured in the retained evaluation artefacts.

## Security
Never commit `.env` files, API keys, credentials, or real employee data. `.gitignore` excludes `.env`, virtual environments, Python caches, and generated result files by default. The evaluation artefacts included with this submission are intentionally retained as tracked evidence.

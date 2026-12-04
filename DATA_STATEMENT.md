# Data Handling Statement

## Data used
The evaluation corpus in `data/golden_cases.jsonl` contains 21 synthetic IT service-request scenarios created for this assignment. The cases use generated request identifiers (`REQ-...`) and fictional support situations. The corpus is not presented as a sample of actual company service-desk tickets.

## Personal and confidential information
The retained golden set is intended not to contain real employee names, email addresses, telephone numbers, account identifiers, passwords, access tokens, customer records, or confidential business records. Do not add such information to the corpus or prompt logs.

## Processing and model providers
The evaluator sends prompt text and synthetic request content to the selected model client. The retained comparison includes local Ollama inference for Qwen2.5 1.5B and DeepSeek-R1 1.5B, and hosted Groq inference for GPT-OSS 20B. Hosted requests therefore leave the local machine and are processed by the provider under its applicable service terms. No claim is made here about provider retention or training policies; consult the provider's current terms before using real organisational data.

## Logs and secrets
Per-case JSONL logs store model outputs, validation results, latency and token usage. They should be treated as project artefacts and reviewed before sharing. API keys are read from environment variables and must not be written into source files, prompt YAML, logs, screenshots, or the submission ZIP. The `.env` file is excluded by `.gitignore`.

## Retention and intended use
The corpus and logs are retained only as assignment evidence. They are suitable for demonstrating prompt versioning, structured output validation and comparative evaluation; they are not a production dataset and do not establish production readiness.

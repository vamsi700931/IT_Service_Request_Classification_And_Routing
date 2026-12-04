from transformers import AutoTokenizer

MODEL_NAME = "Qwen/Qwen3-8B"

print(f"Loading tokenizer: {MODEL_NAME}")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

sample_text = """
You are an IT Service Desk Information Extraction Specialist.
Extract the affected service, symptoms, business impact,
urgency, and missing information without inventing facts.
"""

tokens = tokenizer.encode(sample_text)

print("Tokenizer loaded successfully.")
print("Sample token count:", len(tokens))
print("Tokenizer name:", tokenizer.name_or_path)
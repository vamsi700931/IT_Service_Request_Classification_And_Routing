from models.groq_client import GroqModelClient

print("Testing Qwen through Groq...")

client = GroqModelClient(
    model="qwen/qwen3.8-27b"
)

response = client.generate_json(
    prompt='Return only valid JSON with fields status and model. Set status to ok and model to qwen.',
    temperature=0,
    num_predict=100
)

print("\nResponse:")
print(response)
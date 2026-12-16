import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


BASE_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BASE_DIR / ".env")

MODEL_NAME = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

FALLBACK_MODELS = [
    model.strip()
    for model in os.getenv(
        "GEMINI_FALLBACK_MODELS",
        "gemini-3.1-flash-lite,gemini-3.5-flash"
    ).split(",")
    if model.strip()
]

MODEL_PRIORITY = list(
    dict.fromkeys([MODEL_NAME, *FALLBACK_MODELS])
)

def create_client():

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY not configured"
        )

    return genai.Client(api_key=api_key)


def list_available_models():

    client = create_client()

    for model in client.models.list():
        print(model.name)


def test_connection():

    client = create_client()

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=(
            "Responda somente com a frase: "
            "Conexão realizada com sucesso."
        ),
        config=types.GenerateContentConfig(
            temperature=0,
            max_output_tokens=256
        )
    )

    print("\nAI CONNECTION TEST")
    print("=" * 60)

    print(f"Model: {MODEL_NAME}")
    print(f"Response: {response.text}")

    usage = response.usage_metadata

    if usage:

        print("\nTOKEN USAGE")
        print("-" * 60)

        print(
            f"Input tokens: "
            f"{usage.prompt_token_count}"
        )

        print(
            f"Output tokens: "
            f"{usage.candidates_token_count}"
        )

        print(
            f"Total tokens: "
            f"{usage.total_token_count}"
        )
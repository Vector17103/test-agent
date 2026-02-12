"""
PromptShop Test Agent - main.py (OpenRouter edition)

What I’m doing here:
1) I load environment variables from .env using python-dotenv so I never hardcode secrets.
2) I read a prompt from input.json (if it exists), otherwise I use a safe default.
3) I call an OpenAI-compatible endpoint served by OpenRouter (free tier available).
4) I print the model’s reply in a clean, test-friendly format.

Notes:
- OpenRouter is API-compatible with OpenAI’s chat completions, so I can use the same client
  style with a different base_url and an OPENROUTER_API_KEY.
- If the chosen model requires payment or isn’t in the free tier, I can switch to another
  free model name (examples in the code below).
"""

import json
import os
import sys
from pathlib import Path

# 1) Load environment variables from .env so I don't hardcode secrets
from dotenv import load_dotenv
load_dotenv()  # This lets me use os.environ["OPENROUTER_API_KEY"] if it's in .env

# Official OpenAI SDK (works with OpenRouter because it is OpenAI-compatible)
from openai import OpenAI
from openai import RateLimitError  # for friendlier error messages (429)
# If your openai package doesn't expose RateLimitError, you can remove the import
# and let the generic Exception handler report the error gracefully.


# ---- OpenRouter specifics ----------------------------------------------------
# I point the client at OpenRouter’s OpenAI-compatible base URL.
OPENROUTER_API_BASE = "https://openrouter.ai/api/v1"

# I pick a *free* model offered via OpenRouter. If this one ever returns 403 or a billing
# error, I’ll switch to another free model from their catalog (e.g. gemma-3 or llama-3 variants).
# Examples of commonly available free models on OpenRouter include:
#   - "mistralai/mistral-7b-instruct"
#   - "meta-llama/llama-3.2-3b-instruct"
#   - "google/gemma-3-4b-instruct"
DEFAULT_MODEL = "mistralai/mistral-7b-instruct"
# ----------------------------------------------------------------------------


def read_input_json(path: str = "input.json") -> str:
    """
    I try to read a JSON file that looks like: {"prompt": "Your question here"}.
    If the file isn't found or is invalid, I fall back to a friendly default.

    Returns:
        The user prompt string.
    """
    input_path = Path(path)

    if not input_path.exists():
        print(f"[info] {path} not found. Falling back to a default prompt.")
        return "Hello! Tell me a fun fact."

    try:
        with input_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"[warning] {path} is not valid JSON ({e}). Using a default prompt instead.")
        return "Hello! Tell me a fun fact."

    prompt = data.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        print("[warning] 'prompt' is missing or empty in input.json. Using a default prompt.")
        return "Hello! Tell me a fun fact."

    return prompt


def get_openrouter_client() -> OpenAI:
    """
    I create and return a client pointed at OpenRouter using the OPENROUTER_API_KEY
    from my environment. I fail fast with a clear message if the key isn't set.
    """
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        print(
            "[error] OPENROUTER_API_KEY is not set.\n"
            "Add it to your .env like: OPENROUTER_API_KEY=xxxx\n"
            "Create a free key at https://openrouter.ai",
            file=sys.stderr,
        )
        sys.exit(1)

    # I explicitly pass both api_key and base_url to target OpenRouter.
    return OpenAI(api_key=api_key, base_url=OPENROUTER_API_BASE)


def call_model(client: OpenAI, prompt: str, model: str = DEFAULT_MODEL) -> str:
    """
    I call the chat completions endpoint (OpenAI-compatible) via OpenRouter.
    I return the assistant’s text content.

    If OpenRouter returns a 429 or a model/quota error, I provide a friendly message.
    """
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a helpful assistant. Be concise."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,  # I keep it deterministic-ish for testability
        )

        return response.choices[0].message.content.strip()

    except RateLimitError:
        return (
            "[error] Rate limit or quota hit on OpenRouter. "
            "Wait a bit and try again, or switch to another free model in main.py."
        )

    except Exception as e:
        # This also catches cases like 403 model not allowed / billing required etc.
        return f"[error] Unexpected error from the API: {e}"


def main():
    # 2) Read input
    prompt = read_input_json("input.json")

    # For test visibility, I print what I received
    print(f"Received prompt: {prompt}")

    # 3) Prepare the API client (pointed at OpenRouter)
    client = get_openrouter_client()

    # 4) Call the model and print the result
    result = call_model(client, prompt, model=DEFAULT_MODEL)
    print("\n--- AI Response ---")
    print(result)


if __name__ == "__main__":
    main()

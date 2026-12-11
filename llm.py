import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

load_dotenv()

_client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=25000),  # 25 second
)

# Bade models pehle (SQL ke liye accurate), lite models sabse aakhir mein
PRIMARY = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
BACKUPS = [
    "gemini-3.7-flash",
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
]
ROUNDS = 3
ROUND_WAIT = 4


def ask_llm(prompt: str) -> str:
    """Prompt bhejo, text jawab lo. Models busy hon toh ruk ke dobara try karta hai."""
    models = [PRIMARY] + [m for m in BACKUPS if m != PRIMARY]
    dead = set()
    last_error = None

    for round_no in range(ROUNDS):
        for model in models:
            if model in dead:
                continue
            try:
                response = _client.models.generate_content(model=model, contents=prompt)
                print(f"[LLM] {model}")
                return response.text
            except errors.ClientError as e:
                last_error = e
                code = getattr(e, "code", None)
                if code in (400, 401, 403):
                    raise RuntimeError(f"API error: {e}")
                if code == 404:
                    dead.add(model)
            except Exception as e:  # 503, 504, timeout
                last_error = e
        if round_no < ROUNDS - 1:
            time.sleep(ROUND_WAIT)

    raise RuntimeError(
        "Google ke saare models abhi busy hain. 2-3 minute baad dobara try karo. "
        f"(last error: {last_error})"
    )
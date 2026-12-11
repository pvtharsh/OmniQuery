import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=30000),
)

# Naye se purane, jo pehle chal jaye wahi sahi
models_to_try = [
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
]

prompt = (
    "Write a SQL query to get top 5 customers by total order amount. "
    "Tables: customers(id, name, city), orders(id, customer_id, amount). Give only SQL."
)

for model in models_to_try:
    try:
        print(f"Trying {model} ...")
        response = client.models.generate_content(model=model, contents=prompt)
        print("\nSUCCESS with:", model)
        print(response.text)
        break
    except errors.APIError as e:
        print(f"  failed: {e.code}")
        time.sleep(2)
else:
    print("Sab models busy hain, 5 minute baad dobara chalao.")
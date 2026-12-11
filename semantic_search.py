import json
import os
import time

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import errors

from table_docs import TABLE_DOCS, EXCLUDE

load_dotenv()

EMBED_MODEL = "gemini-embedding-001"
CACHE_FILE = "table_embeddings.json"

_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def _embed(texts):
    """Text ki list ko numbers ki list mein badalta hai. Busy ho toh retry karta hai."""
    last = None
    for _ in range(4):
        try:
            resp = _client.models.embed_content(model=EMBED_MODEL, contents=texts)
            return [e.values for e in resp.embeddings]
        except errors.APIError as e:
            last = e
            time.sleep(3)
    raise RuntimeError(f"Embedding fail hui: {last}")


def _load_table_vectors():
    docs = {k: v for k, v in TABLE_DOCS.items() if k not in EXCLUDE}

    # cache: agar pehle bana chuka hai aur docs wahi hain, dobara API call nahi
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            cached = json.load(f)
        if cached.get("docs") == docs and cached.get("model") == EMBED_MODEL:
            return {k: np.array(v) for k, v in cached["vectors"].items()}

    names = list(docs)
    vectors = _embed([docs[n] for n in names])
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump({"model": EMBED_MODEL, "docs": docs,
                   "vectors": dict(zip(names, vectors))}, f)
    return {n: np.array(v) for n, v in zip(names, vectors)}


_TABLE_VECS = _load_table_vectors()


def semantic_scores(question: str) -> dict:
    q = np.array(_embed([question])[0])
    out = {}
    for name, v in _TABLE_VECS.items():
        out[name] = float(np.dot(q, v) / (np.linalg.norm(q) * np.linalg.norm(v)))
    return out


def semantic_search(question: str, k: int = 5):
    sc = semantic_scores(question)
    ranked = sorted(sc.items(), key=lambda x: x[1], reverse=True)
    return [name for name, _ in ranked[:k]]


if __name__ == "__main__":
    while True:
        q = input("Sawal (band karne ke liye exit): ").strip()
        if q.lower() == "exit":
            break
        if not q:
            continue
        print("Semantic search ne chuni:", semantic_search(q), "\n")
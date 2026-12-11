import math
import re
from collections import Counter

from table_docs import TABLE_DOCS, EXCLUDE


def tokenize(text: str):
    return re.findall(r"[a-z0-9]+", text.lower())


class BM25:
    def __init__(self, docs: dict, k1: float = 1.5, b: float = 0.75):
        self.names = list(docs)
        self.tokens = [tokenize(docs[n] + " " + n.replace("_", " ")) for n in self.names]
        self.k1, self.b = k1, b
        self.N = len(self.names)
        self.avgdl = sum(len(t) for t in self.tokens) / self.N
        self.df = Counter()
        for t in self.tokens:
            for w in set(t):
                self.df[w] += 1

    def scores(self, query: str) -> dict:
        q = tokenize(query)
        out = {}
        for name, toks in zip(self.names, self.tokens):
            tf = Counter(toks)
            s = 0.0
            for w in q:
                if w not in tf:
                    continue
                idf = math.log(1 + (self.N - self.df[w] + 0.5) / (self.df[w] + 0.5))
                num = tf[w] * (self.k1 + 1)
                den = tf[w] + self.k1 * (1 - self.b + self.b * len(toks) / self.avgdl)
                s += idf * num / den
            out[name] = s
        return out


_bm25 = BM25({k: v for k, v in TABLE_DOCS.items() if k not in EXCLUDE})


def keyword_search(question: str, k: int = 5):
    sc = _bm25.scores(question)
    ranked = sorted(sc.items(), key=lambda x: x[1], reverse=True)
    return [name for name, s in ranked[:k] if s > 0]


if __name__ == "__main__":
    while True:
        q = input("Sawal (band karne ke liye exit): ").strip()
        if q.lower() == "exit":
            break
        print("Sahi tables:", keyword_search(q), "\n")
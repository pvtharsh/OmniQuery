import sqlite3

from retrieval import _bm25
from semantic_search import semantic_scores
from table_docs import EXCLUDE

# column ka naam -> kaun si table se judta hai
LINKS = {
    "customer_id": "customers",
    "product_id": "products",
    "order_id": "orders",
    "category_id": "categories",
    "supplier_id": "suppliers",
    "warehouse_id": "warehouses",
    "discount_id": "discounts",
    "campaign_id": "marketing_campaigns",
}


def _rank(scores: dict, drop_zero: bool = False):
    items = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    if drop_zero:
        items = [i for i in items if i[1] > 0]
    return [name for name, _ in items]


def _columns(table: str):
    conn = sqlite3.connect("file:company.db?mode=ro", uri=True)
    cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]
    conn.close()
    return cols


def hybrid_search(question: str, k: int = 3):
    kw_rank = _rank(_bm25.scores(question), drop_zero=True)
    sem_rank = _rank(semantic_scores(question))

    # Reciprocal Rank Fusion: jo table dono list mein upar ho, wo sabse upar
    fused = {}
    for rank_list in (kw_rank, sem_rank):
        for pos, name in enumerate(rank_list):
            fused[name] = fused.get(name, 0) + 1 / (60 + pos)

    top = [n for n, _ in sorted(fused.items(), key=lambda x: x[1], reverse=True)][:k]

    # foreign key link: chuni hui tables ki related tables bhi jodo
    final = list(top)
    for t in top:
        for col in _columns(t):
            linked = LINKS.get(col)
            if linked and linked not in final and linked not in EXCLUDE:
                final.append(linked)
    return final


if __name__ == "__main__":
    while True:
        q = input("Sawal (band karne ke liye exit): ").strip()
        if q.lower() == "exit":
            break
        if q:
            print("Hybrid ne chuni:", hybrid_search(q), "\n")
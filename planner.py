import json
import re

from llm import ask_llm


def plan(question: str) -> dict:
    """Sawal clear hai ya nahi, ye decide karta hai. Unclear ho toh ek sawal wapas poochhta hai."""
    prompt = f"""You are a planner for a text-to-SQL system over an e-commerce database
(customers, orders, order_items, products, payments, returns, shipments, etc.).

Decide if the user's question is clear enough to write SQL, or if it has a real
ambiguity that would change the answer.

Common real ambiguities:
- "revenue" / "sales" / "kamai": all orders including cancelled, only delivered orders, or only paid payments?
- "best selling" / "sabse zyada bikne wala": by quantity or by revenue?
- a time word like "recent" or "pichhle dino" with no clear range.

Do NOT ask if the question is already clear (a plain count, a simple list,
or the user already says how to measure). Ask at most ONE short question,
in the same language style as the user (Hinglish if the user used Hinglish).

Reply with ONLY this JSON and nothing else:
{{"clear": true, "clarifying_question": "", "options": []}}
or, if unclear:
{{"clear": false, "clarifying_question": "...", "options": ["option 1", "option 2"]}}

Question: {question}"""

    text = ask_llm(prompt)
    match = re.search(r"\{.*\}", text, re.DOTALL)
    try:
        data = json.loads(match.group(0))
        return {
            "clear": bool(data.get("clear", True)),
            "clarifying_question": data.get("clarifying_question", ""),
            "options": data.get("options", []),
        }
    except Exception:
        # parse na ho paye toh sawal ko clear maan lo, pipeline rukni nahi chahiye
        return {"clear": True, "clarifying_question": "", "options": []}


if __name__ == "__main__":
    while True:
        q = input("Sawal (band karne ke liye exit): ").strip()
        if q.lower() == "exit":
            break
        if q:
            print(plan(q), "\n")
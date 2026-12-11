import re
import sqlite3
import time
from datetime import date

import pandas as pd

from llm import ask_llm
from validator import validate_sql, ValidationError
from hybrid_search import hybrid_search
from planner import plan

DB = "company.db"


def get_schema(tables=None) -> str:
    """Tables ka CREATE statement, saath mein text columns ki exact values."""
    conn = sqlite3.connect(DB)
    rows = conn.execute(
        "SELECT name, sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL"
    ).fetchall()
    if tables:
        rows = [r for r in rows if r[0] in tables]

    parts = []
    for name, sql in rows:
        hints = []
        for col in conn.execute(f"PRAGMA table_info({name})").fetchall():
            cname, ctype = col[1], (col[2] or "").upper()
            if ctype == "TEXT":
                vals = [
                    v[0]
                    for v in conn.execute(
                        f"SELECT DISTINCT {cname} FROM {name} "
                        f"WHERE {cname} IS NOT NULL LIMIT 11"
                    )
                ]
                if 0 < len(vals) <= 10:
                    hints.append(f"-- {name}.{cname} exact values: {vals}")
        parts.append(sql + ("\n" + "\n".join(hints) if hints else ""))

    conn.close()
    return "\n\n".join(parts)


def clean_sql(text: str) -> str:
    text = text.strip()
    match = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if match:
        text = match.group(1)
    return text.strip().rstrip(";").strip() + ";"


def generate_sql(question: str, schema: str) -> str:
    prompt = f"""You are an expert SQLite analyst.
Today's date is {date.today().isoformat()}.

Database schema:
{schema}

Rules:
- Write ONE SQLite SELECT query that answers the question.
- Use only the tables and columns in the schema.
- Dates are stored as TEXT in YYYY-MM-DD format.
- Text comparisons are case-sensitive. Use the exact values listed in the '-- exact values' comments.
- Return ONLY the SQL, no explanation.

Question: {question}
"""
    return clean_sql(ask_llm(prompt))


def run_sql(sql: str):
    safe_sql = validate_sql(sql)  # layer 1: validator

    conn = sqlite3.connect("file:company.db?mode=ro", uri=True)  # layer 2: read-only
    deadline = time.time() + 5  # layer 3: 5 second time limit
    conn.set_progress_handler(lambda: 1 if time.time() > deadline else 0, 100000)

    cur = conn.execute(safe_sql)
    columns = [d[0] for d in cur.description]
    rows = cur.fetchall()
    conn.close()
    return columns, rows


def fix_sql(question: str, schema: str, bad_sql: str, error: str) -> str:
    prompt = f"""You are an expert SQLite analyst.
Your previous SQL query failed. Fix it.

Database schema:
{schema}

Question: {question}

Failed SQL:
{bad_sql}

Database error:
{error}

Return ONLY the corrected SQLite SELECT query, no explanation."""
    return clean_sql(ask_llm(prompt))


def answer(question: str, schema: str, max_retries: int = 2, initial_sql: str = None):
    """SQL banao, chalao. DB error aaye toh LLM se theek karwake dobara try karo."""
    sql = initial_sql or generate_sql(question, schema)
    attempts = []

    for attempt in range(max_retries + 1):
        try:
            columns, rows = run_sql(sql)
            attempts.append({"sql": sql, "error": None})
            return {"sql": sql, "columns": columns, "rows": rows, "attempts": attempts}
        except ValidationError:
            raise  # security block par retry nahi
        except sqlite3.Error as e:
            attempts.append({"sql": sql, "error": str(e)})
            if attempt == max_retries:
                raise
            sql = fix_sql(question, schema, sql, str(e))


if __name__ == "__main__":
    print("Band karne ke liye 'exit' likho.\n")

    while True:
        question = input("You can ask me a question: ").strip()

        if question.lower() in ("exit", "quit", "q"):
            break
        if not question:
            print("Khali sawal mat bhejo, kuch likho.\n")
            continue

        try:
            # Step 1: Planner - sawal clear hai ya nahi
            p = plan(question)
            if not p["clear"] and p["options"]:
                print("\nPlanner:", p["clarifying_question"])
                for i, opt in enumerate(p["options"], 1):
                    print(f"  {i}. {opt}")
                choice = input("Number chuno (ya Enter dabao skip karne ke liye): ").strip()
                if choice.isdigit() and 1 <= int(choice) <= len(p["options"]):
                    chosen = p["options"][int(choice) - 1]
                    question = f"{question} (Clarification: {chosen})"
                    print("Final sawal:", question)

            # Step 2: RAG - sahi tables
            tables = hybrid_search(question)
            print("\nRAG ne ye tables chuni:", tables)
            schema = get_schema(tables)

            # Step 3: SQL banao, validate karo, chalao
            result = answer(question, schema)

            for i, a in enumerate(result["attempts"], 1):
                status = "OK" if a["error"] is None else f"ERROR: {a['error']}"
                print(f"\nAttempt {i}: {status}\n{a['sql']}")

            df = pd.DataFrame(result["rows"], columns=result["columns"])
            print("\nResult:")
            if df.empty:
                print("(koi row nahi mili)")
            else:
                print(df.head(20).to_string(index=False))
            print(f"\n({len(df)} rows)\n")
        except ValidationError as e:
            print("\nBLOCKED by validator:", e, "\n")
        except Exception as e:
            print("\nError:", e, "\n")
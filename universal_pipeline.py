import difflib
import math
import os
import re
import sqlite3
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd
import sqlglot
from sqlglot import exp

from llm import ask_llm

VERSION = "v3-repair"
MAX_ROWS = 1000
FORBIDDEN = tuple(
    getattr(exp, n)
    for n in ["Insert", "Update", "Delete", "Drop", "Create", "Alter",
              "Command", "Pragma", "Attach", "Merge", "TruncateTable"]
    if hasattr(exp, n)
)


class ValidationError(Exception):
    pass


class UnknownTableError(ValidationError):
    pass


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.names = list(docs)
        self.tokens = [tokenize(docs[n] + " " + n.replace("_", " ")) for n in self.names]
        self.k1, self.b = k1, b
        self.N = len(self.names)
        self.avgdl = sum(len(t) for t in self.tokens) / max(self.N, 1)
        self.df = Counter()
        for t in self.tokens:
            for w in set(t):
                self.df[w] += 1

    def scores(self, query):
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


def clean_sql(text):
    text = text.strip()
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if m:
        text = m.group(1)
    return text.strip().rstrip(";").strip() + ";"


class Engine:
    def __init__(self, db_path, blocked=None):
        self.db_path = db_path
        self.blocked = {b.strip().lower() for b in (blocked or []) if b.strip()}
        self.tables = self._list_tables()
        self.docs = {t: self._doc(t) for t in self.tables}
        self.bm25 = BM25(self.docs) if self.tables else None

    # ---------- database helpers ----------
    def _ro(self):
        uri = Path(self.db_path).resolve().as_uri() + "?mode=ro"
        return sqlite3.connect(uri, uri=True)

    def _list_tables(self):
        conn = self._ro()
        names = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        conn.close()
        return [n for n in names if n.lower() not in self.blocked]

    def _columns(self, table):
        conn = self._ro()
        cols = [(c[1], (c[2] or "").upper()) for c in conn.execute(f'PRAGMA table_info("{table}")')]
        conn.close()
        return cols

    def _doc(self, table):
        """Table ka description: naam, columns aur kuch sample values."""
        conn = self._ro()
        bits = [f"table {table}"]
        for cname, ctype in self._columns(table):
            bits.append(cname)
            if ctype in ("TEXT", ""):
                vals = [str(v[0]) for v in conn.execute(
                    f'SELECT DISTINCT "{cname}" FROM "{table}" '
                    f'WHERE "{cname}" IS NOT NULL LIMIT 5')]
                if vals:
                    bits.append(f"{cname} values {' '.join(vals)}")
        conn.close()
        return " ".join(bits)

    def schema(self, tables):
        """CREATE statement + text columns ki exact values."""
        conn = self._ro()
        parts = []
        for t in tables:
            sql = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone()[0]
            hints = []
            for cname, ctype in self._columns(t):
                if ctype in ("TEXT", ""):
                    vals = [v[0] for v in conn.execute(
                        f'SELECT DISTINCT "{cname}" FROM "{t}" '
                        f'WHERE "{cname}" IS NOT NULL LIMIT 11')]
                    if 0 < len(vals) <= 10:
                        hints.append(f"-- {t}.{cname} exact values: {vals}")
            parts.append(sql + ("\n" + "\n".join(hints) if hints else ""))
        conn.close()
        return "\n\n".join(parts)

    def summary(self):
        return "\n".join(
            f"{t}({', '.join(c for c, _ in self._columns(t))})" for t in self.tables)

    # ---------- RAG ----------
    def retrieve(self, question, k=5):
        if len(self.tables) <= 8:  # chhota database: sab tables bhej do
            return list(self.tables)
        sc = self.bm25.scores(question)
        top = [n for n, s in sorted(sc.items(), key=lambda x: x[1], reverse=True) if s > 0][:k]
        final = list(top)
        for t in top:  # xyz_id column se xyz / xyzs table jodo
            for cname, _ in self._columns(t):
                if cname.lower().endswith("_id"):
                    base = cname[:-3].lower()
                    for cand in (base, base + "s", base + "es"):
                        if cand in self.tables and cand not in final:
                            final.append(cand)
        return final or list(self.tables[:5])

    # ---------- planner ----------
    def plan(self, question):
        import json
        prompt = f"""You are a planner for a text-to-SQL system.
The database has these tables and columns:
{self.summary()}

Decide if the user's question is clear enough to write SQL, or has a real
ambiguity that would change the answer (for example: which column defines
"revenue" or "best", which orders/rows to include, or an unclear time range).
Do NOT ask if the question is already clear (a simple list, count, or filter).
Ask at most ONE short question, in the user's language style (Hinglish if used).

Reply with ONLY this JSON:
{{"clear": true, "clarifying_question": "", "options": []}}
or
{{"clear": false, "clarifying_question": "...", "options": ["option 1", "option 2"]}}

Question: {question}"""
        text = ask_llm(prompt)
        m = re.search(r"\{.*\}", text, re.DOTALL)
        try:
            d = json.loads(m.group(0))
            return {"clear": bool(d.get("clear", True)),
                    "clarifying_question": d.get("clarifying_question", ""),
                    "options": d.get("options", [])}
        except Exception:
            return {"clear": True, "clarifying_question": "", "options": []}

    # ---------- SQL ----------
    def repair(self, sql):
        """LLM ne jo table naam banaya jo database mein hai hi nahi, use asli table se badalta hai.
        Blocked tables aur sqlite_ tables ko nahi chhuta. Badli hui SQL phir bhi validator se guzarti hai."""
        try:
            tree = sqlglot.parse_one(sql, read="sqlite")
        except Exception:
            return sql  # multi-statement ya parse error: validator sambhalega

        allowed = list(self.tables)
        if not allowed:
            return sql
        allowed_l = {t.lower() for t in allowed}
        ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
        changed = False

        for table in tree.find_all(exp.Table):
            name = table.name.lower()
            if (name in ctes or name in allowed_l or name in self.blocked
                    or name.startswith("sqlite_")):
                continue
            if len(allowed) == 1:
                new = allowed[0]
            else:
                match = difflib.get_close_matches(name, list(allowed_l), n=1, cutoff=0.6)
                if not match:
                    continue
                new = next(t for t in allowed if t.lower() == match[0])
            table.set("this", exp.to_identifier(new))
            changed = True

        return clean_sql(tree.sql(dialect="sqlite")) if changed else sql

    def validate(self, sql):
        try:
            stmts = [s for s in sqlglot.parse(sql, read="sqlite") if s is not None]
        except sqlglot.errors.SqlglotError as e:
            raise ValidationError(f"SQL parse nahi hui: {e}")
        if len(stmts) != 1:
            raise ValidationError("Sirf ek statement allowed hai.")
        tree = stmts[0]
        if not isinstance(tree, (exp.Select, exp.Union)):
            raise ValidationError("Sirf SELECT query allowed hai.")
        for node in tree.walk():
            if isinstance(node, FORBIDDEN):
                raise ValidationError(f"Forbidden operation: {type(node).__name__}")
        ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
        allowed = {t.lower() for t in self.tables}
        for table in tree.find_all(exp.Table):
            name = table.name.lower()
            if name in ctes:
                continue
            if name not in allowed:
                raise UnknownTableError(f"Table '{name}' allowed nahi hai.")
        if tree.args.get("limit") is None:
            tree = tree.limit(MAX_ROWS)
        return tree.sql(dialect="sqlite")

    def run(self, sql):
        safe = self.validate(sql)              # layer 1
        conn = self._ro()                      # layer 2: read-only
        deadline = time.time() + 5             # layer 3: time limit
        conn.set_progress_handler(lambda: 1 if time.time() > deadline else 0, 100000)
        cur = conn.execute(safe)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        conn.close()
        return cols, rows

    def generate(self, question, schema):
        prompt = f"""You are an expert SQLite analyst.
Today's date is {date.today().isoformat()}.

Database schema:
{schema}

Rules:
- Write ONE SQLite SELECT query that answers the question.
- Use only the tables and columns in the schema.
- The ONLY tables that exist are: {', '.join(self.tables)}. Never invent other tables.
- Copy table and column names exactly as written in the schema (they are lowercase with underscores).
- Text comparisons are case-sensitive. Use the exact values listed in the '-- exact values' comments.
- The question may be in Hinglish; understand it and write normal SQL.
- If the question asks for a list of names or entities (customers, products, cities), use SELECT DISTINCT so duplicates do not repeat.
- Return ONLY the SQL, no explanation.

Question: {question}
"""
        return clean_sql(ask_llm(prompt))

    def fix(self, question, schema, bad_sql, error):
        prompt = f"""You are an expert SQLite analyst. Your SQL failed. Fix it.

Database schema:
{schema}

The ONLY tables that exist are: {', '.join(self.tables)}.
Copy table and column names exactly as written in the schema.

Question: {question}

Failed SQL:
{bad_sql}

Database error:
{error}

Return ONLY the corrected SQLite SELECT query."""
        return clean_sql(ask_llm(prompt))

    def answer(self, question, schema, max_retries=2):
        sql = self.repair(self.generate(question, schema))
        attempts = []
        for i in range(max_retries + 1):
            try:
                cols, rows = self.run(sql)
                attempts.append({"sql": sql, "error": None})
                return {"columns": cols, "rows": rows, "attempts": attempts}
            except UnknownTableError as e:
                attempts.append({"sql": sql, "error": str(e)})
                if i == max_retries:
                    e.attempts = attempts
                    raise
                sql = self.repair(self.fix(
                    question, schema, sql,
                    f"{e} Use ONLY these tables: {', '.join(self.tables)}"))
            except ValidationError as e:
                attempts.append({"sql": sql, "error": str(e)})
                e.attempts = attempts
                raise
            except sqlite3.Error as e:
                attempts.append({"sql": sql, "error": str(e)})
                if i == max_retries:
                    e.attempts = attempts
                    raise
                sql = self.repair(self.fix(question, schema, sql, str(e)))


def main():
    args = sys.argv[1:]
    if not args:
        print("Use: python universal_pipeline.py database.db [--block table1,table2]")
        return
    db = args[0]
    if not os.path.exists(db):
        print("Database file nahi mili:", db)
        return
    blocked = args[args.index("--block") + 1].split(",") if "--block" in args else []

    eng = Engine(db, blocked)
    print(f"Database: {db}")
    print("Tables:", eng.tables)
    if blocked:
        print("Blocked:", blocked)
    print("Band karne ke liye 'exit' likho.\n")

    while True:
        question = input("You can ask me a question: ").strip()
        if question.lower() in ("exit", "quit", "q"):
            break
        if not question:
            continue
        try:
            p = eng.plan(question)
            if not p["clear"] and p["options"]:
                print("\nPlanner:", p["clarifying_question"])
                for i, opt in enumerate(p["options"], 1):
                    print(f"  {i}. {opt}")
                choice = input("Number chuno (ya Enter dabao skip karne ke liye): ").strip()
                if choice.isdigit() and 1 <= int(choice) <= len(p["options"]):
                    question += f" (Clarification: {p['options'][int(choice) - 1]})"
                    print("Final sawal:", question)

            tables = eng.retrieve(question)
            print("\nTables chuni:", tables)
            result = eng.answer(question, eng.schema(tables))

            for i, a in enumerate(result["attempts"], 1):
                status = "OK" if a["error"] is None else f"ERROR: {a['error']}"
                print(f"\nAttempt {i}: {status}\n{a['sql']}")

            df = pd.DataFrame(result["rows"], columns=result["columns"])
            print("\nResult:")
            print("(koi row nahi mili)" if df.empty else df.head(20).to_string(index=False))
            print(f"\n({len(df)} rows)\n")
        except ValidationError as e:
            print("\nBLOCKED by validator:", e, "\n")
        except Exception as e:
            print("\nError:", e, "\n")


if __name__ == "__main__":
    main()
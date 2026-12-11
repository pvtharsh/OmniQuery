import os
import re
import sqlite3
import sys

import pandas as pd


def clean_name(name: str) -> str:
    """Table/column ka naam SQL ke layak banata hai."""
    name = re.sub(r"[^0-9a-zA-Z_]+", "_", str(name).strip().lower()).strip("_")
    if not name:
        name = "col"
    if name[0].isdigit():
        name = "c_" + name
    return name


def unique(names):
    seen, out = {}, []
    for n in names:
        if n in seen:
            seen[n] += 1
            out.append(f"{n}_{seen[n]}")
        else:
            seen[n] = 0
            out.append(n)
    return out


def read_any(path: str) -> pd.DataFrame:
    ext = os.path.splitext(path)[1].lower()
    if ext in (".xlsx", ".xls"):
        return pd.read_excel(path)
    try:
        return pd.read_csv(path)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="latin-1")


def load_files(paths, db_path="user_data.db"):
    """Ek ya zyada CSV/Excel files se SQLite database banata hai."""
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    summary = []
    for p in paths:
        df = read_any(p)
        df.columns = unique([clean_name(c) for c in df.columns])
        table = clean_name(os.path.splitext(os.path.basename(p))[0])
        df.to_sql(table, conn, index=False)
        summary.append((table, list(df.columns), len(df)))
    conn.close()
    return summary


if __name__ == "__main__":
    files = sys.argv[1:]
    if not files:
        print("Use: python db_loader.py file1.csv [file2.csv ...]")
        sys.exit(1)
    for table, cols, n in load_files(files):
        print(f"Table '{table}': {n} rows")
        print("  columns:", cols)
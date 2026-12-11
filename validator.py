import sqlite3

import sqlglot
from sqlglot import exp

# sensitive tables: kabhi allowed nahi
BLOCKED_TABLES = {"employees", "payroll"}
MAX_ROWS = 1000

FORBIDDEN = tuple(
    getattr(exp, name)
    for name in ["Insert", "Update", "Delete", "Drop", "Create", "Alter",
                 "Command", "Pragma", "Attach", "Merge", "TruncateTable"]
    if hasattr(exp, name)
)


class ValidationError(Exception):
    pass


def _load_allowed_tables():
    conn = sqlite3.connect("file:company.db?mode=ro", uri=True)
    names = {
        r[0].lower()
        for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    }
    conn.close()
    return names - BLOCKED_TABLES


ALLOWED_TABLES = _load_allowed_tables()


def validate_sql(sql: str) -> str:
    """SQL check karta hai. Safe ho toh (limit ke saath) SQL lautata hai, warna error."""
    try:
        statements = [s for s in sqlglot.parse(sql, read="sqlite") if s is not None]
    except sqlglot.errors.SqlglotError as e:
        raise ValidationError(f"SQL parse nahi hui: {e}")

    if len(statements) != 1:
        raise ValidationError("Sirf ek statement allowed hai.")

    tree = statements[0]

    if not isinstance(tree, (exp.Select, exp.Union)):
        raise ValidationError("Sirf SELECT query allowed hai.")

    for node in tree.walk():
        if isinstance(node, FORBIDDEN):
            raise ValidationError(f"Forbidden operation: {type(node).__name__}")

    cte_names = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        name = table.name.lower()
        if name in cte_names:
            continue
        if name not in ALLOWED_TABLES:
            raise ValidationError(f"Table '{name}' allowed nahi hai.")

    if tree.args.get("limit") is None:
        tree = tree.limit(MAX_ROWS)

    return tree.sql(dialect="sqlite")
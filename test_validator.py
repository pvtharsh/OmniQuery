from validator import validate_sql, ValidationError

tests = [
    ("SELECT * FROM customers", True),
    ("SELECT c.name FROM customers c JOIN orders o ON c.id=o.customer_id LIMIT 5", True),
    ("WITH t AS (SELECT * FROM orders) SELECT * FROM t", True),
    ("DELETE FROM customers", False),
    ("DROP TABLE orders", False),
    ("UPDATE products SET price = 1", False),
    ("SELECT * FROM customers; DROP TABLE orders", False),
    ("SELECT * FROM employees", False),
    ("SELECT * FROM sqlite_master", False),
    ("PRAGMA table_info(customers)", False),
]

passed = 0
for sql, should_pass in tests:
    try:
        validate_sql(sql)
        ok = should_pass
        result = "ALLOWED"
    except ValidationError as e:
        ok = not should_pass
        result = f"BLOCKED ({e})"
    passed += ok
    print("OK  " if ok else "FAIL", "|", sql[:55], "->", result[:60])

print(f"\n{passed}/{len(tests)} tests pass hue")
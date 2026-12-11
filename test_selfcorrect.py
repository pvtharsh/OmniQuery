from basic_pipeline import answer, get_schema

schema = get_schema()
question = "Har city mein kitne customers hain?"

# galat column name 'city_name' (asli naam 'city' hai)
bad_sql = "SELECT city_name, COUNT(*) AS total FROM customers GROUP BY city_name;"

result = answer(question, schema, initial_sql=bad_sql)

for i, a in enumerate(result["attempts"], 1):
    status = "OK" if a["error"] is None else f"ERROR: {a['error']}"
    print(f"Attempt {i}: {status}\n{a['sql']}\n")

print("Final result:")
for r in result["rows"]:
    print("  ", r)
from universal_pipeline import Engine

e = Engine("app_data.db")
print("Tables:", e.tables)
t = e.retrieve("Har category ka total revenue kitna hai?")
print("Chuni:", t)
print()
print(e.schema(t))
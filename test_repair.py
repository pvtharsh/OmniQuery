from universal_pipeline import Engine

e = Engine("app_data.db")
print("Tables:", e.tables)
print(e.repair("SELECT DISTINCT customer_name FROM customers WHERE city = 'Hyderabad'"))
print(e.repair("SELECT * FROM Customer"))
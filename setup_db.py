import os
import random
import sqlite3
from datetime import date, timedelta

random.seed(42)
DB = "company.db"
if os.path.exists(DB):
    os.remove(DB)

conn = sqlite3.connect(DB)
cur = conn.cursor()

cur.executescript("""
CREATE TABLE categories (id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE suppliers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);
CREATE TABLE products (
    id INTEGER PRIMARY KEY, name TEXT, category_id INTEGER,
    supplier_id INTEGER, price REAL
);
CREATE TABLE customers (
    id INTEGER PRIMARY KEY, name TEXT, email TEXT, city TEXT, signup_date TEXT
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY, customer_id INTEGER, order_date TEXT,
    status TEXT, amount REAL
);
CREATE TABLE order_items (
    id INTEGER PRIMARY KEY, order_id INTEGER, product_id INTEGER,
    quantity INTEGER, unit_price REAL
);
CREATE TABLE payments (
    id INTEGER PRIMARY KEY, order_id INTEGER, method TEXT,
    amount REAL, paid_date TEXT, status TEXT
);
CREATE TABLE shipments (
    id INTEGER PRIMARY KEY, order_id INTEGER, carrier TEXT,
    shipped_date TEXT, delivered_date TEXT, status TEXT
);
CREATE TABLE reviews (
    id INTEGER PRIMARY KEY, product_id INTEGER, customer_id INTEGER,
    rating INTEGER, review_date TEXT
);
CREATE TABLE employees (
    id INTEGER PRIMARY KEY, name TEXT, department TEXT,
    salary REAL, hire_date TEXT
);
""")

today = date.today()


def rand_date(days_ago_max, days_ago_min=0):
    return (today - timedelta(days=random.randint(days_ago_min, days_ago_max))).isoformat()


first = ["Rahul", "Priya", "Amit", "Sneha", "Vikram", "Anjali", "Rohan", "Pooja",
         "Karan", "Neha", "Arjun", "Divya", "Suresh", "Kavita", "Manish", "Ritu"]
last = ["Sharma", "Verma", "Reddy", "Patel", "Singh", "Das", "Nair", "Gupta",
        "Mishra", "Rao", "Iyer", "Khan", "Joshi", "Mehta", "Panda", "Behera"]
cities = ["Hyderabad", "Bengaluru", "Mumbai", "Delhi", "Chennai",
          "Pune", "Kolkata", "Bhubaneswar", "Jaipur", "Ahmedabad"]

# categories
cats = ["Electronics", "Clothing", "Home", "Books", "Sports"]
cur.executemany("INSERT INTO categories (name) VALUES (?)", [(c,) for c in cats])

# suppliers
for i in range(1, 9):
    cur.execute("INSERT INTO suppliers (name, city) VALUES (?, ?)",
                (f"Supplier {i} Pvt Ltd", random.choice(cities)))

# products
product_names = {
    1: ["Wireless Earbuds", "Smartphone", "Laptop", "Power Bank", "Smart Watch", "Bluetooth Speaker", "Tablet", "Keyboard"],
    2: ["T-Shirt", "Jeans", "Jacket", "Kurta", "Sneakers", "Hoodie", "Saree", "Cap"],
    3: ["Mixer Grinder", "Bedsheet Set", "Table Lamp", "Water Bottle", "Cookware Set", "Curtains", "Wall Clock", "Iron Box"],
    4: ["Python Basics", "SQL Handbook", "Data Science Guide", "Novel Collection", "Cook Book", "History of India", "Career Guide", "Comic Set"],
    5: ["Cricket Bat", "Yoga Mat", "Football", "Dumbbell Set", "Badminton Racket", "Running Shoes", "Skipping Rope", "Gym Bag"],
}
price_range = {1: (800, 60000), 2: (300, 3500), 3: (400, 5000), 4: (150, 900), 5: (250, 4000)}
for cat_id, names in product_names.items():
    lo, hi = price_range[cat_id]
    for n in names:
        cur.execute(
            "INSERT INTO products (name, category_id, supplier_id, price) VALUES (?, ?, ?, ?)",
            (n, cat_id, random.randint(1, 8), round(random.uniform(lo, hi), 2)),
        )

# customers
for i in range(1, 201):
    f, l = random.choice(first), random.choice(last)
    cur.execute(
        "INSERT INTO customers (name, email, city, signup_date) VALUES (?, ?, ?, ?)",
        (f"{f} {l}", f"{f}.{l}{i}@example.com".lower(), random.choice(cities), rand_date(730, 200)),
    )

# orders, items, payments, shipments
statuses = ["Delivered"] * 7 + ["Shipped", "Pending", "Cancelled"]
methods = ["UPI", "Credit Card", "Debit Card", "Net Banking", "Cash on Delivery"]
carriers = ["Delhivery", "BlueDart", "Ecom Express", "India Post"]

for order_id in range(1, 1501):
    cust = random.randint(1, 200)
    odate = rand_date(365)
    status = random.choice(statuses)
    total = 0.0
    for _ in range(random.randint(1, 4)):
        pid = random.randint(1, 40)
        price = cur.execute("SELECT price FROM products WHERE id=?", (pid,)).fetchone()[0]
        qty = random.randint(1, 3)
        total += price * qty
        cur.execute(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
            (order_id, pid, qty, price),
        )
    cur.execute(
        "INSERT INTO orders (id, customer_id, order_date, status, amount) VALUES (?, ?, ?, ?, ?)",
        (order_id, cust, odate, status, round(total, 2)),
    )
    pay_status = "Refunded" if status == "Cancelled" else ("Pending" if status == "Pending" else "Paid")
    cur.execute(
        "INSERT INTO payments (order_id, method, amount, paid_date, status) VALUES (?, ?, ?, ?, ?)",
        (order_id, random.choice(methods), round(total, 2), odate, pay_status),
    )
    if status in ("Delivered", "Shipped"):
        shipped = date.fromisoformat(odate) + timedelta(days=random.randint(1, 3))
        delivered = (shipped + timedelta(days=random.randint(2, 6))).isoformat() if status == "Delivered" else None
        cur.execute(
            "INSERT INTO shipments (order_id, carrier, shipped_date, delivered_date, status) VALUES (?, ?, ?, ?, ?)",
            (order_id, random.choice(carriers), shipped.isoformat(), delivered, status),
        )

# reviews
for _ in range(600):
    cur.execute(
        "INSERT INTO reviews (product_id, customer_id, rating, review_date) VALUES (?, ?, ?, ?)",
        (random.randint(1, 40), random.randint(1, 200), random.randint(1, 5), rand_date(365)),
    )

# employees
depts = ["Sales", "Support", "Engineering", "HR", "Finance"]
for i in range(1, 31):
    cur.execute(
        "INSERT INTO employees (name, department, salary, hire_date) VALUES (?, ?, ?, ?)",
        (f"{random.choice(first)} {random.choice(last)}", random.choice(depts),
         random.randint(25000, 150000), rand_date(2000, 30)),
    )

conn.commit()

# verify
print("Table counts:")
for (t,) in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
    n = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"  {t}: {n}")

print("\nTop 5 customers in Hyderabad (last 6 months):")
rows = conn.execute("""
    SELECT c.name, ROUND(SUM(o.amount), 2) AS revenue
    FROM customers c JOIN orders o ON c.id = o.customer_id
    WHERE c.city = 'Hyderabad' AND o.order_date >= date('now', '-6 months')
    GROUP BY c.id ORDER BY revenue DESC LIMIT 5
""").fetchall()
for r in rows:
    print("  ", r)

conn.close()
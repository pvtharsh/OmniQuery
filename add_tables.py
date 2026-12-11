import random
import sqlite3
from datetime import date, timedelta

random.seed(7)
conn = sqlite3.connect("company.db")
cur = conn.cursor()
today = date.today()


def d(max_ago, min_ago=0):
    return (today - timedelta(days=random.randint(min_ago, max_ago))).isoformat()


cities = ["Hyderabad", "Bengaluru", "Mumbai", "Delhi", "Chennai",
          "Pune", "Kolkata", "Bhubaneswar", "Jaipur", "Ahmedabad"]

cur.executescript("""
DROP TABLE IF EXISTS warehouses;
DROP TABLE IF EXISTS inventory;
DROP TABLE IF EXISTS discounts;
DROP TABLE IF EXISTS order_discounts;
DROP TABLE IF EXISTS returns;
DROP TABLE IF EXISTS addresses;
DROP TABLE IF EXISTS wishlists;
DROP TABLE IF EXISTS support_tickets;
DROP TABLE IF EXISTS payroll;
DROP TABLE IF EXISTS loyalty_points;
DROP TABLE IF EXISTS marketing_campaigns;
DROP TABLE IF EXISTS campaign_orders;
DROP TABLE IF EXISTS price_history;
DROP TABLE IF EXISTS cart_items;
DROP TABLE IF EXISTS login_history;

CREATE TABLE warehouses (id INTEGER PRIMARY KEY, name TEXT, city TEXT);
CREATE TABLE inventory (id INTEGER PRIMARY KEY, product_id INTEGER, warehouse_id INTEGER, stock_qty INTEGER);
CREATE TABLE discounts (id INTEGER PRIMARY KEY, code TEXT, percent INTEGER, start_date TEXT, end_date TEXT);
CREATE TABLE order_discounts (id INTEGER PRIMARY KEY, order_id INTEGER, discount_id INTEGER);
CREATE TABLE returns (id INTEGER PRIMARY KEY, order_id INTEGER, product_id INTEGER, reason TEXT, return_date TEXT, refund_amount REAL);
CREATE TABLE addresses (id INTEGER PRIMARY KEY, customer_id INTEGER, address_type TEXT, city TEXT, state TEXT, pincode TEXT);
CREATE TABLE wishlists (id INTEGER PRIMARY KEY, customer_id INTEGER, product_id INTEGER, added_date TEXT);
CREATE TABLE support_tickets (id INTEGER PRIMARY KEY, customer_id INTEGER, order_id INTEGER, issue_type TEXT, status TEXT, created_date TEXT, resolved_date TEXT, assigned_employee_id INTEGER);
CREATE TABLE payroll (id INTEGER PRIMARY KEY, employee_id INTEGER, month TEXT, gross_amount REAL, tax_deducted REAL);
CREATE TABLE loyalty_points (id INTEGER PRIMARY KEY, customer_id INTEGER, points INTEGER, updated_date TEXT);
CREATE TABLE marketing_campaigns (id INTEGER PRIMARY KEY, name TEXT, channel TEXT, budget REAL, start_date TEXT, end_date TEXT);
CREATE TABLE campaign_orders (id INTEGER PRIMARY KEY, campaign_id INTEGER, order_id INTEGER);
CREATE TABLE price_history (id INTEGER PRIMARY KEY, product_id INTEGER, old_price REAL, new_price REAL, changed_date TEXT);
CREATE TABLE cart_items (id INTEGER PRIMARY KEY, customer_id INTEGER, product_id INTEGER, quantity INTEGER, added_date TEXT);
CREATE TABLE login_history (id INTEGER PRIMARY KEY, customer_id INTEGER, login_date TEXT, device TEXT);
""")

# warehouses + inventory
for i, c in enumerate(["Hyderabad", "Mumbai", "Delhi", "Bengaluru", "Kolkata"], 1):
    cur.execute("INSERT INTO warehouses (name, city) VALUES (?, ?)", (f"{c} Central Warehouse", c))
for p in range(1, 41):
    for w in range(1, 6):
        cur.execute("INSERT INTO inventory (product_id, warehouse_id, stock_qty) VALUES (?, ?, ?)",
                    (p, w, random.randint(0, 500)))

# discounts + order_discounts
for code, pct in [("WELCOME10", 10), ("FESTIVE20", 20), ("SAVE15", 15), ("FLASH25", 25), ("LOYAL5", 5)]:
    cur.execute("INSERT INTO discounts (code, percent, start_date, end_date) VALUES (?, ?, ?, ?)",
                (code, pct, d(365, 200), d(199, 0)))
for oid in random.sample(range(1, 1501), 400):
    cur.execute("INSERT INTO order_discounts (order_id, discount_id) VALUES (?, ?)",
                (oid, random.randint(1, 5)))

# returns
reasons = ["Damaged", "Wrong item", "Not as described", "Size issue", "Changed mind"]
for oid in random.sample(range(1, 1501), 150):
    cur.execute("INSERT INTO returns (order_id, product_id, reason, return_date, refund_amount) VALUES (?, ?, ?, ?, ?)",
                (oid, random.randint(1, 40), random.choice(reasons), d(300), round(random.uniform(200, 20000), 2)))

# addresses, wishlists, loyalty_points, cart_items, login_history
for cid in range(1, 201):
    cur.execute("INSERT INTO addresses (customer_id, address_type, city, state, pincode) VALUES (?, ?, ?, ?, ?)",
                (cid, random.choice(["Home", "Office"]), random.choice(cities), "India", str(random.randint(100000, 999999))))
    cur.execute("INSERT INTO loyalty_points (customer_id, points, updated_date) VALUES (?, ?, ?)",
                (cid, random.randint(0, 5000), d(60)))
for _ in range(500):
    cur.execute("INSERT INTO wishlists (customer_id, product_id, added_date) VALUES (?, ?, ?)",
                (random.randint(1, 200), random.randint(1, 40), d(300)))
for _ in range(300):
    cur.execute("INSERT INTO cart_items (customer_id, product_id, quantity, added_date) VALUES (?, ?, ?, ?)",
                (random.randint(1, 200), random.randint(1, 40), random.randint(1, 3), d(30)))
for _ in range(2000):
    cur.execute("INSERT INTO login_history (customer_id, login_date, device) VALUES (?, ?, ?)",
                (random.randint(1, 200), d(180), random.choice(["Android", "iOS", "Web"])))

# support tickets
for _ in range(400):
    created = d(250, 5)
    solved = random.random() < 0.7
    cur.execute("INSERT INTO support_tickets (customer_id, order_id, issue_type, status, created_date, resolved_date, assigned_employee_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (random.randint(1, 200), random.randint(1, 1500),
                 random.choice(["Delivery delay", "Payment issue", "Refund", "Product quality", "Other"]),
                 "Resolved" if solved else "Open", created,
                 (date.fromisoformat(created) + timedelta(days=random.randint(1, 5))).isoformat() if solved else None,
                 random.randint(1, 30)))

# payroll (sensitive)
for eid in range(1, 31):
    for m in range(1, 7):
        gross = random.randint(25000, 150000)
        cur.execute("INSERT INTO payroll (employee_id, month, gross_amount, tax_deducted) VALUES (?, ?, ?, ?)",
                    (eid, f"2026-{m:02d}", gross, round(gross * 0.1, 2)))

# marketing
for name, ch in [("Diwali Sale", "Email"), ("Summer Splash", "Instagram"), ("Back to School", "Google Ads"),
                 ("New Year Offer", "WhatsApp"), ("Monsoon Deals", "Facebook")]:
    cur.execute("INSERT INTO marketing_campaigns (name, channel, budget, start_date, end_date) VALUES (?, ?, ?, ?, ?)",
                (name, ch, random.randint(50000, 500000), d(365, 100), d(99, 0)))
for oid in random.sample(range(1, 1501), 500):
    cur.execute("INSERT INTO campaign_orders (campaign_id, order_id) VALUES (?, ?)", (random.randint(1, 5), oid))

# price history
for _ in range(120):
    old = round(random.uniform(300, 40000), 2)
    cur.execute("INSERT INTO price_history (product_id, old_price, new_price, changed_date) VALUES (?, ?, ?, ?)",
                (random.randint(1, 40), old, round(old * random.uniform(0.8, 1.2), 2), d(365)))

conn.commit()

tables = [r[0] for r in cur.execute(
    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
print(f"Total tables: {len(tables)}")
for t in tables:
    print(f"  {t}: {conn.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]}")
conn.close()
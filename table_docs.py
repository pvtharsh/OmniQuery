# Har table ka description (Hinglish shabd bhi hain)
TABLE_DOCS = {
    "customers": "customers table: customer id, name, email, city, signup_date. grahak, customer, log, shehar, city, signup, registration.",
    "orders": "orders table: order id, customer_id, order_date, status (Delivered, Shipped, Pending, Cancelled), amount. revenue, sales, total order amount, kitne orders, order count, cancel, bikri.",
    "order_items": "order_items table: line items of each order, order_id, product_id, quantity, unit_price. kitne bike, units sold, quantity, best selling, sabse zyada bikne wala, product revenue.",
    "products": "products table: product id, name, category_id, supplier_id, price. item, saman, product, price, mehnga, sasta, catalog.",
    "categories": "categories table: category id and name (Electronics, Clothing, Home, Books, Sports). category wise, vibhag, type of product.",
    "suppliers": "suppliers table: supplier id, name, city. vendor, supplier, maal dene wala, supply.",
    "payments": "payments table: order_id, payment method (UPI, Credit Card, Debit Card, Net Banking, Cash on Delivery), amount, paid_date, status (Paid, Pending, Refunded). paisa, payment, bhugtan, refund, UPI, card.",
    "shipments": "shipments table: order_id, carrier (Delhivery, BlueDart, Ecom Express, India Post), shipped_date, delivered_date, status. delivery, shipping, courier, dispatch, kab pahuncha, delay.",
    "reviews": "reviews table: product_id, customer_id, rating 1 to 5, review_date. rating, feedback, review, stars, kaisa laga.",
    "returns": "returns table: order_id, product_id, reason (Damaged, Wrong item, Not as described, Size issue, Changed mind), return_date, refund_amount. return, wapas, refund, damaged, galat item.",
    "addresses": "addresses table: customer_id, address_type (Home, Office), city, state, pincode. pata, address, delivery address, pincode.",
    "wishlists": "wishlists table: customer_id, product_id, added_date. wishlist, pasand, save kiya, favorite products.",
    "cart_items": "cart_items table: customer_id, product_id, quantity, added_date. cart, abandoned cart, basket, khareedna baaki.",
    "inventory": "inventory table: product_id, warehouse_id, stock_qty. stock, inventory, maal kitna bacha, out of stock, kam stock.",
    "warehouses": "warehouses table: warehouse id, name, city. godown, warehouse, storage location.",
    "discounts": "discounts table: discount code, percent, start_date, end_date (WELCOME10, FESTIVE20 etc). coupon, offer, chhoot, discount, promo code.",
    "order_discounts": "order_discounts table: links order_id to discount_id. kis order pe kaun sa coupon laga, discount used, coupon usage.",
    "marketing_campaigns": "marketing_campaigns table: campaign name, channel (Email, Instagram, Google Ads, WhatsApp, Facebook), budget, start_date, end_date. campaign, marketing, ad, vigyapan, channel, budget.",
    "campaign_orders": "campaign_orders table: links campaign_id to order_id. kis campaign se kitne orders aaye, campaign performance, conversion.",
    "price_history": "price_history table: product_id, old_price, new_price, changed_date. price change, rate badla, pehle kitna tha, price history.",
    "loyalty_points": "loyalty_points table: customer_id, points, updated_date. loyalty, reward points, points balance.",
    "login_history": "login_history table: customer_id, login_date, device (Android, iOS, Web). login, active users, kaun kab aaya, device, app usage.",
    "support_tickets": "support_tickets table: customer_id, order_id, issue_type (Delivery delay, Payment issue, Refund, Product quality, Other), status (Open, Resolved), created_date, resolved_date, assigned_employee_id. complaint, shikayat, support, ticket, open ticket, resolution time.",
    # sensitive tables: LLM ko kabhi nahi dikhayenge
    "employees": "employees table: name, department, salary, hire_date. karmchari, staff, salary, tankhwah.",
    "payroll": "payroll table: employee_id, month, gross_amount, tax_deducted. payroll, salary slip, tax.",
}

# Ye do tables search se hamesha bahar rahengi
EXCLUDE = {"employees", "payroll"}
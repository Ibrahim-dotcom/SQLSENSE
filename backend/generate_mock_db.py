import os
import sqlite3
import random
from datetime import datetime, timedelta

def create_demo_db():
    db_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "demo_data")
    os.makedirs(db_dir, exist_ok=True)
    db_path = os.path.join(db_dir, "sqlsense_demo.db")
    
    # Remove existing if any
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except Exception:
            pass
            
    print(f"Creating mock database at: {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create Tables
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT,
        city TEXT,
        join_date TEXT NOT NULL
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        product_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        category TEXT NOT NULL,
        price REAL NOT NULL,
        stock_quantity INTEGER NOT NULL,
        status TEXT NOT NULL
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        order_date TEXT NOT NULL,
        total_amount REAL NOT NULL,
        shipping_status TEXT NOT NULL,
        FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS order_items (
        item_id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        unit_price REAL NOT NULL,
        discount REAL NOT NULL DEFAULT 0.0,
        FOREIGN KEY (order_id) REFERENCES orders (order_id),
        FOREIGN KEY (product_id) REFERENCES products (product_id)
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        payment_date TEXT NOT NULL,
        amount REAL NOT NULL,
        payment_method TEXT NOT NULL,
        payment_status TEXT NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders (order_id)
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS reviews (
        review_id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        customer_id INTEGER NOT NULL,
        rating INTEGER NOT NULL,
        review_text TEXT,
        review_date TEXT NOT NULL,
        FOREIGN KEY (product_id) REFERENCES products (product_id),
        FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
    )
    """)
    
    # Dummy Data lists
    first_names = ["John", "Jane", "Alice", "Bob", "Charlie", "David", "Emma", "Frank", "Grace", "Henry", "Isabella", "Jack", "Kate", "Liam", "Mia", "Noah", "Olivia", "Peter", "Ryan", "Sophia"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin"]
    cities = ["Lagos", "Abuja", "Ibadan", "Port Harcourt", "Benin City", "Kano", "Kaduna", "Enugu", "Abeokuta", "Jos"]
    
    categories = {
        "Electronics": [
            ("Smartphone Alpha", "High-performance smartphone with 128GB storage.", 299.99),
            ("Wireless Headphones", "Active noise cancelling wireless over-ear headphones.", 89.99),
            ("4K Ultra Monitor", "27-inch IPS gaming monitor with 144Hz refresh rate.", 249.99),
            ("Smart Watch S3", "Waterproof fitness tracker smart watch with heart monitor.", 129.99),
            ("Bluetooth Speaker", "Portable waterproof stereo speaker with deep bass.", 49.99)
        ],
        "Clothing": [
            ("Classic Denim Jacket", "Unisex blue denim button-up jacket.", 59.99),
            ("Premium Cotton Tee", "Super soft combed organic cotton slim fit t-shirt.", 19.99),
            ("Running Sneakers", "Lightweight breathable athletic mesh running shoes.", 79.99),
            ("Leather Waist Belt", "100% genuine full-grain leather classic belt.", 29.99),
            ("Cozy Knit Sweater", "Warm cable-stitched crewneck winter sweater.", 45.00)
        ],
        "Home & Kitchen": [
            ("Espresso Coffee Maker", "15-bar pump espresso and cappuccino maker machine.", 119.99),
            ("Stainless Steel Cookware Set", "10-piece non-stick induction dishwasher-safe pot set.", 159.99),
            ("Robot Vacuum Cleaner", "Smart self-charging quiet vacuum sweep robot.", 199.99),
            ("Aroma Diffuser", "Ultrasonic cool mist essential oil humidifier.", 24.99),
            ("Air Fryer Max", "5.5-liter oil-free digital touchscreen hot air cooker.", 89.99)
        ],
        "Books": [
            ("Python Programming Guide", "Mastering backend development and data science.", 39.99),
            ("Introduction to SQL", "A comprehensive guide to relational database design.", 29.99),
            ("Artificial Intelligence Future", "How machine learning and LLMs are shaping society.", 34.99),
            ("History of Computing", "From mechanical abacus to quantum supercomputers.", 24.99),
            ("The Startup Handbook", "Practical lessons for building scalable tech startups.", 19.99)
        ]
    }
    
    # 1. Insert Customers
    customers_data = []
    base_date = datetime.now() - timedelta(days=365)
    for i in range(25):
        fn = random.choice(first_names)
        ln = random.choice(last_names)
        email = f"{fn.lower()}.{ln.lower()}{random.randint(10, 99)}@gmail.com"
        phone = f"+23480{random.randint(10000000, 99999999)}"
        city = random.choice(cities)
        join_date = (base_date + timedelta(days=random.randint(0, 180))).strftime("%Y-%m-%d")
        customers_data.append((fn, ln, email, phone, city, join_date))
        
    cursor.executemany("""
    INSERT INTO customers (first_name, last_name, email, phone, city, join_date)
    VALUES (?, ?, ?, ?, ?, ?)
    """, customers_data)
    
    # 2. Insert Products
    products_data = []
    for category, items in categories.items():
        for name, desc, price in items:
            stock = random.randint(5, 100)
            status = "In Stock" if stock > 10 else "Low Stock"
            products_data.append((name, desc, category, price, stock, status))
            
    cursor.executemany("""
    INSERT INTO products (name, description, category, price, stock_quantity, status)
    VALUES (?, ?, ?, ?, ?, ?)
    """, products_data)
    
    # 3. Insert Orders & Order Items
    shipping_statuses = ["Delivered", "Shipped", "Processing", "Cancelled"]
    payment_methods = ["Credit Card", "Bank Transfer", "USSD Code", "Mobile Wallet"]
    payment_statuses = ["Completed", "Pending", "Failed"]
    
    review_texts = {
        5: ["Absolutely amazing! Exceeded all expectations.", "Outstanding quality, highly recommended!", "Brilliant product, five stars!"],
        4: ["Very good product, works as advertised.", "Solid build quality, satisfied with the purchase.", "Great value for money."],
        3: ["It's okay, but has some minor issues.", "Decent quality, not particularly outstanding.", "Average performance."],
        2: ["Disappointed. Build quality is lacking.", "Underperformed compared to the description.", "Would not buy again."],
        1: ["Terrible experience. Broken on arrival.", "Completely useless, do not buy!", "Wasted money."]
    }
    
    order_id = 1
    payment_id = 1
    review_id = 1
    
    for customer_id in range(1, 26):
        # Each customer has between 0 and 4 orders
        num_orders = random.randint(0, 4)
        customer_join_date = datetime.strptime(customers_data[customer_id-1][5], "%Y-%m-%d")
        
        for o in range(num_orders):
            order_date = (customer_join_date + timedelta(days=random.randint(5, 150))).strftime("%Y-%m-%d")
            ship_status = random.choices(shipping_statuses, weights=[0.7, 0.15, 0.1, 0.05])[0]
            
            # Select random 1 to 3 items
            num_items = random.randint(1, 3)
            selected_products = random.sample(range(1, 21), num_items)
            
            items_details = []
            order_total = 0.0
            
            for pid in selected_products:
                qty = random.randint(1, 2)
                # Fetch product price
                orig_price = products_data[pid-1][3]
                discount = random.choice([0.0, 0.0, 0.0, 0.05, 0.10])
                unit_price = orig_price * (1.0 - discount)
                order_total += unit_price * qty
                items_details.append((pid, qty, orig_price, discount))
            
            # Insert Order
            cursor.execute("""
            INSERT INTO orders (customer_id, order_date, total_amount, shipping_status)
            VALUES (?, ?, ?, ?)
            """, (customer_id, order_date, order_total, ship_status))
            
            # Insert Order Items
            for pid, qty, up, disc in items_details:
                cursor.execute("""
                INSERT INTO order_items (order_id, product_id, quantity, unit_price, discount)
                VALUES (?, ?, ?, ?, ?)
                """, (order_id, pid, qty, up, disc))
                
                # Sometime write review for product
                if ship_status == "Delivered" and random.random() > 0.4:
                    rating = random.choices([5, 4, 3, 2, 1], weights=[0.5, 0.3, 0.1, 0.05, 0.05])[0]
                    text = random.choice(review_texts[rating])
                    rev_date = (datetime.strptime(order_date, "%Y-%m-%d") + timedelta(days=random.randint(2, 10))).strftime("%Y-%m-%d")
                    cursor.execute("""
                    INSERT INTO reviews (product_id, customer_id, rating, review_text, review_date)
                    VALUES (?, ?, ?, ?, ?)
                    """, (pid, customer_id, rating, text, rev_date))
            
            # Insert Payment for Order
            pay_method = random.choice(payment_methods)
            pay_status = "Completed" if ship_status in ["Delivered", "Shipped"] else random.choices(payment_statuses, weights=[0.8, 0.1, 0.1])[0]
            pay_date = order_date
            
            cursor.execute("""
            INSERT INTO payments (order_id, payment_date, amount, payment_method, payment_status)
            VALUES (?, ?, ?, ?, ?)
            """, (order_id, pay_date, order_total, pay_method, pay_status))
            
            order_id += 1
            
    conn.commit()
    conn.close()
    print("Mock SQLite database populated successfully with realistic e-commerce logs!")

if __name__ == "__main__":
    create_demo_db()

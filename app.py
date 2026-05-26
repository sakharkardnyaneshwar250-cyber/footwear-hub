from flask import Flask, render_template, request, redirect, session, url_for
import sqlite3

app = Flask(__name__)
app.secret_key = "secret123"

# ---------- DATABASE CONNECTION ----------
def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

# ---------- CREATE TABLES ----------
def init_db():
    import sqlite3

    conn = sqlite3.connect("database.db")   # 👈 YE LINE MISSING HOGI
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        price INTEGER,
        image TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        total INTEGER
    )
    """)

    conn.commit()
    conn.close()   # 👈 ab error nahi aayega

# 👇 YAHAN ADD KARO
import os

def load_products():
    conn = get_db()
    cursor = conn.cursor()

    base_path = "static/images"

    for category in os.listdir(base_path):
        category_path = os.path.join(base_path, category)

        if os.path.isdir(category_path):
            for img in os.listdir(category_path):
                image_path = f"/static/images/{category}/{img}"

                name = category.replace("_", " ").title()
                price = 500 + len(img) * 10

                cursor.execute(
                    "INSERT INTO products (name, price, image) VALUES (?, ?, ?)",
                    (name, price, image_path)
                )

    conn.commit()
    conn.close()

# ---------- HOME ----------
@app.route('/')
def home():
    conn = get_db()
    products = conn.execute("SELECT * FROM products").fetchall()
    conn.close()
    return render_template("index.html", products=products)

# ---------- SIGNUP ----------
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        conn = get_db()
        try:
            conn.execute("INSERT INTO users (name,email,password) VALUES (?,?,?)",
                         (name, email, password))
            conn.commit()
            return redirect('/login')
        except:
            return "Email already exists"
        finally:
            conn.close()

    return render_template("signup.html")

# ---------- LOGIN ----------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email=? AND password=?",
                            (email, password)).fetchone()
        conn.close()

        if user:
            session['user_id'] = user['id']
            return redirect('/')
        else:
            return "Invalid Credentials"

    return render_template("login.html")

# ---------- LOGOUT ----------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# ---------- ADD PRODUCT (ADMIN BASIC) ----------
@app.route('/add_product', methods=['GET', 'POST'])
def add_product():
    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        image = request.form['image']

        conn = get_db()
        conn.execute("INSERT INTO products (name,price,image) VALUES (?,?,?)",
                     (name, price, image))
        conn.commit()
        conn.close()

        return redirect('/')

    return render_template("add_product.html")

# ---------- ADD TO CART ----------
@app.route('/add_to_cart/<int:id>')
def add_to_cart(id):
    if 'cart' not in session:
        session['cart'] = []

    session['cart'].append(id)
    session.modified = True

    return redirect('/')

# ---------- CART PAGE ----------
@app.route('/cart')
def cart():
    if 'cart' not in session:
        return render_template("cart.html", items=[], total=0)

    conn = get_db()
    items = []
    total = 0

    for pid in session['cart']:
        product = conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
        if product:
            items.append(product)
            total += product['price']

    conn.close()
    return render_template("cart.html", items=items, total=total)

# ---------- REMOVE FROM CART ----------
@app.route('/remove/<int:id>')
def remove(id):
    if 'cart' in session:
        session['cart'].remove(id)
        session.modified = True
    return redirect('/cart')

# ---------- CHECKOUT ----------
@app.route('/checkout')
def checkout():
    if 'user_id' not in session:
        return redirect('/login')

    if 'cart' not in session:
        return redirect('/')

    conn = get_db()
    total = 0

    for pid in session['cart']:
        product = conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
        if product:
            total += product['price']

    conn.execute("INSERT INTO orders (user_id,total) VALUES (?,?)",
                 (session['user_id'], total))
    conn.commit()
    conn.close()

    session.pop('cart', None)

    return "Order Placed Successfully 🎉"

# ---------- RUN ----------
if __name__ == '__main__':
    init_db()
    load_products()   # 👈 YAHAN ADD KARNA HAI
    app.run(debug=True)
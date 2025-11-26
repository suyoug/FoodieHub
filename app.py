from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "zomato_clone_secret"

# ---------------- DATABASE SETUP ----------------
def init_db():
    with sqlite3.connect("foodiehub.db") as conn:
        cur = conn.cursor()
        # Users Table
        cur.execute('''CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE NOT NULL,
                        password TEXT NOT NULL,
                        is_admin INTEGER DEFAULT 0
                    )''')
        # Menu Table
        cur.execute('''CREATE TABLE IF NOT EXISTS menu (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        price REAL NOT NULL,
                        image TEXT
                    )''')
        # Cart Table
        cur.execute('''CREATE TABLE IF NOT EXISTS cart (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        item_id INTEGER,
                        FOREIGN KEY(user_id) REFERENCES users(id),
                        FOREIGN KEY(item_id) REFERENCES menu(id)
                    )''')
        conn.commit()


# ---------------- HOME ----------------
@app.route('/')
def home():
    return render_template('index.html')


# ---------------- AUTH ROUTES ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        with sqlite3.connect("foodiehub.db") as conn:
            cur = conn.cursor()
            try:
                cur.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
                conn.commit()
                flash("Registration successful! Please login.", "success")
                return redirect(url_for('login'))
            except:
                flash("Username already exists!", "danger")
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        with sqlite3.connect("foodiehub.db") as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
            user = cur.fetchone()
            if user:
                session['user_id'] = user[0]
                session['username'] = user[1]
                session['is_admin'] = user[3]
                flash("Login successful!", "success")
                if user[3] == 1:
                    return redirect(url_for('admin_dashboard'))
                return redirect(url_for('menu'))
            else:
                flash("Invalid credentials!", "danger")
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for('home'))


# ---------------- USER ROUTES ----------------
@app.route('/menu')
def menu():
    with sqlite3.connect("foodiehub.db") as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM menu")
        items = cur.fetchall()
    return render_template('menu.html', items=items)


@app.route('/add_to_cart/<int:item_id>')
def add_to_cart(item_id):
    if 'user_id' not in session:
        flash("Please login to add items to cart.", "warning")
        return redirect(url_for('login'))
    with sqlite3.connect("foodiehub.db") as conn:
        cur = conn.cursor()
        cur.execute("INSERT INTO cart (user_id, item_id) VALUES (?, ?)", (session['user_id'], item_id))
        conn.commit()
    flash("Item added to cart!", "success")
    return redirect(url_for('menu'))


@app.route('/cart')
def cart():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    with sqlite3.connect("foodiehub.db") as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT menu.name, menu.price FROM cart 
            JOIN menu ON cart.item_id = menu.id 
            WHERE cart.user_id=?
        """, (session['user_id'],))
        items = cur.fetchall()
    total = sum([item[1] for item in items])
    return render_template('cart.html', items=items, total=total)


# ---------------- ADMIN ROUTES ----------------
@app.route('/admin')
def admin_dashboard():
    if not session.get('is_admin'):
        return redirect(url_for('login'))
    with sqlite3.connect("foodiehub.db") as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM menu")
        items = cur.fetchall()
    return render_template('admin_dashboard.html', items=items)


@app.route('/admin/add_item', methods=['GET', 'POST'])
def add_item():
    if not session.get('is_admin'):
        return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        image = request.form['image']
        with sqlite3.connect("foodiehub.db") as conn:
            cur = conn.cursor()
            cur.execute("INSERT INTO menu (name, price, image) VALUES (?, ?, ?)", (name, price, image))
            conn.commit()
        flash("Item added successfully!", "success")
        return redirect(url_for('admin_dashboard'))
    return render_template('add_item.html')


@app.route('/admin/delete_item/<int:item_id>')
def delete_item(item_id):
    if not session.get('is_admin'):
        return redirect(url_for('login'))
    with sqlite3.connect("foodiehub.db") as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM menu WHERE id=?", (item_id,))
        conn.commit()
    flash("Item deleted successfully!", "danger")
    return redirect(url_for('admin_dashboard'))


# ---------------- PLACE ORDER FIXED ----------------
@app.route('/place_order', methods=['POST'])
def place_order():
    if 'user_id' not in session:
        flash("Please login to place an order.", "warning")
        return redirect(url_for('login'))

    user_id = session['user_id']
    with sqlite3.connect("foodiehub.db") as conn:
        cur = conn.cursor()
        # Delete all items from user's cart after placing order
        cur.execute("DELETE FROM cart WHERE user_id=?", (user_id,))
        conn.commit()

    flash("Order placed successfully! 🎉", "success")
    return redirect(url_for('order_success'))


@app.route('/order_success')
def order_success():
    return render_template('order_success.html')


# ---------------- RUN APP ----------------
if __name__ == "__main__":
    if not os.path.exists("foodiehub.db"):
        init_db()
    app.run(debug=True)

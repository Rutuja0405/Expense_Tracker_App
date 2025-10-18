from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime
from functools import wraps
import requests

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-in-production'

# Database initialization
def init_db():
    conn = sqlite3.connect('finance.db')
    c = conn.cursor()
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Transactions table
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        type TEXT NOT NULL,
        category TEXT NOT NULL,
        amount REAL NOT NULL,
        date DATE NOT NULL,
        note TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )''')
    
    conn.commit()
    conn.close()

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Helper function to get database connection
def get_db():
    conn = sqlite3.connect('finance.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
     # show intro page to unauthenticated visitors
    #return redirect(url_for('login'))
    return render_template('intro.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        hashed_password = generate_password_hash(password)
        
        conn = get_db()
        try:
            conn.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
                        (username, email, hashed_password))
            conn.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username or email already exists.', 'error')
        finally:
            conn.close()
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f'Welcome back, {user["username"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db()
    user_id = session['user_id']
    
    # Get summary statistics
    income = conn.execute('SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE user_id = ? AND type = "income"', 
                         (user_id,)).fetchone()['total']
    expenses = conn.execute('SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE user_id = ? AND type = "expense"', 
                           (user_id,)).fetchone()['total']
    
    # Get recent transactions
    recent = conn.execute('SELECT * FROM transactions WHERE user_id = ? ORDER BY date DESC LIMIT 5', 
                         (user_id,)).fetchall()
    
    conn.close()
    
    balance = income - expenses
    
    return render_template('dashboard.html', 
                         income=income, 
                         expenses=expenses, 
                         balance=balance,
                         recent_transactions=recent)

@app.route('/add_transaction', methods=['GET', 'POST'])
@login_required
def add_transaction():
    if request.method == 'POST':
        user_id = session['user_id']
        trans_type = request.form['type']
        category = request.form['category']
        amount = float(request.form['amount'])
        date = request.form['date']
        note = request.form.get('note', '')
        
        conn = get_db()
        conn.execute('INSERT INTO transactions (user_id, type, category, amount, date, note) VALUES (?, ?, ?, ?, ?, ?)',
                    (user_id, trans_type, category, amount, date, note))
        conn.commit()
        conn.close()
        
        flash('Transaction added successfully!', 'success')
        return redirect(url_for('view_transactions'))
    
    return render_template('add_transaction.html')

@app.route('/view_transactions')
@login_required
def view_transactions():
    user_id = session['user_id']
    
    # Get filter parameters
    trans_type = request.args.get('type', '')
    category = request.args.get('category', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    # Build query
    query = 'SELECT * FROM transactions WHERE user_id = ?'
    params = [user_id]
    
    if trans_type:
        query += ' AND type = ?'
        params.append(trans_type)
    
    if category:
        query += ' AND category = ?'
        params.append(category)
    
    if start_date:
        query += ' AND date >= ?'
        params.append(start_date)
    
    if end_date:
        query += ' AND date <= ?'
        params.append(end_date)
    
    query += ' ORDER BY date DESC'
    
    conn = get_db()
    transactions = conn.execute(query, params).fetchall()
    
    # Get unique categories for filter
    categories = conn.execute('SELECT DISTINCT category FROM transactions WHERE user_id = ?', 
                            (user_id,)).fetchall()
    conn.close()
    
    return render_template('view_transactions.html', 
                         transactions=transactions,
                         categories=categories)

@app.route('/edit_transaction/<int:trans_id>', methods=['GET', 'POST'])
@login_required
def edit_transaction(trans_id):
    conn = get_db()
    user_id = session['user_id']
    
    if request.method == 'POST':
        trans_type = request.form['type']
        category = request.form['category']
        amount = float(request.form['amount'])
        date = request.form['date']
        note = request.form.get('note', '')
        
        conn.execute('UPDATE transactions SET type=?, category=?, amount=?, date=?, note=? WHERE id=? AND user_id=?',
                    (trans_type, category, amount, date, note, trans_id, user_id))
        conn.commit()
        conn.close()
        
        flash('Transaction updated successfully!', 'success')
        return redirect(url_for('view_transactions'))
    
    transaction = conn.execute('SELECT * FROM transactions WHERE id = ? AND user_id = ?', 
                              (trans_id, user_id)).fetchone()
    conn.close()
    
    if not transaction:
        flash('Transaction not found.', 'error')
        return redirect(url_for('view_transactions'))
    
    return render_template('edit_transaction.html', transaction=transaction)

@app.route('/delete_transaction/<int:trans_id>')
@login_required
def delete_transaction(trans_id):
    conn = get_db()
    conn.execute('DELETE FROM transactions WHERE id = ? AND user_id = ?', 
                (trans_id, session['user_id']))
    conn.commit()
    conn.close()
    
    flash('Transaction deleted successfully!', 'success')
    return redirect(url_for('view_transactions'))

# API endpoint for chart data
@app.route('/api/chart_data')
@login_required
def chart_data():
    user_id = session['user_id']
    conn = get_db()
    
    # Expense by category
    category_data = conn.execute('''
        SELECT category, SUM(amount) as total 
        FROM transactions 
        WHERE user_id = ? AND type = "expense"
        GROUP BY category
    ''', (user_id,)).fetchall()
    
    # Monthly trends (last 6 months)
    monthly_data = conn.execute('''
        SELECT strftime('%Y-%m', date) as month, 
               SUM(CASE WHEN type = "income" THEN amount ELSE 0 END) as income,
               SUM(CASE WHEN type = "expense" THEN amount ELSE 0 END) as expense
        FROM transactions 
        WHERE user_id = ?
        GROUP BY month
        ORDER BY month DESC
        LIMIT 6
    ''', (user_id,)).fetchall()
    
    conn.close()
    
    return jsonify({
        'categories': [dict(row) for row in category_data],
        'monthly': [dict(row) for row in monthly_data]
    })

@app.route('/convert_currency')
@login_required
def convert_currency():
    # Get current balance
    conn = get_db()
    user_id = session['user_id']
    
    income = conn.execute('SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE user_id = ? AND type = "income"', 
                         (user_id,)).fetchone()['total']
    expenses = conn.execute('SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE user_id = ? AND type = "expense"', 
                           (user_id,)).fetchone()['total']
    conn.close()
    
    balance = income - expenses
    
    # Get conversion if currency specified
    converted = None
    to_currency = request.args.get('currency')
    
    if to_currency:
        try:
            # Using exchangerate-api.com (free tier)
            response = requests.get(f'https://api.exchangerate-api.com/v4/latest/INR')
            rates = response.json()['rates']
            
            if to_currency in rates:
                converted = balance * rates[to_currency]
        except:
            flash('Currency conversion failed. Please try again.', 'error')
    
    return render_template('convert_currency.html', 
                         balance=balance, 
                         converted=converted,
                         currency=to_currency)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
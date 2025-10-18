"""
Database utility functions for the Personal Finance Tracker
This file contains helper functions for common database operations

Usage:
    from utils.database import get_user_by_username, add_transaction
    
Author: Your Name
Date: 2025
"""

import sqlite3
from typing import List, Dict, Optional, Tuple
import os

# Database configuration
DB_NAME = 'finance.db'
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), DB_NAME)

def get_connection():
    """
    Create and return a database connection with row factory
    
    Returns:
        sqlite3.Connection: Database connection object
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def execute_query(query: str, params: tuple = ()) -> List[Dict]:
    """
    Execute a SELECT query and return results as list of dictionaries
    
    Args:
        query (str): SQL query string
        params (tuple): Query parameters tuple
        
    Returns:
        List[Dict]: List of dictionaries containing query results
        
    Example:
        results = execute_query("SELECT * FROM users WHERE id = ?", (1,))
    """
    conn = get_connection()
    try:
        cursor = conn.execute(query, params)
        results = [dict(row) for row in cursor.fetchall()]
        return results
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return []
    finally:
        conn.close()

def execute_update(query: str, params: tuple = ()) -> int:
    """
    Execute an INSERT, UPDATE, or DELETE query
    
    Args:
        query (str): SQL query string
        params (tuple): Query parameters tuple
        
    Returns:
        int: Number of affected rows, or -1 on error
        
    Example:
        rows = execute_update("DELETE FROM transactions WHERE id = ?", (5,))
    """
    conn = get_connection()
    try:
        cursor = conn.execute(query, params)
        conn.commit()
        affected_rows = cursor.rowcount
        return affected_rows
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        conn.rollback()
        return -1
    finally:
        conn.close()

# ==================== USER FUNCTIONS ====================

def get_user_by_username(username: str) -> Optional[Dict]:
    """
    Get user by username
    
    Args:
        username (str): Username to search for
        
    Returns:
        Optional[Dict]: User dictionary or None if not found
    """
    query = "SELECT * FROM users WHERE username = ?"
    results = execute_query(query, (username,))
    return results[0] if results else None

def get_user_by_id(user_id: int) -> Optional[Dict]:
    """
    Get user by ID
    
    Args:
        user_id (int): User ID to search for
        
    Returns:
        Optional[Dict]: User dictionary or None if not found
    """
    query = "SELECT * FROM users WHERE id = ?"
    results = execute_query(query, (user_id,))
    return results[0] if results else None

def get_user_by_email(email: str) -> Optional[Dict]:
    """
    Get user by email
    
    Args:
        email (str): Email to search for
        
    Returns:
        Optional[Dict]: User dictionary or None if not found
    """
    query = "SELECT * FROM users WHERE email = ?"
    results = execute_query(query, (email,))
    return results[0] if results else None

def create_user(username: str, email: str, password_hash: str) -> Optional[int]:
    """
    Create a new user
    
    Args:
        username (str): Username
        email (str): Email address
        password_hash (str): Hashed password
        
    Returns:
        Optional[int]: User ID if successful, None otherwise
    """
    query = "INSERT INTO users (username, email, password) VALUES (?, ?, ?)"
    conn = get_connection()
    try:
        cursor = conn.execute(query, (username, email, password_hash))
        conn.commit()
        user_id = cursor.lastrowid
        return user_id
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

# ==================== TRANSACTION FUNCTIONS ====================

def get_user_transactions(user_id: int, trans_type: str = None, 
                         category: str = None, start_date: str = None, 
                         end_date: str = None, limit: int = None) -> List[Dict]:
    """
    Get transactions for a user with optional filters
    
    Args:
        user_id (int): User ID
        trans_type (str, optional): Filter by 'income' or 'expense'
        category (str, optional): Filter by category
        start_date (str, optional): Filter by start date (YYYY-MM-DD)
        end_date (str, optional): Filter by end date (YYYY-MM-DD)
        limit (int, optional): Limit number of results
        
    Returns:
        List[Dict]: List of transaction dictionaries
        
    Example:
        transactions = get_user_transactions(1, trans_type='expense', category='Food')
    """
    query = "SELECT * FROM transactions WHERE user_id = ?"
    params = [user_id]
    
    if trans_type:
        query += " AND type = ?"
        params.append(trans_type)
    
    if category:
        query += " AND category = ?"
        params.append(category)
    
    if start_date:
        query += " AND date >= ?"
        params.append(start_date)
    
    if end_date:
        query += " AND date <= ?"
        params.append(end_date)
    
    query += " ORDER BY date DESC, id DESC"
    
    if limit:
        query += f" LIMIT {limit}"
    
    return execute_query(query, tuple(params))

def get_transaction_by_id(trans_id: int, user_id: int) -> Optional[Dict]:
    """
    Get a specific transaction for a user
    
    Args:
        trans_id (int): Transaction ID
        user_id (int): User ID (for security)
        
    Returns:
        Optional[Dict]: Transaction dictionary or None if not found
    """
    query = "SELECT * FROM transactions WHERE id = ? AND user_id = ?"
    results = execute_query(query, (trans_id, user_id))
    return results[0] if results else None

def add_transaction(user_id: int, trans_type: str, category: str, 
                   amount: float, date: str, note: str = "") -> Optional[int]:
    """
    Add a new transaction
    
    Args:
        user_id (int): User ID
        trans_type (str): 'income' or 'expense'
        category (str): Transaction category
        amount (float): Transaction amount
        date (str): Transaction date (YYYY-MM-DD)
        note (str, optional): Additional notes
        
    Returns:
        Optional[int]: Transaction ID if successful, None otherwise
        
    Example:
        trans_id = add_transaction(1, 'expense', 'Food', 50.00, '2025-01-15', 'Lunch')
    """
    query = """
        INSERT INTO transactions (user_id, type, category, amount, date, note) 
        VALUES (?, ?, ?, ?, ?, ?)
    """
    conn = get_connection()
    try:
        cursor = conn.execute(query, (user_id, trans_type, category, amount, date, note))
        conn.commit()
        trans_id = cursor.lastrowid
        return trans_id
    except sqlite3.Error as e:
        print(f"Error adding transaction: {e}")
        return None
    finally:
        conn.close()

def update_transaction(trans_id: int, user_id: int, trans_type: str, 
                      category: str, amount: float, date: str, note: str = "") -> bool:
    """
    Update an existing transaction
    
    Args:
        trans_id (int): Transaction ID
        user_id (int): User ID (for security)
        trans_type (str): 'income' or 'expense'
        category (str): Transaction category
        amount (float): Transaction amount
        date (str): Transaction date (YYYY-MM-DD)
        note (str, optional): Additional notes
        
    Returns:
        bool: True if successful, False otherwise
    """
    query = """
        UPDATE transactions 
        SET type = ?, category = ?, amount = ?, date = ?, note = ? 
        WHERE id = ? AND user_id = ?
    """
    affected = execute_update(query, (trans_type, category, amount, date, note, trans_id, user_id))
    return affected > 0

def delete_transaction(trans_id: int, user_id: int) -> bool:
    """
    Delete a transaction
    
    Args:
        trans_id (int): Transaction ID
        user_id (int): User ID (for security)
        
    Returns:
        bool: True if successful, False otherwise
    """
    query = "DELETE FROM transactions WHERE id = ? AND user_id = ?"
    affected = execute_update(query, (trans_id, user_id))
    return affected > 0

# ==================== SUMMARY & ANALYTICS FUNCTIONS ====================

def get_user_summary(user_id: int, start_date: str = None, end_date: str = None) -> Dict:
    """
    Get financial summary for a user
    
    Args:
        user_id (int): User ID
        start_date (str, optional): Start date for filtering (YYYY-MM-DD)
        end_date (str, optional): End date for filtering (YYYY-MM-DD)
        
    Returns:
        Dict: Dictionary with total_income, total_expenses, and balance
        
    Example:
        summary = get_user_summary(1)
        print(f"Balance: {summary['balance']}")
    """
    query_base = "SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE user_id = ?"
    params_income = [user_id]
    params_expense = [user_id]
    
    date_filter = ""
    if start_date:
        date_filter += " AND date >= ?"
        params_income.append(start_date)
        params_expense.append(start_date)
    if end_date:
        date_filter += " AND date <= ?"
        params_income.append(end_date)
        params_expense.append(end_date)
    
    query_income = query_base + ' AND type = "income"' + date_filter
    query_expense = query_base + ' AND type = "expense"' + date_filter
    
    income_result = execute_query(query_income, tuple(params_income))
    expense_result = execute_query(query_expense, tuple(params_expense))
    
    total_income = income_result[0]['total'] if income_result else 0
    total_expenses = expense_result[0]['total'] if expense_result else 0
    
    return {
        'total_income': total_income,
        'total_expenses': total_expenses,
        'balance': total_income - total_expenses
    }

def get_category_breakdown(user_id: int, trans_type: str = 'expense') -> List[Dict]:
    """
    Get spending/income breakdown by category
    
    Args:
        user_id (int): User ID
        trans_type (str): 'income' or 'expense'
        
    Returns:
        List[Dict]: List of dictionaries with category and total amount
        
    Example:
        expenses = get_category_breakdown(1, 'expense')
        for item in expenses:
            print(f"{item['category']}: ${item['total']}")
    """
    query = """
        SELECT category, SUM(amount) as total 
        FROM transactions 
        WHERE user_id = ? AND type = ?
        GROUP BY category
        ORDER BY total DESC
    """
    return execute_query(query, (user_id, trans_type))

def get_monthly_summary(user_id: int, months: int = 6) -> List[Dict]:
    """
    Get monthly income and expense summary
    
    Args:
        user_id (int): User ID
        months (int): Number of months to retrieve (default: 6)
        
    Returns:
        List[Dict]: List of dictionaries with month, income, and expense totals
    """
    query = """
        SELECT 
            strftime('%Y-%m', date) as month,
            SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as income,
            SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as expense
        FROM transactions 
        WHERE user_id = ?
        GROUP BY month
        ORDER BY month DESC
        LIMIT ?
    """
    return execute_query(query, (user_id, months))

def get_unique_categories(user_id: int, trans_type: str = None) -> List[str]:
    """
    Get list of unique categories used by a user
    
    Args:
        user_id (int): User ID
        trans_type (str, optional): Filter by 'income' or 'expense'
        
    Returns:
        List[str]: List of category names
    """
    query = "SELECT DISTINCT category FROM transactions WHERE user_id = ?"
    params = [user_id]
    
    if trans_type:
        query += " AND type = ?"
        params.append(trans_type)
    
    query += " ORDER BY category"
    
    results = execute_query(query, tuple(params))
    return [row['category'] for row in results]

def get_transaction_count(user_id: int) -> int:
    """
    Get total number of transactions for a user
    
    Args:
        user_id (int): User ID
        
    Returns:
        int: Number of transactions
    """
    query = "SELECT COUNT(*) as count FROM transactions WHERE user_id = ?"
    results = execute_query(query, (user_id,))
    return results[0]['count'] if results else 0

# ==================== UTILITY FUNCTIONS ====================

def test_connection() -> bool:
    """
    Test database connection
    
    Returns:
        bool: True if connection successful, False otherwise
    """
    try:
        conn = get_connection()
        conn.execute("SELECT 1")
        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"Connection test failed: {e}")
        return False

def get_database_stats() -> Dict:
    """
    Get database statistics
    
    Returns:
        Dict: Dictionary with user count and transaction count
    """
    conn = get_connection()
    try:
        user_count = conn.execute("SELECT COUNT(*) as count FROM users").fetchone()['count']
        trans_count = conn.execute("SELECT COUNT(*) as count FROM transactions").fetchone()['count']
        
        return {
            'total_users': user_count,
            'total_transactions': trans_count,
            'database_path': DB_PATH
        }
    finally:
        conn.close()

# ==================== MAIN (FOR TESTING) ====================

if __name__ == '__main__':
    """Test database functions"""
    print("=" * 60)
    print("
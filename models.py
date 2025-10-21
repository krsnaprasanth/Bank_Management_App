
import mysql.connector
from db_config import DB_CONFIG
from datetime import datetime

def get_db_connection():
    """Establishes and returns a new database connection."""
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except mysql.connector.Error as err:
        print(f"Error connecting to database: {err}")
        # In a real application, you'd log this and potentially raise a custom exception
        return None

# --- Customer-related functions ---

def get_customer_by_email(email):
    """Retrieves a customer by their email."""
    connection = get_db_connection()
    if not connection: return None

    customer = None
    try:
        cursor = connection.cursor(dictionary=True) # Fetch rows as dictionaries
        cursor.execute("SELECT customer_id, customer_name FROM customers WHERE email = %s", (email,))
        customer = cursor.fetchone()
    except mysql.connector.Error as err:
        print(f"Error fetching customer by email: {err}")
    finally:
        if cursor: cursor.close()
        if connection: connection.close()
    return customer

def get_customer_by_id(customer_id):
    """Retrieves a customer by their ID."""
    connection = get_db_connection()
    if not connection: return None

    customer = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT customer_id, customer_name FROM customers WHERE customer_id = %s", (customer_id,))
        customer = cursor.fetchone()
    except mysql.connector.Error as err:
        print(f"Error fetching customer by ID: {err}")
    finally:
        if cursor: cursor.close()
        if connection: connection.close()
    return customer

# --- Account-related functions ---

def get_accounts_by_customer_id(customer_id):
    """Retrieves all accounts for a given customer."""
    connection = get_db_connection()
    if not connection: return []

    accounts = []
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM accounts WHERE customer_id = %s", (customer_id,))
        accounts = cursor.fetchall()
    except mysql.connector.Error as err:
        print(f"Error fetching accounts by customer ID: {err}")
    finally:
        if cursor: cursor.close()
        if connection: connection.close()
    return accounts

def get_account_by_id_and_customer_id(account_id, customer_id):
    """Retrieves an account, ensuring it belongs to the specified customer."""
    connection = get_db_connection()
    if not connection: return None

    account = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM accounts WHERE account_id = %s AND customer_id = %s", (account_id, customer_id),)
        account = cursor.fetchone()
    except mysql.connector.Error as err:
        print(f"Error fetching account by ID and customer ID: {err}")
    finally:
        if cursor: cursor.close()
        if connection: connection.close()
    return account

def get_account_by_id(account_id):
    """Retrieves an account by its ID (used for destination account in transfers, no customer check)."""
    connection = get_db_connection()
    if not connection: return None

    account = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM accounts WHERE account_id = %s", (account_id,))
        account = cursor.fetchone()
    except mysql.connector.Error as err:
        print(f"Error fetching account by ID: {err}")
    finally:
        if cursor: cursor.close()
        if connection: connection.close()
    return account

# --- Transaction-related functions ---

def get_transactions_by_account_id(account_id, limit=None):
    """Retrieves transactions for a given account, with an optional limit."""
    connection = get_db_connection()
    if not connection: return []

    transactions = []
    try:
        cursor = connection.cursor(dictionary=True)
        query = "SELECT * FROM transactions WHERE account_id = %s ORDER BY transaction_date DESC"
        args = [account_id]
        if limit:
            query += " LIMIT %s"
            args.append(limit)
        
        cursor.execute(query, tuple(args))
        transactions = cursor.fetchall()
    except mysql.connector.Error as err:
        print(f"Error fetching transactions by account ID: {err}")
    finally:
        if cursor: cursor.close()
        if connection: connection.close()
    return transactions

# --- Financial Operations (Deposit, Withdraw, Transfer) ---

def update_balance_and_record_transaction(account_id, amount, transaction_type, operation):
    """
    Performs a deposit or withdrawal, updating the account balance and recording the transaction
    within a single database transaction.
    'operation' can be '+' for deposit or '-' for withdrawal.
    Returns True on success, False on failure.
    """
    connection = get_db_connection()
    if not connection: return False

    try:
        cursor = connection.cursor()
        
        # Start transaction
        connection.start_transaction()

        # Update balance
        update_query = f"UPDATE accounts SET balance = balance {operation} %s WHERE account_id = %s"
        cursor.execute(update_query, (amount, account_id))

        # Record transaction
        transaction_query = "INSERT INTO transactions (account_id, amount, transaction_type, transaction_date) VALUES (%s, %s, %s, %s)"
        cursor.execute(transaction_query, (account_id, amount, transaction_type, datetime.now()))
        
        connection.commit() # Commit changes if both succeed
        return True
    except mysql.connector.Error as err:
        connection.rollback() # Rollback on any error
        print(f"Database error during {transaction_type}: {err}")
        return False
    finally:
        if cursor: cursor.close()
        if connection: connection.close()


def perform_transfer(from_account_id, to_account_id, amount):
    """
    Performs a transfer between two accounts, handling balance updates and
    transaction records for both accounts within a single database transaction.
    Returns True on success, False on failure.
    """
    connection = get_db_connection()
    if not connection: return False

    try:
        cursor = connection.cursor()
        
        # Start transaction
        connection.start_transaction()

        # 1. Deduct from source account
        cursor.execute("UPDATE accounts SET balance = balance - %s WHERE account_id = %s", (amount, from_account_id))

        # 2. Add to destination account
        cursor.execute("UPDATE accounts SET balance = balance + %s WHERE account_id = %s", (amount, to_account_id))

        # 3. Record transaction for source account (Transfer Out)
        cursor.execute(
            "INSERT INTO transactions (account_id, amount, transaction_type, transaction_date) VALUES (%s, %s, %s, %s)",
            (from_account_id, amount, 'Transfer Out', datetime.now())
        )

        # 4. Record transaction for destination account (Transfer In)
        cursor.execute(
            "INSERT INTO transactions (account_id, amount, transaction_type, transaction_date) VALUES (%s, %s, %s, %s)",
            (to_account_id, amount, 'Transfer In', datetime.now())
        )
        
        connection.commit() # Commit all changes if successful
        return True
    except mysql.connector.Error as err:
        connection.rollback() # Rollback all changes on any error
        print(f"Database error during transfer: {err}")
        return False
    finally:
        if cursor: cursor.close()
        if connection: connection.close()
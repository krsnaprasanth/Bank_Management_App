
from flask import Flask, render_template, request, redirect, url_for, flash, session
import functools
import models
from config import Config


app = Flask(__name__)
app.config.from_object(Config)

# No more Flask-MySQLdb initialization needed here.
# Each models function gets its own connection.

# --- Decorator for Login Required ---
def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if 'customer_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return view(**kwargs)
    return wrapped_view

# --- Routes ---

@app.route('/')
def index():
    if 'customer_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        
        customer = models.get_customer_by_email(email)
        
        if customer:
            session['customer_id'] = customer['customer_id']
            session['customer_name'] = customer['customer_name']
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('No account found with that email. Please check your email.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('customer_id', None)
    session.pop('customer_name', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    customer_id = session['customer_id']
    customer_name = session['customer_name']

    accounts = models.get_accounts_by_customer_id(customer_id)
    
    if accounts:
        for account in accounts:
            transactions = models.get_transactions_by_account_id(account['account_id'], limit=5)
            account['recent_transactions'] = transactions or [] # Ensure it's a list even if empty
    else:
        flash('You have no accounts linked to your profile. Please contact support.', 'info')
        accounts = [] 

    return render_template('dashboard.html', customer_name=customer_name, accounts=accounts)


@app.route('/account/<int:account_id>')
@login_required
def view_account(account_id):
    customer_id = session['customer_id']
    account = models.get_account_by_id_and_customer_id(account_id, customer_id)
    
    if not account:
        flash('Account not found or you do not have permission to view it.', 'danger')
        return redirect(url_for('dashboard'))

    transactions = models.get_transactions_by_account_id(account_id)

    return render_template('view_account.html', account=account, transactions=transactions)


@app.route('/deposit/<int:account_id>', methods=['GET', 'POST'])
@login_required
def deposit(account_id):
    customer_id = session['customer_id']
    account = models.get_account_by_id_and_customer_id(account_id, customer_id)
    
    if not account:
        flash('Account not found or you do not have permission.', 'danger')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
            if amount <= 0:
                flash('Deposit amount must be positive.', 'danger')
                return redirect(url_for('deposit', account_id=account_id))

            success = models.update_balance_and_record_transaction(account_id, amount, 'Deposit', '+')
            
            if success:
                flash(f'Successfully deposited {amount:.2f} into account {account_id}.', 'success')
                return redirect(url_for('view_account', account_id=account_id))
            else:
                flash('Deposit failed due to a database error.', 'danger')

        except ValueError:
            flash('Invalid amount. Please enter a number.', 'danger')
        except Exception as e:
            flash(f'An unexpected error occurred: {e}', 'danger')
    
    return render_template('deposit.html', account=account)


@app.route('/withdraw/<int:account_id>', methods=['GET', 'POST'])
@login_required
def withdraw(account_id):
    customer_id = session['customer_id']
    account = models.get_account_by_id_and_customer_id(account_id, customer_id)
    
    if not account:
        flash('Account not found or you do not have permission.', 'danger')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
            if amount <= 0:
                flash('Withdrawal amount must be positive.', 'danger')
                return redirect(url_for('withdraw', account_id=account_id))
            
            # Re-fetch account to get the most current balance before checking
            # (Important if multiple actions could happen concurrently, though simple for this demo)
            current_account = models.get_account_by_id_and_customer_id(account_id, customer_id)
            if not current_account or current_account['balance'] < amount:
                flash('Insufficient funds.', 'danger')
                return redirect(url_for('withdraw', account_id=account_id))

            success = models.update_balance_and_record_transaction(account_id, amount, 'Withdrawal', '-')
            
            if success:
                flash(f'Successfully withdrew {amount:.2f} from account {account_id}.', 'success')
                return redirect(url_for('view_account', account_id=account_id))
            else:
                flash('Withdrawal failed due to a database error.', 'danger')

        except ValueError:
            flash('Invalid amount. Please enter a number.', 'danger')
        except Exception as e:
            flash(f'An unexpected error occurred: {e}', 'danger')
    
    return render_template('withdraw.html', account=account)


@app.route('/transfer', methods=['GET', 'POST'])
@login_required
def transfer():
    customer_id = session['customer_id']
    user_accounts = models.get_accounts_by_customer_id(customer_id)

    if request.method == 'POST':
        from_account_id = request.form['from_account_id']
        to_account_id = request.form['to_account_id']
        
        try:
            amount = float(request.form['amount'])
            if amount <= 0:
                flash('Transfer amount must be positive.', 'danger')
                return redirect(url_for('transfer'))

            if int(from_account_id) == int(to_account_id):
                flash('Cannot transfer to the same account.', 'danger')
                return redirect(url_for('transfer'))

            # Get source account (must belong to the logged-in user)
            from_account = models.get_account_by_id_and_customer_id(from_account_id, customer_id)
            if not from_account:
                flash('Source account not found or does not belong to you.', 'danger')
                return redirect(url_for('transfer'))

            if from_account['balance'] < amount:
                flash('Insufficient funds in the source account.', 'danger')
                return redirect(url_for('transfer'))

            # Get destination account (can be any account in the system)
            to_account = models.get_account_by_id(to_account_id)
            if not to_account:
                flash('Destination account not found.', 'danger')
                return redirect(url_for('transfer'))

            success = models.perform_transfer(from_account_id, to_account_id, amount)
            
            if success:
                flash(f'Successfully transferred {amount:.2f} from account {from_account_id} to {to_account_id}.', 'success')
                return redirect(url_for('view_account', account_id=from_account_id))
            else:
                flash('Transfer failed due to a database error.', 'danger')

        except ValueError:
            flash('Invalid amount. Please enter a number.', 'danger')
        except Exception as e:
            flash(f'An unexpected error occurred: {e}', 'danger')

    return render_template('transfer.html', user_accounts=user_accounts)


if __name__ == '__main__':
    app.run(debug=True)
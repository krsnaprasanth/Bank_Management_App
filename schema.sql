CREATE DATABASE bank_management_db;
USE bank_management_db;

CREATE TABLE IF NOT EXISTS customers (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT,
    balance DECIMAL(10, 2) DEFAULT 0.00,
    account_type VARCHAR(50) NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    CHECK (balance >= 0)
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id INT AUTO_INCREMENT PRIMARY KEY,
    account_id INT,
    amount DECIMAL(10, 2) NOT NULL,
    transaction_type VARCHAR(50) NOT NULL,
    transaction_date DATETIME,
    FOREIGN KEY (account_id) REFERENCES accounts(account_id)
);

INSERT INTO customers VALUES
(1, 'David John', 'david@gmail.com'),
(2, 'Chithra Jayan', 'chitra@gmail.com'),
(3, 'George Titus', 'george@gmail.com'),
(4, 'Gayathri Ram', 'gayathri@gmail.com'),
(5, 'Manu Martin', 'manu@gmail.com');

INSERT INTO accounts VALUES
(101, 1, 1000.00, 'Savings'),
(102, 2, 500.00, 'Savings'),
(103, 3, 1500.00, 'Savings'),
(104, 4, 100.00, 'Savings'),
(105, 1, 800.00, 'Current'),
(106, 3, 1500.00, 'Salary'),
(107, 5, 400.00, 'Savings');
 
 INSERT INTO transactions VALUES
 (11, 106, 1500.00, 'Deposit', '2025-09-07 11:45:00'),
 (12, 102, 500.00, 'Deposit', '2025-07-09 10:00:00'),
 (13, 103, 250.00, 'Withdrawal', '2025-07-08 14:30:00'),
 (14, 107, 100.00, 'Withdrawal', '2025-07-07 09:15:00');
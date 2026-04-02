# SmartAlgo Database Schema Overview

This document outlines the tables used to manage users, sessions, broker accounts, and subscriptions in SmartAlgo.

---

## 1. users
Core identity for each SmartAlgo user.  
Stores non‑sensitive profile info.

| Column     | Type        | Notes                  |
|------------|-------------|------------------------|
| id         | UUID / INT  | Primary key            |
| username   | VARCHAR     | Unique login name      |
| email      | VARCHAR     | Unique                 |
| password   | VARCHAR     | Hashed password        |
| created_at | TIMESTAMP   | Registration time      |
| updated_at | TIMESTAMP   | Last profile update    |

---

## 2. auth_sessions
Tracks active sessions (JWT or DB row).  
Ties a user to a current login.

| Column     | Type        | Notes                  |
|------------|-------------|------------------------|
| id         | UUID / INT  | Primary key            |
| user_id    | FK → users  | Which user this session belongs to |
| token      | VARCHAR     | Session token / JWT    |
| expires_at | TIMESTAMP   | Expiry time            |
| created_at | TIMESTAMP   | Session start          |

---

## 3. broker_accounts
Stores broker credentials per user.  
A user can have multiple brokers.

| Column      | Type        | Notes                                |
|-------------|-------------|--------------------------------------|
| id          | UUID / INT  | Primary key                          |
| user_id     | FK → users  | Owner of this broker account         |
| broker_name | ENUM        | mock, shoonya, angel, zerodha        |
| credentials | JSON        | Broker specific creds (userid, api_key, etc.) |
| created_at  | TIMESTAMP   | When broker account was added        |
| updated_at  | TIMESTAMP   | Last update                          |

---

## 4. subscriptions
Tracks which symbols each user wants by default.  
Used when auto‑connecting brokers.

| Column            | Type        | Notes                                |
|-------------------|-------------|--------------------------------------|
| id                | UUID / INT  | Primary key                          |
| broker_account_id | FK → broker_accounts | Which broker this subscription belongs to |
| exchange          | VARCHAR     | e.g. NSE, BSE                        |
| token             | VARCHAR     | Symbol token                         |
| created_at        | TIMESTAMP   | Added time                           |

---

## 🔹 Workflow
1. User registers → entry in `users`.  
2. Login → `auth_sessions` row created.  
3. Broker credentials stored in `broker_accounts`.  
4. Default subscriptions tracked in `subscriptions`.  
5. On login, SmartAlgo auto‑connects broker using `auth_session.user_id` → `broker_accounts` → `subscriptions`.




-- 1. Users
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,   -- store hashed password
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 2. Auth Sessions
CREATE TABLE auth_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    token VARCHAR(512) UNIQUE NOT NULL,   -- JWT or session token
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 3. Broker Accounts
CREATE TABLE broker_accounts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    broker_name ENUM('mock','shoonya','angel','zerodha') NOT NULL,
    credentials JSON NOT NULL,   -- broker-specific creds (userid, api_key, etc.)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 4. Subscriptions
CREATE TABLE subscriptions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    broker_account_id INT NOT NULL,
    exchange VARCHAR(50) NOT NULL,   -- e.g. NSE, BSE
    token VARCHAR(100) NOT NULL,     -- symbol token
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (broker_account_id) REFERENCES broker_accounts(id) ON DELETE CASCADE
);
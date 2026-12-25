import sqlite3
import hashlib
import secrets
import json
import pandas as pd

from datetime import datetime

DB_NAME = "electricity_users.db"


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():
    return sqlite3.connect(DB_NAME)


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

def create_database():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT DEFAULT 'user'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS anomaly_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            created_at TEXT NOT NULL,
            total_readings INTEGER,
            anomaly_count INTEGER,
            anomaly_details TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            action TEXT NOT NULL,
            details TEXT,
            activity_time TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin_contacts (
            username TEXT PRIMARY KEY,
            email TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


# ==========================================
# PASSWORD SECURITY
# ==========================================

def hash_password(password, salt):

    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        100000
    ).hex()


# ==========================================
# USER REGISTRATION
# ==========================================

def register_user(username, password):

    username = username.strip()

    if len(username) < 3 or len(password) < 8:
        return False

    conn = get_connection()
    cursor = conn.cursor()

    salt = secrets.token_hex(16)

    password_hash = hash_password(password, salt)

    try:

        cursor.execute("""
            INSERT INTO users (
                username,
                password_hash,
                salt
            )
            VALUES (?, ?, ?)
        """, (username, password_hash, salt))

        conn.commit()

        return True

    except sqlite3.IntegrityError:

        return False

    finally:

        conn.close()


# ==========================================
# USER LOGIN
# ==========================================

def login_user(username, password):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT password_hash, salt, role
        FROM users
        WHERE username = ?
    """, (username.strip(),))

    user = cursor.fetchone()

    conn.close()

    if user:

        stored_hash, salt, role = user

        entered_hash = hash_password(password, salt)

        if secrets.compare_digest(
            stored_hash,
            entered_hash
        ):

            return True, role

    return False, None


# ==========================================
# ADMIN MANAGEMENT
# ==========================================

def get_all_users():

    conn = get_connection()

    users = pd.read_sql_query("""
        SELECT id, username, role
        FROM users
        ORDER BY id DESC
    """, conn)

    conn.close()

    return users


def make_admin(username):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE users
        SET role = 'admin'
        WHERE username = ?
    """, (username,))

    conn.commit()

    updated = cursor.rowcount > 0

    conn.close()

    return updated


# ==========================================
# ANOMALY HISTORY
# ==========================================

def save_anomaly_history(
    username,
    total_readings,
    anomaly_count,
    anomaly_records
):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO anomaly_history (
            username,
            created_at,
            total_readings,
            anomaly_count,
            anomaly_details
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        username,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        total_readings,
        anomaly_count,
        json.dumps(anomaly_records, default=str)
    ))

    conn.commit()
    conn.close()


def get_anomaly_history(username=None):

    conn = get_connection()

    if username is None:

        query = """
            SELECT id, username, created_at,
                   total_readings, anomaly_count
            FROM anomaly_history
            ORDER BY id DESC
        """

        history = pd.read_sql_query(query, conn)

    else:

        query = """
            SELECT id, username, created_at,
                   total_readings, anomaly_count
            FROM anomaly_history
            WHERE username = ?
            ORDER BY id DESC
        """

        history = pd.read_sql_query(
            query,
            conn,
            params=(username,)
        )

    conn.close()

    return history


def get_anomaly_details(history_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT anomaly_details
        FROM anomaly_history
        WHERE id = ?
    """, (history_id,))

    record = cursor.fetchone()

    conn.close()

    if record:
        return json.loads(record[0])

    return []


# ==========================================
# USER ACTIVITY LOGS
# ==========================================

def create_activity_table():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            action TEXT NOT NULL,
            details TEXT,
            activity_time TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def log_activity(username, action, details=""):

    if not username:
        return

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO activity_logs (
            username,
            action,
            details,
            activity_time
        )
        VALUES (?, ?, ?, ?)
    """, (
        username,
        action,
        details,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()


def get_activity_logs():

    conn = get_connection()

    logs = pd.read_sql_query("""
        SELECT
            id,
            username,
            action,
            details,
            activity_time
        FROM activity_logs
        ORDER BY id DESC
    """, conn)

    conn.close()

    return logs


# ==========================================
# INITIALIZE DATABASE
# ==========================================

create_database()
# ==========================================
# ADMIN EMAIL CONTACTS
# ==========================================
import re

def valid_email(email):
    return bool(re.fullmatch(r"[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]+", email))

def register_admin(email, password):
    email = email.strip().lower()
    if not valid_email(email) or len(password) < 8:
        return False
    salt = secrets.token_hex(16)
    conn = get_connection()
    try:
        with conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, salt, role) VALUES (?, ?, ?, 'admin')",
                (email, hash_password(password, salt), salt)
            )
            conn.execute("INSERT INTO admin_contacts (username, email) VALUES (?, ?)", (email, email))
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_admin_emails():
    conn = get_connection()
    try:
        return [row[0] for row in conn.execute("""
            SELECT DISTINCT c.email FROM admin_contacts c
            JOIN users u ON u.username = c.username
            WHERE u.role = 'admin'
        """).fetchall()]
    finally:
        conn.close()

def save_admin_email(username, email):
    email = email.strip().lower()
    if not valid_email(email):
        return False
    conn = get_connection()
    try:
        with conn:
            cur = conn.execute("""
                INSERT INTO admin_contacts (username, email)
                SELECT username, ? FROM users WHERE username = ? AND role = 'admin'
                ON CONFLICT(username) DO UPDATE SET email = excluded.email
            """, (email, username))
        return cur.rowcount > 0
    finally:
        conn.close()

def get_admin_email(username):
    conn = get_connection()
    try:
        row = conn.execute("SELECT email FROM admin_contacts WHERE username = ?", (username,)).fetchone()
        return row[0] if row else ""
    finally:
        conn.close()

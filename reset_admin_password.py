import sqlite3
import secrets
from getpass import getpass

from database import DB_NAME, hash_password

conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

# Display registered usernames
cursor.execute("SELECT username, role FROM users")
users = cursor.fetchall()

print("\nRegistered Accounts:")

for username, role in users:
    print(f"Username: {username} | Role: {role}")

username = input("\nEnter your admin username: ").strip()

cursor.execute(
    "SELECT role FROM users WHERE username = ?",
    (username,)
)

user = cursor.fetchone()

if user is None:
    print("Username not found!")

elif user[0] != "admin":
    print("This account is not an administrator.")

else:
    new_password = getpass("Enter your new password: ")
    confirm_password = getpass("Confirm your new password: ")

    if len(new_password) < 8:
        print("Password must contain at least 8 characters.")

    elif new_password != confirm_password:
        print("Passwords do not match.")

    else:
        salt = secrets.token_hex(16)
        password_hash = hash_password(new_password, salt)

        cursor.execute("""
            UPDATE users
            SET password_hash = ?, salt = ?
            WHERE username = ?
        """, (password_hash, salt, username))

        conn.commit()

        print("\nAdmin password reset successfully!")

conn.close()
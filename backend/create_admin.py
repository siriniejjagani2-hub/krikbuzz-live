from getpass import getpass
from database import init_db, get_db
from pwdlib import PasswordHash

init_db()

password_hasher = PasswordHash.recommended()

name = "Krikbuzz Admin"
email = "admin@example.com"
password = getpass("Enter admin password: ")

if len(password) < 8:
    print("Password must contain at least 8 characters.")
    raise SystemExit

conn = get_db()

try:
    existing = conn.execute(
        "SELECT id FROM users WHERE email = ?",
        (email,)
    ).fetchone()

    if existing:
        print("Account already exists.")
    else:
        hashed_password = password_hasher.hash(password)

        conn.execute(
            """
            INSERT INTO users
            (name, email, password_hash, role)
            VALUES (?, ?, ?, 'admin')
            """,
            (name, email, hashed_password)
        )

        conn.commit()
        print("Admin account created successfully!")

finally:
    conn.close()
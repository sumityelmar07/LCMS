"""
check_db.py - Quick diagnostic: print all records from leaving_certificates.
Run: python check_db.py
"""

import sqlite3
import database  # imports DB_PATH from the single source of truth

conn = sqlite3.connect(database.DB_PATH)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

print(f"Database file: {database.DB_PATH}\n")

# Verify the table exists
cursor.execute("""
    SELECT name FROM sqlite_master
    WHERE type='table' AND name='leaving_certificates'
""")
if not cursor.fetchone():
    print("Table 'leaving_certificates' does NOT exist.")
    print("Run the app once (python main.py) to create it.")
    conn.close()
    exit(1)

cursor.execute("SELECT * FROM leaving_certificates")
rows = cursor.fetchall()

if not rows:
    print("Table exists but contains no records yet.")
else:
    print(f"{len(rows)} record(s) found:\n")
    for row in rows:
        print(dict(row))

conn.close()

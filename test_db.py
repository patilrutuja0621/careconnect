from database.db import get_connection

print("Testing CareConnect database...")

conn = get_connection()

if conn:
    print("SUCCESS: Database connected!")
    conn.close()
else:
    print("FAILED: Database connection failed!")
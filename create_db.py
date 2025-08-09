import sqlite3

conn = sqlite3.connect('database.db')
cursor = conn.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    phone TEXT,
    receive_date TEXT,
    delivery_date TEXT,
    clothing_type TEXT,
    quantity INTEGER,
    status TEXT,
    amount TEXT,
    notes TEXT
)
''')

conn.commit()
conn.close()

print("تم إنشاء جدول customers بنجاح.")

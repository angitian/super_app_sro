import sqlite3
conn = sqlite3.connect('data/super_app.db')
cursor = conn.execute('SELECT name FROM sqlite_master WHERE type = "table"')
tables = [row[0] for row in cursor.fetchall()]
print('Tables in super_app.db:', tables)
if 'sources' in tables:
    cursor = conn.execute('SELECT id, filename FROM sources ORDER BY id')
    sources = cursor.fetchall()
    print('Sources:', sources)
conn.close()

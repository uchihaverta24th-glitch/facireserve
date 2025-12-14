import sqlite3
conn = sqlite3.connect(r'c:/Users/user/Projects/facireserve/mysite/db.sqlite3')
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
print('Tables:')
for name in cur.fetchall():
    print(name)
cur.execute("PRAGMA table_info('reservation_facility')")
print('\nFields in reservation_facility (if exists):')
for r in cur.fetchall():
    print(r)
conn.close()

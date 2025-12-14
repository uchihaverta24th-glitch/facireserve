import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mysite.settings')
django.setup()
from django.db import connection
with connection.cursor() as cur:
    try:
        cur.execute("SHOW COLUMNS FROM reservation_facility")
        cols = cur.fetchall()
        for r in cols:
            print(r)
    except Exception as e:
        print('Error:', e)

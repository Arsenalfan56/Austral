import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'erp_austral.settings')
django.setup()

from django.db import connection

try:
    with connection.cursor() as cursor:
        cursor.execute(
            "ALTER TABLE logistica_diagnosticopredictivo "
            "ADD COLUMN IF NOT EXISTS codigo_serial varchar(50);"
        )
        print("Pre-migrate: columna codigo_serial verificada/creada.")
except Exception as e:
    print("Pre-migrate omitido:", e)

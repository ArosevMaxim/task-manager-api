import psycopg2

try:
    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        user="postgres",
        password="secret",
        database="taskdb"
    )
    cur = conn.cursor()
    cur.execute("SELECT 1")
    print("Синхронный результат:", cur.fetchone())
    cur.close()
    conn.close()
except Exception as e:
    print("Ошибка синхронного подключения:", e)
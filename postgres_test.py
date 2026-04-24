import psycopg2

# Conexión al contenedor PostgreSQL
conn = psycopg2.connect(
    host="localhost",
    port=5432,
    dbname="postgres",
    user="postgres",
    password="postgres123"
)

cursor = conn.cursor()

# Crear tabla
cursor.execute("""
    CREATE TABLE IF NOT EXISTS productos (
        id SERIAL PRIMARY KEY,
        nombre TEXT NOT NULL,
        precio REAL NOT NULL
    )
""")
print("Tabla 'productos' creada.")

# Insertar una fila
cursor.execute(
    "INSERT INTO productos (nombre, precio) VALUES (%s, %s)",
    ("Laptop", 1500.00)
)
print("Fila insertada.")

conn.commit()

# Leer los datos
cursor.execute("SELECT * FROM productos")
rows = cursor.fetchall()
print("\nContenido de la tabla 'productos':")
for row in rows:
    print(f"  id={row[0]}, nombre={row[1]}, precio={row[2]}")

cursor.close()
conn.close()

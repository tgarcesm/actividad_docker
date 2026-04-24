# Actividad Docker — Sistemas Operativos 2026-1

**Tomas Garces Mejia**

**Samuel Lopez Gomez**

---

## Tabla de contenido

- [Punto 1 — Dockerizar la API de Actividad Servidores](#punto-1--dockerizar-la-api-de-actividad-servidores)
  - [Cambios al main.py](#cambios-al-mainpy)
  - [requirements.txt](#requirementstxt)
  - [Dockerfile](#dockerfile)
  - [Construcción y ejecución del contenedor](#construcción-y-ejecución-del-contenedor)
  - [Archivo .service para Docker](#archivo-service-para-docker)
- [Punto 2 — Docker Compose](#punto-2--docker-compose)
  - [¿Qué es Docker Compose?](#qué-es-docker-compose)
  - [¿Cuándo se usa?](#cuándo-se-usa)
  - [¿Cómo se arranca y se detiene?](#cómo-se-arranca-y-se-detiene)
  - [Implementación](#implementación)
- [Punto 3 — PostgreSQL con Docker y Python](#punto-3--postgresql-con-docker-y-python)
  - [Levantar el contenedor PostgreSQL](#levantar-el-contenedor-postgresql)
  - [Script de Python](#script-de-python)

---

## Punto 1 — Dockerizar la API de Actividad Servidores

### Cambios al main.py

Se eliminó la dependencia de **n8n** (import de `httpx` y la llamada al webhook) para que la API funcione de forma independiente dentro del contenedor, sin depender de servicios externos.

### requirements.txt

Archivo que lista las dependencias de Python necesarias para que la API funcione. Docker lo usa durante la construcción de la imagen para instalarlas con `pip`.

```
fastapi
uvicorn
pydantic
```

### Dockerfile

```dockerfile
# Imagen base oficial de Python 3.12
FROM python:3.12-slim

# Directorio de trabajo dentro del contenedor
WORKDIR /app

# Copiar e instalar dependencias primero (aprovecha el cache de Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el código fuente
COPY main.py .

# Puerto que expone la aplicación
EXPOSE 8000

# Comando de inicio
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Explicación de cada instrucción:**

| Instrucción | Descripción |
|---|---|
| `FROM python:3.12-slim` | Imagen base con Python 3.12. La variante `slim` es más liviana |
| `WORKDIR /app` | Define `/app` como directorio de trabajo dentro del contenedor |
| `COPY requirements.txt .` | Copia el archivo de dependencias al contenedor |
| `RUN pip install ...` | Instala las dependencias durante la construcción de la imagen |
| `COPY main.py .` | Copia el código fuente al contenedor |
| `EXPOSE 8000` | Documenta que la app escucha en el puerto 8000 |
| `CMD [...]` | Comando que se ejecuta al iniciar el contenedor |

### Construcción y ejecución del contenedor

**Construir la imagen:**
```bash
docker build -t actividad_docker:latest .
```

**Crear y ejecutar el contenedor:**
```bash
docker run -d --name actividad_docker -p 8000:8000 actividad_docker:latest
```

**Verificar que está corriendo:**
```bash
docker ps
```

**Probar los endpoints con CURL:**
```bash
# Health check
curl http://localhost:8000/

# GET items
curl http://localhost:8000/items

# POST items
curl -X POST http://localhost:8000/items \
  -H "Content-Type: application/json" \
  -d '[{"name": "Laptop", "price": 1500.00}]'
```

> El Swagger UI queda disponible en: `http://localhost:8000/docs`

### Evidencia — Swagger UI y CURL

![Swagger UI corriendo](img/docs%20corriendo%20api%20.png)

![Comandos CURL en terminal](img/Comando%20CURL%20en%20terminal.png)

### Archivo .service para Docker

En lugar de ejecutar `uvicorn` directamente como en la actividad anterior, el servicio ahora ejecuta el contenedor Docker.

**Ruta:** `/etc/systemd/system/actividad_docker.service`

```ini
[Unit]
Description=FastAPI Actividad Docker — Docker container
After=network.target

[Service]
User=tgarcesm
Group=tgarcesm
Restart=always
RestartSec=3
ExecStartPre=-/usr/bin/docker stop actividad_docker
ExecStartPre=-/usr/bin/docker rm actividad_docker
ExecStart=/usr/bin/docker run --name actividad_docker -p 8000:8000 actividad_docker:latest
ExecStop=/usr/bin/docker stop actividad_docker

[Install]
WantedBy=multi-user.target
```

**Explicación de las directivas nuevas:**

| Directiva | Descripción |
|---|---|
| `ExecStartPre=...stop` | Detiene el contenedor si ya existe (el `-` ignora el error si no existe) |
| `ExecStartPre=...rm` | Elimina el contenedor anterior para evitar conflictos de nombre |
| `ExecStart=docker run` | Levanta el contenedor en lugar de ejecutar uvicorn directamente |
| `ExecStop=docker stop` | Detiene el contenedor limpiamente cuando se para el servicio |

**Comandos para activar el servicio:**
```bash
sudo systemctl daemon-reload
sudo systemctl start actividad_docker
sudo systemctl enable actividad_docker
sudo systemctl status actividad_docker
```

### Evidencia — Servicio systemd activo

![Funcionamiento del archivo service](img/Funcionamiento%20de%20archivo%20service.png)

---

## Punto 2 — Docker Compose

### ¿Qué es Docker Compose?

Docker Compose es una herramienta que permite definir y ejecutar aplicaciones que usan **múltiples contenedores** desde un único archivo de configuración llamado `docker-compose.yml`. En lugar de ejecutar comandos `docker run` largos y separados para cada contenedor, Compose los describe todos juntos y los levanta con un solo comando.

Cada contenedor se define como un **servicio** dentro del archivo. Compose se encarga de crearlos, conectarlos en la misma red interna, gestionar volúmenes compartidos y arrancarlos en el orden correcto.

### ¿Cuándo se usa?

Se usa cuando una aplicación depende de más de un proceso o servicio, por ejemplo:

- Una API + su base de datos
- Una aplicación web + su backend + su base de datos
- Un sistema de monitoreo con múltiples componentes

Sin Compose habría que levantar cada contenedor manualmente, configurar manualmente la red entre ellos y recordar todos los flags de cada `docker run`. Compose automatiza todo eso.

### ¿Cómo se arranca y se detiene?

| Acción | Comando |
|---|---|
| Construir imágenes y levantar todos los servicios | `docker compose up --build` |
| Levantar en segundo plano (detached) | `docker compose up -d` |
| Ver logs de todos los servicios | `docker compose logs -f` |
| Detener todos los servicios | `docker compose down` |
| Detener y eliminar volúmenes | `docker compose down -v` |
| Ver el estado de los servicios | `docker compose ps` |
| Reiniciar un servicio específico | `docker compose restart api` |

### Implementación

Se desplegaron dos servicios:

- **api** — la API FastAPI construida desde el `Dockerfile` local
- **adminer** — interfaz web para inspeccionar bases de datos SQLite/PostgreSQL desde el navegador

**`docker-compose.yml`:**

```yaml
services:

  api:
    build: .
    container_name: actividad_docker
    ports:
      - "8000:8000"
    volumes:
      - db_data:/app
    restart: always

  adminer:
    image: adminer
    container_name: adminer
    ports:
      - "8080:8080"
    restart: always

volumes:
  db_data:
```

**Explicación del archivo:**

| Campo | Descripción |
|---|---|
| `build: .` | Construye la imagen desde el `Dockerfile` en el directorio actual |
| `image: adminer` | Descarga la imagen oficial de Adminer desde Docker Hub |
| `ports: "8000:8000"` | Mapea el puerto del host al puerto del contenedor (`host:contenedor`) |
| `volumes: db_data:/app` | Persiste el archivo `items.db` en un volumen para que no se pierda al reiniciar |
| `restart: always` | Reinicia el contenedor automáticamente si falla |

**Ejecutar:**
```bash
docker compose up --build
```

> La API queda en `http://localhost:8000/docs`
> Adminer queda en `http://localhost:8080`

### Evidencia — Docker Compose corriendo

![Docker Compose en terminal](img/Docker%20Compose%20en%20terminal.png)

![Swagger UI via Compose](img/Docs%20corriendo%20con%20docker%20compose.png)

![Adminer corriendo](img/Adminier%20corriendo.png)

---

## Punto 3 — PostgreSQL con Docker y Python

### Levantar el contenedor PostgreSQL

Se usa la imagen oficial de PostgreSQL disponible en Docker Hub.

```bash
docker run -d \
  --name postgres_db \
  -e POSTGRES_PASSWORD=postgres123 \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_DB=postgres \
  -p 5432:5432 \
  postgres
```

**Verificar que está corriendo:**
```bash
docker ps
```

### Script de Python

Se instala el driver de PostgreSQL para Python:

```bash
pip install psycopg2-binary
```

**`postgres_test.py`:**

```python
import psycopg2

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
```

**Ejecutar:**
```bash
python postgres_test.py
```

**Salida esperada:**
```
Tabla 'productos' creada.
Fila insertada.

Contenido de la tabla 'productos':
  id=1, nombre=Laptop, precio=1500.0
```

### Evidencia — Contenedor PostgreSQL y script Python

![Docker PS y script Python](img/Docker%20ps%20y%20script%20Postgres.png)

---

## Evidencia general — Imágenes en Docker Desktop

Durante el desarrollo de la actividad se descargaron y construyeron las siguientes imágenes:

| Imagen | Descripción |
|---|---|
| `actividad_docker` | Imagen construida manualmente con `docker build` en el Punto 1 |
| `actividad_docker-api` | Imagen construida por Docker Compose en el Punto 2 |
| `adminer` | Imagen oficial de Adminer usada en el Punto 2 |
| `postgres` | Imagen oficial de PostgreSQL usada en el Punto 3 |

![Imágenes en Docker Desktop](img/Imagenes%20en%20Docker%20Desktop.png)
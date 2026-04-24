from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
from datetime import datetime
import sqlite3

app = FastAPI()
DB_NAME = "items.db"

# Clases propias para cada endpoint (heredan de BaseModel)

class ItemCreate(BaseModel):
    name: str
    price: float

class ItemPostResponse(BaseModel):
    id: int
    name: str
    price: float
    created_at: str

class ItemGetResponse(BaseModel):
    id: int
    name: str
    price: float
    created_at: str

class ItemDeleteRequest(BaseModel):
    ids: List[int]

class ItemDeleteResponse(BaseModel):
    deleted_ids: List[int]


# Base de datos

def get_connection():
    return sqlite3.connect(DB_NAME)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

init_db()


# Endpoints

@app.get("/")
def root():
    return {"message": "API servidores funcionando con SQLite"}

@app.post("/items", response_model=List[ItemPostResponse])
def create_items(items: List[ItemCreate]):
    conn = get_connection()
    cursor = conn.cursor()
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    inserted_items = []
    for item in items:
        cursor.execute(
            "INSERT INTO items (name, price, created_at) VALUES (?, ?, ?)",
            (item.name, item.price, created_at)
        )
        item_id = cursor.lastrowid
        inserted_items.append(
            ItemPostResponse(
                id=item_id,
                name=item.name,
                price=item.price,
                created_at=created_at
            )
        )
    conn.commit()
    conn.close()
    return inserted_items

@app.get("/items", response_model=List[ItemGetResponse])
def get_items():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, price, created_at FROM items ORDER BY id")
    rows = cursor.fetchall()
    conn.close()
    return [
        ItemGetResponse(id=row[0], name=row[1], price=row[2], created_at=row[3])
        for row in rows
    ]

@app.delete("/items", response_model=ItemDeleteResponse)
def delete_items(request: ItemDeleteRequest):
    conn = get_connection()
    cursor = conn.cursor()
    deleted_ids = []
    for item_id in request.ids:
        cursor.execute("DELETE FROM items WHERE id = ?", (item_id,))
        if cursor.rowcount > 0:
            deleted_ids.append(item_id)
    conn.commit()
    conn.close()
    return ItemDeleteResponse(deleted_ids=deleted_ids)

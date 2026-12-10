from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import sqlite3
import os

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# --- Инициализация БД (Упрощенная версия) ---
def init_db():
    conn = sqlite3.connect('coffee.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS products
                 (id INTEGER PRIMARY KEY, name TEXT, price REAL, category TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS orders
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, status TEXT, total REAL)''')
    
    # Добавляем товары, если их нет
    c.execute('SELECT count(*) FROM products')
    if c.fetchone()[0] == 0:
        products = [
            (1, 'Эспрессо', 150.0, 'Напитки'),
            (2, 'Капучино', 220.0, 'Напитки'),
            (3, 'Круассан', 120.0, 'Еда')
        ]
        c.executemany('INSERT INTO products VALUES (?, ?, ?, ?)', products)
    conn.commit()
    conn.close()

init_db()

# --- Маршруты ---

@app.get("/", response_class=HTMLResponse)
async def read_menu(request: Request):
    conn = sqlite3.connect('coffee.db')
    c = conn.cursor()
    c.execute('SELECT * FROM products')
    items = c.fetchall()
    conn.close()
    return templates.TemplateResponse("index.html", {"request": request, "items": items})

@app.post("/order")
async def create_order(request: Request):
    form = await request.form()
    total = 0
    conn = sqlite3.connect('coffee.db')
    c = conn.cursor()
    
    # Считаем сумму (упрощенно, просто берем цены выбранных товаров)
    # В реальном проекте тут была бы корзина
    selected_items = form.getlist("item")
    for item_id in selected_items:
        c.execute("SELECT price FROM products WHERE id=?", (item_id,))
        price = c.fetchone()[0]
        total += price
    
    if total > 0:
        c.execute("INSERT INTO orders (status, total) VALUES ('Новый', ?)", (total,))
        conn.commit()
    
    conn.close()
    return HTMLResponse(f"<h2>Заказ принят! Сумма: {total} руб.</h2><a href='/'>Вернуться</a>")

@app.get("/admin", response_class=HTMLResponse)
async def admin_panel(request: Request):
    conn = sqlite3.connect('coffee.db')
    c = conn.cursor()
    c.execute('SELECT * FROM orders ORDER BY id DESC')
    orders = c.fetchall()
    conn.close()
    return templates.TemplateResponse("admin.html", {"request": request, "orders": orders})

@app.post("/admin/update/{order_id}")
async def update_status(order_id: int):
    conn = sqlite3.connect('coffee.db')
    c = conn.cursor()
    c.execute("SELECT status FROM orders WHERE id=?", (order_id,))
    current = c.fetchone()[0]
    new_status = "Готов" if current == "Новый" else "Выдан"
    c.execute("UPDATE orders SET status=? WHERE id=?", (new_status, order_id))
    conn.commit()
    conn.close()
    return HTMLResponse("<script>window.location.href='/admin';</script>")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

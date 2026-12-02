import aiosqlite
import os
from datetime import datetime
from typing import Optional, List, Dict, Any

# Если есть папка /data (Railway Volume) — сохраняем базу туда, чтобы данные не терялись
DB_PATH = "/data/clothing_bot.db" if os.path.exists("/data") else "clothing_bot.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                size TEXT NOT NULL,
                color TEXT NOT NULL,
                purchase_price REAL NOT NULL,
                sell_price REAL NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 0,
                photo_file_id TEXT,
                created_at TEXT NOT NULL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL,
                item_name TEXT NOT NULL,
                category TEXT NOT NULL,
                size TEXT NOT NULL,
                color TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                purchase_price REAL NOT NULL,
                sell_price REAL NOT NULL,
                profit REAL NOT NULL,
                sold_by INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (item_id) REFERENCES items (id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS balance (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                amount REAL NOT NULL DEFAULT 0
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sizes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        """)
        
        # Инициализируем баланс
        await db.execute("INSERT OR IGNORE INTO balance (id, amount) VALUES (1, 0)")
        
        # Начальные категории (только если таблица пустая)
        cursor = await db.execute("SELECT COUNT(*) FROM categories")
        if (await cursor.fetchone())[0] == 0:
            default_cats = [
                "Футболки спортивные", "Футболки премиум", "Майки",
                "Лонг", "Кепки", "Худи", "Носки"
            ]
            for cat in default_cats:
                await db.execute("INSERT OR IGNORE INTO categories (name) VALUES (?)", (cat,))
        
        # Начальные размеры
        cursor = await db.execute("SELECT COUNT(*) FROM sizes")
        if (await cursor.fetchone())[0] == 0:
            default_sizes = ["XS", "S", "M", "L", "XL", "2XL"]
            for size in default_sizes:
                await db.execute("INSERT OR IGNORE INTO sizes (name) VALUES (?)", (size,))
        
        await db.commit()


async def add_item(
    name: str,
    category: str,
    size: str,
    color: str,
    purchase_price: float,
    sell_price: float,
    quantity: int,
    photo_file_id: Optional[str] = None
) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            INSERT INTO items (name, category, size, color, purchase_price, sell_price, quantity, photo_file_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (name, category, size, color, purchase_price, sell_price, quantity, photo_file_id, datetime.now().isoformat())
        )
        await db.commit()
        return cursor.lastrowid


async def get_items_by_category(category: str) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM items WHERE category = ? AND quantity > 0 ORDER BY name, size, color",
            (category,)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_all_items() -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM items WHERE quantity > 0 ORDER BY category, name, size, color"
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_item(item_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM items WHERE id = ?", (item_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def sell_item(item_id: int, quantity: int, sold_by: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        
        # Получаем товар
        cursor = await db.execute("SELECT * FROM items WHERE id = ?", (item_id,))
        item = await cursor.fetchone()
        if not item:
            return None
        
        item = dict(item)
        if item["quantity"] < quantity:
            return None
        
        profit = (item["sell_price"] - item["purchase_price"]) * quantity
        total_sum = item["sell_price"] * quantity
        
        # Уменьшаем количество
        new_qty = item["quantity"] - quantity
        await db.execute(
            "UPDATE items SET quantity = ? WHERE id = ?",
            (new_qty, item_id)
        )
        
        # Записываем продажу
        await db.execute(
            """
            INSERT INTO sales (item_id, item_name, category, size, color, quantity, 
                             purchase_price, sell_price, profit, sold_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item_id, item["name"], item["category"], item["size"], item["color"],
                quantity, item["purchase_price"], item["sell_price"], profit,
                sold_by, datetime.now().isoformat()
            )
        )
        
        # Обновляем баланс
        await db.execute(
            "UPDATE balance SET amount = amount + ? WHERE id = 1",
            (total_sum,)
        )
        
        await db.commit()
        
        return {
            "item_name": item["name"],
            "quantity": quantity,
            "sell_price": item["sell_price"],
            "total": total_sum,
            "profit": profit,
            "remaining": new_qty
        }


async def get_balance() -> float:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT amount FROM balance WHERE id = 1")
        row = await cursor.fetchone()
        return row[0] if row else 0.0


async def get_stats() -> Dict[str, Any]:
    async with aiosqlite.connect(DB_PATH) as db:
        # Общая сумма продаж и прибыль
        cursor = await db.execute(
            "SELECT COALESCE(SUM(sell_price * quantity), 0), COALESCE(SUM(profit), 0), COALESCE(SUM(purchase_price * quantity), 0), COUNT(*) FROM sales"
        )
        total_sales, total_profit, sold_cost, sales_count = await cursor.fetchone()
        
        # Продажи за сегодня
        today = datetime.now().date().isoformat()
        cursor = await db.execute(
            """
            SELECT COALESCE(SUM(sell_price * quantity), 0), COALESCE(SUM(profit), 0), COUNT(*) 
            FROM sales 
            WHERE date(created_at) = ?
            """,
            (today,)
        )
        today_sales, today_profit, today_count = await cursor.fetchone()
        
        # Количество товаров на складе и их себестоимость
        cursor = await db.execute("SELECT COALESCE(SUM(quantity), 0), COALESCE(SUM(purchase_price * quantity), 0) FROM items")
        total_items, stock_cost = await cursor.fetchone()
        
        # Всего вложено в товар = себестоимость проданного + себестоимость остатков
        total_invested = sold_cost + stock_cost
        
        # Сколько ещё не отбито (себестоимость, которая ещё "висит" в товаре)
        remaining_to_cover = stock_cost
        
        balance = await get_balance()
        
        return {
            "balance": balance,
            "total_sales": total_sales,          # Выручка
            "total_profit": total_profit,        # Прибыль
            "sold_cost": sold_cost,              # Себестоимость проданного
            "stock_cost": stock_cost,            # Себестоимость остатков на складе
            "total_invested": total_invested,    # Всего вложено в закупки
            "remaining_to_cover": remaining_to_cover,  # Ещё не отбито
            "sales_count": sales_count,
            "today_sales": today_sales,
            "today_profit": today_profit,
            "today_count": today_count,
            "total_items": total_items,
        }


async def get_recent_sales(limit: int = 10) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM sales ORDER BY created_at DESC LIMIT ?",
            (limit,)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def update_quantity(item_id: int, new_quantity: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "UPDATE items SET quantity = ? WHERE id = ?",
            (new_quantity, item_id)
        )
        await db.commit()
        return cursor.rowcount > 0


async def delete_item(item_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("DELETE FROM items WHERE id = ?", (item_id,))
        await db.commit()
        return cursor.rowcount > 0


# ==================== КАТЕГОРИИ ====================

async def get_categories() -> List[str]:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT name FROM categories ORDER BY name")
        rows = await cursor.fetchall()
        return [row[0] for row in rows]


async def add_category(name: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute("INSERT INTO categories (name) VALUES (?)", (name.strip(),))
            await db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False


async def delete_category(name: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("DELETE FROM categories WHERE name = ?", (name,))
        await db.commit()
        return cursor.rowcount > 0


# ==================== РАЗМЕРЫ ====================

async def get_sizes() -> List[str]:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT name FROM sizes ORDER BY id")
        rows = await cursor.fetchall()
        return [row[0] for row in rows]


async def add_size(name: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute("INSERT INTO sizes (name) VALUES (?)", (name.strip().upper(),))
            await db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False


async def delete_size(name: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("DELETE FROM sizes WHERE name = ?", (name,))
        await db.commit()
        return cursor.rowcount > 0


async def update_item_field(item_id: int, field: str, value) -> bool:
    """Обновляет одно поле товара. field: name, category, size, color, purchase_price, sell_price, quantity"""
    allowed = {
        "name": "name",
        "category": "category",
        "size": "size",
        "color": "color",
        "purchase_price": "purchase_price",
        "sell_price": "sell_price",
        "quantity": "quantity",
    }
    if field not in allowed:
        return False
    column = allowed[field]
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            f"UPDATE items SET {column} = ? WHERE id = ?",
            (value, item_id)
        )
        await db.commit()
        return cursor.rowcount > 0


async def get_low_stock_items(threshold: int = 2) -> List[Dict[str, Any]]:
    """Товары, у которых остаток <= threshold"""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM items WHERE quantity <= ? AND quantity >= 0 ORDER BY quantity ASC, category, name",
            (threshold,)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_all_items_for_export() -> List[Dict[str, Any]]:
    """Все товары для выгрузки (включая нулевые остатки)"""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM items ORDER BY category, name, size, color"
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]

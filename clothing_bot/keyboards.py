from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu() -> ReplyKeyboardMarkup:
    kb = [
        [KeyboardButton(text="📦 Остатки"), KeyboardButton(text="💰 Продать")],
        [KeyboardButton(text="➕ Добавить товар"), KeyboardButton(text="🏦 Банк")],
        [KeyboardButton(text="📊 Статистика"), KeyboardButton(text="📜 История")],
        [KeyboardButton(text="⚠️ Низкие остатки"), KeyboardButton(text="📥 Excel")],
        [KeyboardButton(text="⚙️ Управление")],
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


def categories_kb(categories: list, prefix: str = "cat") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=cat, callback_data=f"{prefix}:{cat}")
    builder.adjust(1)
    return builder.as_markup()


def sizes_kb(sizes: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for size in sizes:
        builder.button(text=size, callback_data=f"size:{size}")
    builder.adjust(3)
    return builder.as_markup()


def manage_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📁 Категории", callback_data="manage:categories")
    builder.button(text="📏 Размеры", callback_data="manage:sizes")
    builder.button(text="✏️ Редактировать товар", callback_data="manage:edit")
    builder.button(text="🔢 Изменить остаток", callback_data="manage:quantity")
    builder.button(text="❌ Закрыть", callback_data="cancel")
    builder.adjust(1)
    return builder.as_markup()


def edit_item_fields_kb(item_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Название", callback_data=f"editfield:name:{item_id}")
    builder.button(text="Категория", callback_data=f"editfield:category:{item_id}")
    builder.button(text="Размер", callback_data=f"editfield:size:{item_id}")
    builder.button(text="Цвет", callback_data=f"editfield:color:{item_id}")
    builder.button(text="Закуп цена", callback_data=f"editfield:purchase:{item_id}")
    builder.button(text="Цена продажи", callback_data=f"editfield:sell:{item_id}")
    builder.button(text="Количество", callback_data=f"editfield:quantity:{item_id}")
    builder.button(text="✅ Готово", callback_data="cancel")
    builder.adjust(2)
    return builder.as_markup()


def list_with_delete_kb(items: list, prefix: str) -> InlineKeyboardMarkup:
    """Список элементов с кнопкой удаления"""
    builder = InlineKeyboardBuilder()
    for item in items:
        builder.button(text=f"❌ {item}", callback_data=f"{prefix}_del:{item}")
    builder.button(text="➕ Добавить", callback_data=f"{prefix}_add")
    builder.button(text="◀️ Назад", callback_data="manage:back")
    builder.adjust(1)
    return builder.as_markup()


def items_for_edit_kb(items: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for item in items:
        label = f"{item['name']} | {item['size']} | {item['color']} ({item['quantity']} шт)"
        builder.button(text=label, callback_data=f"editqty:{item['id']}")
    builder.button(text="❌ Отмена", callback_data="cancel")
    builder.adjust(1)
    return builder.as_markup()


def sell_item_kb(item_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🛒 Продать 1 шт", callback_data=f"sell:{item_id}:1")
    builder.button(text="❌ Отмена", callback_data="sell_cancel")
    builder.adjust(1)
    return builder.as_markup()


def quantity_kb(item_id: int, max_qty: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for i in range(1, min(6, max_qty + 1)):
        builder.button(text=str(i), callback_data=f"sell:{item_id}:{i}")
    if max_qty > 5:
        builder.button(text="Другое кол-во", callback_data=f"sell_custom:{item_id}")
    builder.button(text="❌ Отмена", callback_data="sell_cancel")
    builder.adjust(3)
    return builder.as_markup()


def cancel_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Отмена", callback_data="cancel")
    return builder.as_markup()

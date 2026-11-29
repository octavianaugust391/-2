from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import CATEGORIES, SIZES


def main_menu() -> ReplyKeyboardMarkup:
    kb = [
        [KeyboardButton(text="📦 Остатки"), KeyboardButton(text="💰 Продать")],
        [KeyboardButton(text="➕ Добавить товар"), KeyboardButton(text="🏦 Банк")],
        [KeyboardButton(text="📊 Статистика"), KeyboardButton(text="📜 История")],
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


def categories_kb(prefix: str = "cat") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in CATEGORIES:
        builder.button(text=cat, callback_data=f"{prefix}:{cat}")
    builder.adjust(1)
    return builder.as_markup()


def sizes_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for size in SIZES:
        builder.button(text=size, callback_data=f"size:{size}")
    builder.adjust(3)
    return builder.as_markup()


def confirm_kb(action: str, item_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Подтвердить", callback_data=f"{action}_yes:{item_id}")
    builder.button(text="❌ Отмена", callback_data=f"{action}_no")
    builder.adjust(2)
    return builder.as_markup()


def sell_item_kb(item_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🛒 Продать 1 шт", callback_data=f"sell:{item_id}:1")
    builder.button(text="❌ Отмена", callback_data="sell_cancel")
    builder.adjust(1)
    return builder.as_markup()


def quantity_kb(item_id: int, max_qty: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    # Кнопки количества от 1 до min(5, max_qty)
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

import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, ContentType
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode

from config import BOT_TOKEN, ALLOWED_USERS, CATEGORIES, SIZES
from database import (
    init_db, add_item, get_items_by_category, get_all_items,
    get_item, sell_item, get_balance, get_stats, get_recent_sales
)
from keyboards import (
    main_menu, categories_kb, sizes_kb, sell_item_kb,
    quantity_kb, cancel_kb
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())


# ==================== FSM СОСТОЯНИЯ ====================

class AddItem(StatesGroup):
    waiting_for_photo = State()
    waiting_for_name = State()
    waiting_for_category = State()
    waiting_for_size = State()
    waiting_for_color = State()
    waiting_for_purchase_price = State()
    waiting_for_sell_price = State()
    waiting_for_quantity = State()


class SellCustom(StatesGroup):
    waiting_for_quantity = State()


# ==================== ПРОВЕРКА ДОСТУПА ====================

def is_allowed(user_id: int) -> bool:
    return user_id in ALLOWED_USERS


async def check_access(message: Message) -> bool:
    if not is_allowed(message.from_user.id):
        await message.answer("⛔ У вас нет доступа к этому боту.")
        return False
    return True


# ==================== СТАРТ ====================

@dp.message(CommandStart())
async def cmd_start(message: Message):
    if not await check_access(message):
        return
    await message.answer(
        "👋 Привет! Это бот учёта одежды.\n\n"
        "Здесь ты можешь:\n"
        "• Смотреть остатки\n"
        "• Быстро продавать вещи\n"
        "• Добавлять новые товары\n"
        "• Видеть деньги и прибыль\n\n"
        "Выбери действие в меню 👇",
        reply_markup=main_menu()
    )


@dp.message(Command("menu"))
async def cmd_menu(message: Message):
    if not await check_access(message):
        return
    await message.answer("Главное меню:", reply_markup=main_menu())


# ==================== ОСТАТКИ ====================

@dp.message(F.text == "📦 Остатки")
async def show_stock(message: Message):
    if not await check_access(message):
        return
    await message.answer(
        "Выбери категорию:",
        reply_markup=categories_kb("stock")
    )


@dp.callback_query(F.data.startswith("stock:"))
async def show_category_stock(callback: CallbackQuery):
    if not is_allowed(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    category = callback.data.split(":", 1)[1]
    items = await get_items_by_category(category)

    if not items:
        await callback.message.answer(f"В категории «{category}» пока пусто.")
        await callback.answer()
        return

    await callback.message.answer(f"📦 <b>{category}</b> — остатки:", parse_mode=ParseMode.HTML)

    for item in items:
        text = (
            f"<b>{item['name']}</b>\n"
            f"Размер: {item['size']} | Цвет: {item['color']}\n"
            f"Остаток: <b>{item['quantity']} шт</b>\n"
            f"Закуп: {item['purchase_price']:.0f} ₽ | Продажа: {item['sell_price']:.0f} ₽\n"
            f"Прибыль с 1 шт: <b>{item['sell_price'] - item['purchase_price']:.0f} ₽</b>"
        )
        if item.get("photo_file_id"):
            await callback.message.answer_photo(
                photo=item["photo_file_id"],
                caption=text,
                parse_mode=ParseMode.HTML,
                reply_markup=sell_item_kb(item["id"])
            )
        else:
            await callback.message.answer(
                text,
                parse_mode=ParseMode.HTML,
                reply_markup=sell_item_kb(item["id"])
            )

    await callback.answer()


# ==================== ПРОДАЖА ====================

@dp.message(F.text == "💰 Продать")
async def sell_start(message: Message):
    if not await check_access(message):
        return
    await message.answer(
        "Выбери категорию для продажи:",
        reply_markup=categories_kb("sellcat")
    )


@dp.callback_query(F.data.startswith("sellcat:"))
async def sell_choose_category(callback: CallbackQuery):
    if not is_allowed(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    category = callback.data.split(":", 1)[1]
    items = await get_items_by_category(category)

    if not items:
        await callback.message.answer(f"В категории «{category}» нет товаров в наличии.")
        await callback.answer()
        return

    await callback.message.answer(f"🛒 Что продаём из «{category}»:")

    for item in items:
        text = (
            f"<b>{item['name']}</b>\n"
            f"{item['size']} / {item['color']}\n"
            f"Остаток: {item['quantity']} шт | Цена: {item['sell_price']:.0f} ₽"
        )
        if item.get("photo_file_id"):
            await callback.message.answer_photo(
                photo=item["photo_file_id"],
                caption=text,
                parse_mode=ParseMode.HTML,
                reply_markup=quantity_kb(item["id"], item["quantity"])
            )
        else:
            await callback.message.answer(
                text,
                parse_mode=ParseMode.HTML,
                reply_markup=quantity_kb(item["id"], item["quantity"])
            )

    await callback.answer()


@dp.callback_query(F.data.startswith("sell:"))
async def process_sell(callback: CallbackQuery):
    if not is_allowed(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return

    parts = callback.data.split(":")
    item_id = int(parts[1])
    quantity = int(parts[2])

    result = await sell_item(item_id, quantity, callback.from_user.id)

    if not result:
        await callback.answer("Не удалось продать (нет такого количества)", show_alert=True)
        return

    await callback.message.answer(
        f"✅ <b>Продано!</b>\n\n"
        f"Товар: {result['item_name']}\n"
        f"Количество: {result['quantity']} шт\n"
        f"Сумма: <b>{result['total']:.0f} ₽</b>\n"
        f"Прибыль: <b>{result['profit']:.0f} ₽</b>\n"
        f"Осталось: {result['remaining']} шт\n\n"
        f"Деньги добавлены в Банк 🏦",
        parse_mode=ParseMode.HTML,
        reply_markup=main_menu()
    )
    await callback.answer("Продано!")


@dp.callback_query(F.data == "sell_cancel")
async def sell_cancel(callback: CallbackQuery):
    await callback.message.answer("Продажа отменена.", reply_markup=main_menu())
    await callback.answer()


# ==================== ДОБАВЛЕНИЕ ТОВАРА ====================

@dp.message(F.text == "➕ Добавить товар")
async def add_item_start(message: Message, state: FSMContext):
    if not await check_access(message):
        return
    await state.set_state(AddItem.waiting_for_photo)
    await message.answer(
        "Отправь фото товара (или напиши «пропустить», если фото нет):",
        reply_markup=cancel_kb()
    )


@dp.message(AddItem.waiting_for_photo, F.photo)
async def add_item_photo(message: Message, state: FSMContext):
    photo = message.photo[-1]
    await state.update_data(photo_file_id=photo.file_id)
    await state.set_state(AddItem.waiting_for_name)
    await message.answer("Название товара:")


@dp.message(AddItem.waiting_for_photo, F.text.lower() == "пропустить")
async def add_item_skip_photo(message: Message, state: FSMContext):
    await state.update_data(photo_file_id=None)
    await state.set_state(AddItem.waiting_for_name)
    await message.answer("Название товара:")


@dp.message(AddItem.waiting_for_name)
async def add_item_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(AddItem.waiting_for_category)
    await message.answer("Выбери категорию:", reply_markup=categories_kb("addcat"))


@dp.callback_query(AddItem.waiting_for_category, F.data.startswith("addcat:"))
async def add_item_category(callback: CallbackQuery, state: FSMContext):
    category = callback.data.split(":", 1)[1]
    await state.update_data(category=category)
    await state.set_state(AddItem.waiting_for_size)
    await callback.message.answer("Выбери размер:", reply_markup=sizes_kb())
    await callback.answer()


@dp.callback_query(AddItem.waiting_for_size, F.data.startswith("size:"))
async def add_item_size(callback: CallbackQuery, state: FSMContext):
    size = callback.data.split(":", 1)[1]
    await state.update_data(size=size)
    await state.set_state(AddItem.waiting_for_color)
    await callback.message.answer("Цвет (напиши текстом):")
    await callback.answer()


@dp.message(AddItem.waiting_for_color)
async def add_item_color(message: Message, state: FSMContext):
    await state.update_data(color=message.text.strip())
    await state.set_state(AddItem.waiting_for_purchase_price)
    await message.answer("Закупочная цена (числом, например 800):")


@dp.message(AddItem.waiting_for_purchase_price)
async def add_item_purchase(message: Message, state: FSMContext):
    try:
        price = float(message.text.replace(",", ".").strip())
        if price < 0:
            raise ValueError
    except ValueError:
        await message.answer("Введи корректную цену (число):")
        return
    await state.update_data(purchase_price=price)
    await state.set_state(AddItem.waiting_for_sell_price)
    await message.answer("Цена продажи (числом, например 1500):")


@dp.message(AddItem.waiting_for_sell_price)
async def add_item_sell_price(message: Message, state: FSMContext):
    try:
        price = float(message.text.replace(",", ".").strip())
        if price < 0:
            raise ValueError
    except ValueError:
        await message.answer("Введи корректную цену (число):")
        return
    await state.update_data(sell_price=price)
    await state.set_state(AddItem.waiting_for_quantity)
    await message.answer("Количество (штук):")


@dp.message(AddItem.waiting_for_quantity)
async def add_item_quantity(message: Message, state: FSMContext):
    try:
        qty = int(message.text.strip())
        if qty <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Введи целое положительное число:")
        return

    data = await state.get_data()
    item_id = await add_item(
        name=data["name"],
        category=data["category"],
        size=data["size"],
        color=data["color"],
        purchase_price=data["purchase_price"],
        sell_price=data["sell_price"],
        quantity=qty,
        photo_file_id=data.get("photo_file_id")
    )

    profit = data["sell_price"] - data["purchase_price"]
    await message.answer(
        f"✅ Товар добавлен!\n\n"
        f"<b>{data['name']}</b>\n"
        f"{data['category']} | {data['size']} | {data['color']}\n"
        f"Закуп: {data['purchase_price']:.0f} ₽\n"
        f"Продажа: {data['sell_price']:.0f} ₽\n"
        f"Прибыль с 1 шт: {profit:.0f} ₽\n"
        f"Количество: {qty} шт",
        parse_mode=ParseMode.HTML,
        reply_markup=main_menu()
    )
    await state.clear()


# ==================== БАНК ====================

@dp.message(F.text == "🏦 Банк")
async def show_bank(message: Message):
    if not await check_access(message):
        return
    stats = await get_stats()
    
    text = (
        f"🏦 <b>Банк</b>\n\n"
        f"<b>Деньги от продаж:</b>\n"
        f"• Выручка: <b>{stats['total_sales']:.0f} ₽</b>\n"
        f"• Себестоимость проданного: {stats['sold_cost']:.0f} ₽\n"
        f"• Прибыль: <b>{stats['total_profit']:.0f} ₽</b>\n\n"
        f"<b>Вложения в товар:</b>\n"
        f"• Всего потрачено на закуп: <b>{stats['total_invested']:.0f} ₽</b>\n"
        f"• Из них уже отбито продажами: {stats['sold_cost']:.0f} ₽\n"
        f"• Ещё на складе (не отбито): <b>{stats['remaining_to_cover']:.0f} ₽</b>\n\n"
        f"📦 Товаров на складе: {stats['total_items']} шт"
    )
    
    await message.answer(text, parse_mode=ParseMode.HTML, reply_markup=main_menu())


# ==================== СТАТИСТИКА ====================

@dp.message(F.text == "📊 Статистика")
async def show_stats(message: Message):
    if not await check_access(message):
        return
    stats = await get_stats()
    await message.answer(
        f"📊 <b>Статистика</b>\n\n"
        f"📦 Товаров на складе: <b>{stats['total_items']} шт</b>\n"
        f"💰 Себестоимость остатков: {stats['stock_cost']:.0f} ₽\n\n"
        f"<b>За сегодня:</b>\n"
        f"• Продаж: {stats['today_count']}\n"
        f"• Выручка: {stats['today_sales']:.0f} ₽\n"
        f"• Прибыль: {stats['today_profit']:.0f} ₽\n\n"
        f"<b>За всё время:</b>\n"
        f"• Продаж: {stats['sales_count']}\n"
        f"• Выручка: {stats['total_sales']:.0f} ₽\n"
        f"• Себестоимость проданного: {stats['sold_cost']:.0f} ₽\n"
        f"• Прибыль: <b>{stats['total_profit']:.0f} ₽</b>",
        parse_mode=ParseMode.HTML,
        reply_markup=main_menu()
    )


# ==================== ИСТОРИЯ ====================

@dp.message(F.text == "📜 История")
async def show_history(message: Message):
    if not await check_access(message):
        return
    sales = await get_recent_sales(15)

    if not sales:
        await message.answer("Продаж пока не было.", reply_markup=main_menu())
        return

    lines = ["📜 <b>Последние продажи:</b>\n"]
    for s in sales:
        date = s["created_at"][:16].replace("T", " ")
        lines.append(
            f"• {date} — <b>{s['item_name']}</b> ({s['size']}/{s['color']})\n"
            f"  {s['quantity']} шт × {s['sell_price']:.0f} ₽ = {s['sell_price'] * s['quantity']:.0f} ₽ "
            f"(прибыль {s['profit']:.0f} ₽)"
        )

    await message.answer(
        "\n".join(lines),
        parse_mode=ParseMode.HTML,
        reply_markup=main_menu()
    )


# ==================== ОТМЕНА ====================

@dp.callback_query(F.data == "cancel")
async def cancel_action(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("Отменено.", reply_markup=main_menu())
    await callback.answer()


@dp.message(F.text.lower().in_({"отмена", "cancel", "/cancel"}))
async def cancel_text(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Отменено.", reply_markup=main_menu())


# ==================== ЗАПУСК ====================

async def main():
    await init_db()
    logger.info("База данных инициализирована")
    logger.info("Бот запускается...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

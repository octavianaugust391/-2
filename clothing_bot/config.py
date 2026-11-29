import os

# Конфигурация бота

BOT_TOKEN = os.getenv("BOT_TOKEN", "8970964493:AAHmerwr4ieL9v6dyHdePFSlcxsj_LbX5m8")

# Разрешённые пользователи (Telegram ID)
ALLOWED_USERS = {
    377492458,
    358034674,
}

# Категории
CATEGORIES = [
    "Футболки спортивные",
    "Футболки премиум",
    "Майки",
    "Лонг",
    "Кепки",
    "Худи",
    "Носки",
]

# Размеры
SIZES = ["XS", "S", "M", "L", "XL", "2XL"]

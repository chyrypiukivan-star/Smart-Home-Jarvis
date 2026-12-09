import os
import asyncio
import logging

from dotenv import load_dotenv
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)

load_dotenv(r"C:\Jarvis\.env")

import jarvis

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ALLOWED_USER_ID = 744725313

logging.basicConfig(level=logging.WARNING)

DEVICE_NAMES = {
    "lamp": "Освітлення",
    "heater": "Обігрівач",
    "exhaust": "Витяжка",
    "night": "Нічний режим",
    "morning": "Ранковий режим"
}


def main_menu():
    keyboard = [
        [
            InlineKeyboardButton("Освітлення", callback_data="device:lamp"),
            InlineKeyboardButton("Обігрівач", callback_data="device:heater")
        ],
        [
            InlineKeyboardButton("Витяжка", callback_data="device:exhaust"),
            InlineKeyboardButton("Нічний режим", callback_data="device:night")
        ],
        [
            InlineKeyboardButton("Ранковий режим", callback_data="device:morning")
        ],
        [
            InlineKeyboardButton("Стан будинку", callback_data="status")
        ],
        [
            InlineKeyboardButton("Вимкнути все", callback_data="all_off_confirm")
        ],
        [
            InlineKeyboardButton("Повний список команд", callback_data="commands")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_commands_text():
    return "\n".join([
        "ПОВНИЙ СПИСОК КОМАНД",
        "",
        "ОСВІТЛЕННЯ",
        "• Увімкни лампу",
        "• Вимкни лампу",
        "• Увімкни світло",
        "• Вимкни світло",
        "• Мені темно",
        "",
        "ОБІГРІВАЧ",
        "• Увімкни обігрівач",
        "• Вимкни обігрівач",
        "• Мені холодно",
        "",
        "ВИТЯЖКА",
        "• Увімкни витяжку",
        "• Вимкни витяжку",
        "• Душно",
        "",
        "РЕЖИМИ",
        "• Увімкни нічний режим",
        "• Вимкни нічний режим",
        "• Увімкни ранковий режим",
        "• Вимкни ранковий режим",
        "• Пора прокидатися",
        "",
        "ЗАГАЛЬНЕ",
        "• Вимкни все",
        "• Статус будинку",
        "• Яка температура?",
        "• Яка вологість?",
        "• Що вдома?",
        "",
        "Команди меню: /start, /menu, /commands"
    ])


async def commands_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ALLOWED_USER_ID:
        return
    await update.message.reply_text(get_commands_text())


def device_menu(device):
    keyboard = [
        [
            InlineKeyboardButton("Увімкнути", callback_data=f"on:{device}"),
            InlineKeyboardButton("Вимкнути", callback_data=f"off:{device}")
        ],
        [
            InlineKeyboardButton("Назад до меню", callback_data="menu")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


def status_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Оновити статус", callback_data="status")],
        [InlineKeyboardButton("Головне меню", callback_data="menu")]
    ])


def get_status_text():
    states = jarvis.get_states()
    state_map = {item["entity_id"]: item for item in states}

    lines = ["БУДИНОК — ПОТОЧНИЙ СТАН", ""]

    for name, entity_id in jarvis.STATUS_ENTITIES.items():
        item = state_map.get(entity_id)
        value = item["state"] if item else "невідомо"

        if value == "on":
            value = "Увімкнено"
        elif value == "off":
            value = "Вимкнено"

        lines.append(f"{name}: {value}")

    lines.append("")
    lines.append("КЕРУВАННЯ ПРИСТРОЯМИ")

    for key, (name, entity_id) in jarvis.DEVICES.items():
        item = state_map.get(entity_id)
        value = item["state"] if item else "невідомо"

        if value == "on":
            value = "Увімкнено"
        elif value == "off":
            value = "Вимкнено"

        lines.append(f"{name}: {value}")

    return "\n".join(lines)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ALLOWED_USER_ID:
        return

    await update.message.reply_text(
        "JARVIS | SMART HOME\n\n"
        "Система керування розумним будинком готова.\n"
        "Оберіть потрібну функцію:",
        reply_markup=main_menu()
    )


async def menu_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ALLOWED_USER_ID:
        return

    await update.message.reply_text(
        "ГОЛОВНЕ МЕНЮ\nОберіть пристрій або функцію:",
        reply_markup=main_menu()
    )


async def show_status(update, context):
    result = await asyncio.to_thread(get_status_text)
    await update.message.reply_text(result, reply_markup=status_menu())


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query

    if update.effective_user.id != ALLOWED_USER_ID:
        await query.answer("Доступ заборонено.")
        return

    await query.answer()
    data = query.data

    if data == "commands":
        await query.message.reply_text(
            get_commands_text(),
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Головне меню", callback_data="menu")]
            ])
        )
        return


    try:
        if data == "menu":
            await query.message.reply_text(
                "ГОЛОВНЕ МЕНЮ\nОберіть потрібну функцію:",
                reply_markup=main_menu()
            )
            return

        if data == "status":
            result = await asyncio.to_thread(get_status_text)
            await query.message.reply_text(
                result,
                reply_markup=status_menu()
            )
            return

        if data.startswith("device:"):
            device = data.split(":", 1)[1]

            if device not in jarvis.DEVICES:
                return

            name = DEVICE_NAMES[device]
            await query.message.reply_text(
                f"КЕРУВАННЯ: {name}\nОберіть дію:",
                reply_markup=device_menu(device)
            )
            return

        if data == "all_off_confirm":
            keyboard = [
                [
                    InlineKeyboardButton("Так, вимкнути все", callback_data="all_off"),
                    InlineKeyboardButton("Скасувати", callback_data="menu")
                ]
            ]

            await query.message.reply_text(
                "ПІДТВЕРДЖЕННЯ\n\n"
                "Ви дійсно хочете вимкнути всі пристрої та режими?",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return

        if data == "all_off":
            await asyncio.to_thread(jarvis.turn_off_all)
            await query.message.reply_text(
                "Усі пристрої та режими вимкнено.",
                reply_markup=main_menu()
            )
            return

        if data.startswith("on:") or data.startswith("off:"):
            action, device = data.split(":", 1)

            if device not in jarvis.DEVICES:
                return

            name, entity_id = jarvis.DEVICES[device]
            state = "on" if action == "on" else "off"

            await asyncio.to_thread(jarvis.control, entity_id, state)

            answer = f"{name}: {'Увімкнено' if state == 'on' else 'Вимкнено'}."

            await query.message.reply_text(
                answer,
                reply_markup=device_menu(device)
            )

    except Exception:
        logging.exception("Помилка обробки кнопки")
        await query.message.reply_text(
            "Не вдалося виконати дію. Перевір підключення Home Assistant."
        )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ALLOWED_USER_ID:
        return

    command = update.message.text.strip()

    try:
        result = await asyncio.to_thread(jarvis.understand_command, command)

        action = result.get("action")
        target = result.get("target")

        if action == "status":
            answer = await asyncio.to_thread(get_status_text)

        elif action == "all_off":
            await asyncio.to_thread(jarvis.turn_off_all)
            answer = "Усі пристрої та режими вимкнено."

        elif action in ["turn_on", "turn_off"] and target in jarvis.DEVICES:
            name, entity_id = jarvis.DEVICES[target]
            state = "on" if action == "turn_on" else "off"

            await asyncio.to_thread(jarvis.control, entity_id, state)
            answer = f"{name}: {'Увімкнено' if state == 'on' else 'Вимкнено'}."

        else:
            answer = "Не зрозумів команду. Спробуй сформулювати інакше."

        await update.message.reply_text(answer)

    except Exception:
        logging.exception("Помилка обробки повідомлення")
        await update.message.reply_text("Виникла помилка під час виконання команди.")


def main():
    if not BOT_TOKEN:
        print("Помилка: TELEGRAM_BOT_TOKEN не знайдено у .env")
        return

    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("menu", menu_command))
    application.add_handler(CommandHandler("commands", commands_command))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    print("Jarvis Telegram Bot запущено!")
    application.run_polling()


if __name__ == "__main__":
    main()

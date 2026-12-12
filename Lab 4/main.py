"""Entry point for the Patent Compass Telegram bot."""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from telegram.ext import Application

from bot.handlers import register_handlers

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def main() -> None:
    """Create and start the Telegram bot."""
    logging.basicConfig(
        format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        level=logging.INFO)
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "Не задан TELEGRAM_BOT_TOKEN. Создайте файл .env по образцу .env.example.")
    application = Application.builder().token(token).build()
    register_handlers(application)
    logging.info("Patent Compass bot is starting")
    application.run_polling(allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, KeyboardInterrupt) as error:
        logging.error("Завершение приложения: %s", error)

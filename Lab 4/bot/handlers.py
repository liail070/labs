"""Telegram command and callback handlers."""

from __future__ import annotations

import logging
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (ContextTypes, ConversationHandler, CommandHandler,
                          MessageHandler, CallbackQueryHandler, filters)

from bot.keyboards import main_menu, settings_menu, country_menu, page_menu
from services.patent_api import PatentAPI
from storage.settings import get_settings, update_setting

LOGGER = logging.getLogger(__name__)
WAITING_QUERY, WAITING_NUMBER = range(2)
API = PatentAPI()


def _results_text(results, page: int, page_size: int, source: str) -> tuple[str, bool]:
    start = page * page_size
    page_items = results[start:start + page_size]
    if not page_items:
        return "На этой странице результатов нет. Попробуйте изменить запрос.", False
    lines = [f"🔎 <b>Найдено: {len(results)}</b> · источник: {source}\n"]
    for index, patent in enumerate(page_items, start=start + 1):
        year = patent.year or "—"
        lines.append(f"<b>{index}. {patent.title[:100]}</b>\n"
                     f"Номер: <code>{patent.number}</code> · {patent.country} · {year}")
        if patent.url:
            lines.append(f'<a href="{patent.url}">Открыть карточку</a>')
        lines.append("")
    return "\n".join(lines), start + page_size < len(results)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show welcome message and the main menu."""
    user = update.effective_user
    await update.message.reply_text(
        f"Здравствуйте, {user.first_name or 'пользователь'}! Я <b>Патентный навигатор</b>.\n\n"
        "Помогаю искать патенты по названию, номеру, правообладателю и ключевым словам.\n"
        "Выберите действие или отправьте поисковый запрос сообщением.",
        parse_mode=ParseMode.HTML, reply_markup=main_menu())


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Команды:\n/start — главное меню\n/help — помощь\n"
        "/search запрос — поиск по словам\n/patent номер — поиск по номеру\n"
        "/settings — настройки\n/stats — статистика выборки\n\n"
        "Также можно просто отправить текстовый запрос.")


async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = " ".join(context.args).strip()
    if not query:
        await update.message.reply_text("Введите ключевые слова для поиска:")
        return WAITING_QUERY
    await perform_search(update, context, query)
    return ConversationHandler.END


async def patent_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    number = " ".join(context.args).strip()
    if not number:
        await update.message.reply_text("Введите номер патента:")
        return WAITING_NUMBER
    await show_patent(update, number)
    return ConversationHandler.END


async def receive_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await perform_search(update, context, update.message.text.strip())
    return ConversationHandler.END


async def receive_number(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await show_patent(update, update.message.text.strip())
    return ConversationHandler.END


async def perform_search(update: Update, context: ContextTypes.DEFAULT_TYPE, query: str, page: int = 0) -> None:
    user_settings = get_settings(update.effective_user.id)
    country = user_settings["country"] or None
    results = API.search(query, limit=200, country=country)
    context.user_data["last_results"] = [patent.__dict__ if hasattr(patent, "__dict__") else {
        "number": patent.number, "country": patent.country, "title": patent.title,
        "assignee": patent.assignee, "year": patent.year, "citations": patent.citations,
        "status": patent.status, "url": patent.url, "summary": patent.summary
    } for patent in results]
    context.user_data["last_query"] = query
    size = int(user_settings["results_per_page"])
    text, has_next = _results_text(results, page, size, API.source_description())
    await update.effective_message.reply_text(
        text, parse_mode=ParseMode.HTML, disable_web_page_preview=True,
        reply_markup=page_menu(page, has_next))


async def show_patent(update: Update, number: str) -> None:
    patent = API.get_by_number(number)
    if patent is None:
        await update.effective_message.reply_text(
            "Патент с таким номером не найден. Проверьте номер или попробуйте поиск по ключевым словам.")
        return
    await update.effective_message.reply_text(
        patent.as_text() + f"\n\nИсточник: {API.source_description()}",
        parse_mode=ParseMode.HTML, disable_web_page_preview=True, reply_markup=main_menu())


async def text_search(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Interpret free text according to the last menu action."""
    expected = context.user_data.pop("expecting", "query")
    if expected == "number":
        await show_patent(update, update.message.text.strip())
    else:
        await perform_search(update, context, update.message.text.strip())


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel the current input conversation."""
    await update.message.reply_text("Действие отменено.", reply_markup=main_menu())
    return ConversationHandler.END


async def settings_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings = get_settings(update.effective_user.id)
    await update.message.reply_text("Ваши настройки:", reply_markup=settings_menu(
        settings["country"], settings["results_per_page"]))


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    records = API.all_patents()
    years = [item.year for item in records if item.year]
    countries = len({item.country for item in records if item.country})
    text = (f"📊 <b>Статистика доступной выборки</b>\nЗаписей: {len(records)}\n"
            f"Стран/регионов: {countries}\n"
            f"Годы: {min(years) if years else '—'}–{max(years) if years else '—'}\n"
            f"Источник: {API.source_description()}")
    await update.message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=main_menu())


async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    user_id = update.effective_user.id
    data = query.data
    if data == "menu_home":
        await query.edit_message_text("Главное меню:", reply_markup=main_menu())
    elif data == "menu_search":
        await query.message.reply_text("Отправьте название, ключевые слова или имя правообладателя:")
        context.user_data["expecting"] = "query"
    elif data == "menu_number":
        await query.message.reply_text("Отправьте номер патента:")
        context.user_data["expecting"] = "number"
    elif data == "menu_settings":
        settings = get_settings(user_id)
        await query.edit_message_text("Настройки:", reply_markup=settings_menu(
            settings["country"], settings["results_per_page"]))
    elif data == "menu_stats":
        records = API.all_patents()
        await query.message.reply_text(f"В доступной выборке {len(records)} записей. Источник: {API.source_description()}.")
    elif data == "setting_country":
        await query.edit_message_reply_markup(reply_markup=country_menu())
    elif data.startswith("country_"):
        country = {"country_US": "US", "country_EP": "EP", "country_all": ""}.get(data, "")
        settings = update_setting(user_id, "country", country)
        await query.edit_message_text("Настройки обновлены.", reply_markup=settings_menu(
            settings["country"], settings["results_per_page"]))
    elif data == "setting_page":
        settings = get_settings(user_id)
        new_size = 10 if settings["results_per_page"] == 5 else 5
        settings = update_setting(user_id, "results_per_page", new_size)
        await query.edit_message_text("Настройки обновлены.", reply_markup=settings_menu(
            settings["country"], settings["results_per_page"]))
    elif data.startswith("page_"):
        page = int(data.split("_", 1)[1])
        from services.patent_api import Patent
        records = [Patent(**item) for item in context.user_data.get("last_results", [])]
        settings = get_settings(user_id)
        text, has_next = _results_text(records, page, settings["results_per_page"], API.source_description())
        await query.edit_message_text(text, parse_mode=ParseMode.HTML,
                                      disable_web_page_preview=True,
                                      reply_markup=page_menu(page, has_next))


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log unexpected errors and notify the user without exposing internals."""
    LOGGER.exception("Unexpected Telegram handler error", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "Произошла внутренняя ошибка. Попробуйте повторить действие позже.")
        except Exception:
            LOGGER.exception("Could not send an error notification")


def register_handlers(application) -> None:
    """Register all bot handlers in the application."""
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("settings", settings_command))
    application.add_handler(CommandHandler("stats", stats_command))
    application.add_handler(ConversationHandler(
        entry_points=[CommandHandler("search", search_command),
                      CommandHandler("patent", patent_command)],
        states={WAITING_QUERY: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_query)],
                WAITING_NUMBER: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_number)]},
        fallbacks=[CommandHandler("cancel", cancel)]))
    application.add_handler(CallbackQueryHandler(callbacks))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_search))
    application.add_error_handler(error_handler)

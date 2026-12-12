"""Inline keyboards used by the Telegram interface."""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔎 Найти патент", callback_data="menu_search")],
        [InlineKeyboardButton("🧾 Поиск по номеру", callback_data="menu_number")],
        [InlineKeyboardButton("⚙️ Настройки", callback_data="menu_settings"),
         InlineKeyboardButton("📊 Статистика", callback_data="menu_stats")],
    ])


def settings_menu(country: str, page_size: int) -> InlineKeyboardMarkup:
    country_label = country if country else "Все страны"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"Страна: {country_label}", callback_data="setting_country")],
        [InlineKeyboardButton(f"Результатов на страницу: {page_size}", callback_data="setting_page")],
        [InlineKeyboardButton("⬅️ В меню", callback_data="menu_home")],
    ])


def country_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("США", callback_data="country_US"),
         InlineKeyboardButton("Европа", callback_data="country_EP")],
        [InlineKeyboardButton("Все страны", callback_data="country_all")],
    ])


def page_menu(page: int, has_next: bool) -> InlineKeyboardMarkup:
    buttons = []
    if page > 0:
        buttons.append(InlineKeyboardButton("⬅️", callback_data=f"page_{page - 1}"))
    if has_next:
        buttons.append(InlineKeyboardButton("➡️", callback_data=f"page_{page + 1}"))
    rows = [buttons] if buttons else []
    rows.append([InlineKeyboardButton("🏠 Меню", callback_data="menu_home")])
    return InlineKeyboardMarkup(rows)

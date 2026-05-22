import logging
import os
import asyncio
from datetime import datetime, timedelta

from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes
from dotenv import load_dotenv
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from collector import collect_top_posts
from storage import Storage

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))  # Твой Telegram user_id

storage = Storage()
scheduler = AsyncIOScheduler()


# ===================== COMMANDS =====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Привет! Я слежу за каналами и присылаю топ постов.\n\n"
        "📋 <b>Команды:</b>\n"
        "/add @channel — добавить канал\n"
        "/remove @channel — удалить канал\n"
        "/list — список каналов\n"
        "/top — топ прямо сейчас (за последние 7 дней)\n"
        "/topmonth — топ за последние 30 дней\n\n"
        "Каждую неделю и месяц буду присылать отчёт автоматически.",
        parse_mode="HTML"
    )


async def add_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Напиши так: /add @channel_name")
        return

    username = context.args[0].strip().lstrip("@").lower()
    if storage.add_channel(username):
        await update.message.reply_text(f"✅ Канал @{username} добавлен!")
    else:
        await update.message.reply_text(f"⚠️ @{username} уже в списке.")


async def remove_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Напиши так: /remove @channel_name")
        return

    username = context.args[0].strip().lstrip("@").lower()
    if storage.remove_channel(username):
        await update.message.reply_text(f"🗑 Канал @{username} удалён.")
    else:
        await update.message.reply_text(f"❌ @{username} не найден в списке.")


async def list_channels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    channels = storage.get_channels()
    if not channels:
        await update.message.reply_text("Список пустой. Добавь каналы через /add @channel")
        return

    text = "📋 <b>Отслеживаемые каналы:</b>\n\n"
    for i, ch in enumerate(channels, 1):
        text += f"{i}. @{ch}\n"
    await update.message.reply_text(text, parse_mode="HTML")


async def top_week(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_top(update, context, days=7, label="неделю")


async def top_month(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_top(update, context, days=30, label="месяц")


async def send_top(update, context, days: int, label: str):
    channels = storage.get_channels()
    if not channels:
        await update.message.reply_text("Нет каналов. Добавь через /add @channel")
        return

    msg = await update.message.reply_text(f"⏳ Собираю топ постов за {label}...")

    try:
        posts = await collect_top_posts(channels, days=days, top_n=10)
        text = format_report(posts, label)
        await msg.delete()
        # Split if long
        for part in split_text(text, 4000):
            await update.message.reply_text(part, parse_mode="HTML", disable_web_page_preview=True)
    except Exception as e:
        logger.error(f"Error collecting posts: {e}", exc_info=True)
        await msg.edit_text(f"❌ Ошибка: {str(e)[:300]}")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle plain @username messages as channel additions"""
    text = update.message.text.strip()
    if text.startswith("@"):
        username = text.lstrip("@").lower()
        if storage.add_channel(username):
            await update.message.reply_text(f"✅ Канал @{username} добавлен!")
        else:
            await update.message.reply_text(f"⚠️ @{username} уже в списке.")


# ===================== SCHEDULER =====================

async def scheduled_weekly(bot):
    channels = storage.get_channels()
    if not channels or not OWNER_ID:
        return
    logger.info("Running weekly report...")
    try:
        posts = await collect_top_posts(channels, days=7, top_n=10)
        text = format_report(posts, "неделю")
        for part in split_text(text, 4000):
            await bot.send_message(OWNER_ID, part, parse_mode="HTML", disable_web_page_preview=True)
    except Exception as e:
        logger.error(f"Weekly report error: {e}")
        await bot.send_message(OWNER_ID, f"❌ Ошибка еженедельного отчёта: {e}")


async def scheduled_monthly(bot):
    channels = storage.get_channels()
    if not channels or not OWNER_ID:
        return
    logger.info("Running monthly report...")
    try:
        posts = await collect_top_posts(channels, days=30, top_n=10)
        text = format_report(posts, "месяц")
        for part in split_text(text, 4000):
            await bot.send_message(OWNER_ID, part, parse_mode="HTML", disable_web_page_preview=True)
    except Exception as e:
        logger.error(f"Monthly report error: {e}")
        await bot.send_message(OWNER_ID, f"❌ Ошибка ежемесячного отчёта: {e}")


# ===================== FORMATTING =====================

def format_report(posts: list, period: str) -> str:
    if not posts:
        return f"📊 За {period} не найдено постов."

    text = f"📊 <b>Топ постов за {period}</b>\n"
    text += f"<i>по реакциям + репостам + просмотрам</i>\n\n"

    for i, p in enumerate(posts, 1):
        score = p.get("score", 0)
        reactions = p.get("reactions", 0)
        forwards = p.get("forwards", 0)
        views = p.get("views", 0)
        channel = p.get("channel", "")
        date = p.get("date", "")
        url = p.get("url", "")
        preview = p.get("text", "")[:120].replace("<", "&lt;").replace(">", "&gt;")
        if len(p.get("text", "")) > 120:
            preview += "..."

        text += f"<b>#{i} @{channel}</b>\n"
        text += f"👁 {views:,}  ❤️ {reactions:,}  🔁 {forwards:,}  🔥 Score: {score:,}\n"
        if preview:
            text += f"<i>{preview}</i>\n"
        if url:
            text += f"<a href='{url}'>→ Открыть пост</a>\n"
        text += f"📅 {date}\n\n"

    return text


def split_text(text: str, max_len: int) -> list:
    parts = []
    while len(text) > max_len:
        split_at = text.rfind('\n', 0, max_len)
        if split_at == -1:
            split_at = max_len
        parts.append(text[:split_at])
        text = text[split_at:].lstrip('\n')
    if text:
        parts.append(text)
    return parts


# ===================== MAIN =====================

def main():
    if not BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN not set in .env")
    if not OWNER_ID:
        raise ValueError("OWNER_ID not set in .env — укажи свой Telegram user_id")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add_channel))
    app.add_handler(CommandHandler("remove", remove_channel))
    app.add_handler(CommandHandler("list", list_channels))
    app.add_handler(CommandHandler("top", top_week))
    app.add_handler(CommandHandler("topmonth", top_month))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    # Schedule: every Monday 09:00, every 1st of month 09:00
    scheduler.add_job(
        lambda: asyncio.create_task(scheduled_weekly(app.bot)),
        "cron", day_of_week="mon", hour=9, minute=0
    )
    scheduler.add_job(
        lambda: asyncio.create_task(scheduled_monthly(app.bot)),
        "cron", day=1, hour=9, minute=0
    )
    scheduler.start()

    logger.info("Channel Monitor Bot started!")
    asyncio.run(app.run_polling(allowed_updates=Update.ALL_TYPES))


if __name__ == "__main__":
    main()

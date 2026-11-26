
import os
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

BOT_TOKEN = os.getenv("BOT_TOKEN")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أهلاً بك في INIR Football Bot!\n"
        "الأوامر المتاحة:\n"
        "/start - الترحيب وعرض الأوامر\n"
        "/live - المباريات المباشرة الآن\n"
        "/today - مباريات اليوم"
    )


async def live(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # هنا يمكنك ربط مصدر بيانات أو API للمباريات المباشرة لاحقاً
    await update.message.reply_text(
        "⚽ المباريات المباشرة (/live):\n"
        "لا توجد مباريات مباشرة مسجلة حالياً أو لم يتم ربط مصدر البيانات بعد."
    )


async def today(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # هنا يمكنك وضع جدول مباريات اليوم أو جلبه من مصدر بيانات لاحقاً
    await update.message.reply_text(
        "📅 مباريات اليوم (/today):\n"
        "لم يتم إضافة جدول مباريات اليوم بعد."
    )


def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN غير موجود في متغيرات البيئة!")

    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("live", live))
    app.add_handler(CommandHandler("today", today))

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()

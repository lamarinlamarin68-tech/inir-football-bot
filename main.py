import os
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

BOT_TOKEN = os.getenv("BOT_TOKEN")

# حفظ أرقام المحادثات (chat_id) للمستخدمين الذين فعلوا /start
subscribers: set[int] = set()


def format_goal_signal(
    home_team: str,
    away_team: str,
    minute: int,
    score: str,
    probability: float,
    note: str,
) -> str:
    return (
        "🚨 إشارة هدف وشيك! 🚨\n\n"
        f"🏟️ {home_team} 🆚 {away_team}\n"
        f"⏱️ الدقيقة: {minute}\n"
        f"📊 النتيجة: {score}\n"
        f"📈 احتمالية الهدف: {probability}%\n\n"
        f"💡 ملاحظة: {note}"
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    subscribers.add(chat_id)
    await update.message.reply_text(
        "🤖 البوت جاهز! سأرسل لك الإشارات هنا.\n\n"
        "الأوامر المتاحة:\n"
        "/start - تفعيل استقبال الإشارات\n"
        "/live - عرض إشارات المباريات المباشرة\n"
        "/today - عرض مباريات اليوم"
    )


async def live(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # نموذج تجريبي: يمكن لاحقاً استبداله ببيانات حقيقية قادمة من API لكرة القدم
    sample_matches = [
        {
            "home_team": "Al Arabi",
            "away_team": "Khaitan",
            "minute": 58,
            "score": "1 - 0",
            "probability": 98.6,
            "note": "ضغط متوقع في الدقائق القادمة.",
        },
        {
            "home_team": "Aalborg",
            "away_team": "Esbjerg",
            "minute": 35,
            "score": "0 - 0",
            "probability": 99.8,
            "note": "ضغط متوقع في الدقائق القادمة.",
        },
    ]

    for match in sample_matches:
        msg = format_goal_signal(**match)
        await update.message.reply_text(msg)


async def today(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📅 مباريات اليوم (/today):\n"
        "يمكن ربط جدول مباريات اليوم هنا من مصدر بيانات أو API."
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

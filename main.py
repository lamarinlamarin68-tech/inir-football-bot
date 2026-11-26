import os
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

BOT_TOKEN = os.getenv("BOT_TOKEN")

# حفظ أرقام المحادثات (chat_id) للمستخدمين الذين فعلوا /start
subscribers: set[int] = set()

# لتجنب إرسال نفس الإشارة لنفس المباراة أكثر من مرة في الجلسة نفسها
sent_signals: set[str] = set()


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


def get_live_signals() -> list[dict]:
    # نموذج تجريبي: يمكن لاحقاً استبداله بجلب البيانات الحقيقية من API لكرة القدم
    return [
        {
            "id": "match_1_min_58",
            "home_team": "Al Arabi",
            "away_team": "Khaitan",
            "minute": 58,
            "score": "1 - 0",
            "probability": 98.6,
            "note": "ضغط متوقع في الدقائق القادمة.",
        },
        {
            "id": "match_2_min_35",
            "home_team": "Aalborg",
            "away_team": "Esbjerg",
            "minute": 35,
            "score": "0 - 0",
            "probability": 99.8,
            "note": "ضغط متوقع في الدقائق القادمة.",
        },
    ]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    subscribers.add(chat_id)
    await update.message.reply_text(
        "🤖 البوت جاهز! سأرسل لك الإشارات هنا تلقائياً.\n\n"
        "الأوامر المتاحة:\n"
        "/start - تفعيل استقبال الإشارات التلقائية\n"
        "/live - عرض إشارات المباريات المباشرة الآن\n"
        "/today - عرض مباريات اليوم"
    )


async def live(update: Update, context: ContextTypes.DEFAULT_TYPE):
    matches = get_live_signals()
    for match in matches:
        msg = format_goal_signal(
            home_team=match["home_team"],
            away_team=match["away_team"],
            minute=match["minute"],
            score=match["score"],
            probability=match["probability"],
            note=match["note"],
        )
        await update.message.reply_text(msg)


async def today(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📅 مباريات اليوم (/today):\n"
        "يمكن ربط جدول مباريات اليوم هنا من مصدر بيانات أو API."
    )


async def auto_broadcast_signals(context: ContextTypes.DEFAULT_TYPE):
    if not subscribers:
        return

    matches = get_live_signals()
    for match in matches:
        signal_key = match["id"]
        if signal_key in sent_signals:
            continue

        msg = format_goal_signal(
            home_team=match["home_team"],
            away_team=match["away_team"],
            minute=match["minute"],
            score=match["score"],
            probability=match["probability"],
            note=match["note"],
        )

        for chat_id in list(subscribers):
            try:
                await context.bot.send_message(chat_id=chat_id, text=msg)
            except Exception as e:
                print(f"فشل إرسال الرسالة إلى {chat_id}: {e}")

        sent_signals.add(signal_key)


def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN غير موجود في متغيرات البيئة!")

    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("live", live))
    app.add_handler(CommandHandler("today", today))

    # فحص وإرسال الإشارات تلقائياً كل 60 ثانية (بعد 10 ثوانٍ من التشغيل)
    if app.job_queue:
        app.job_queue.run_repeating(auto_broadcast_signals, interval=60, first=10)
    else:
        print("تنبيه: JobQueue غير متوفر. ثبّت python-telegram-bot[job-queue] لتفعيل الإرسال التلقائي.")

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()

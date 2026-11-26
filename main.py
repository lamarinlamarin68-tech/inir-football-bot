import os
from datetime import datetime, timezone
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

BOT_TOKEN = os.getenv("BOT_TOKEN")
FOOTBALL_API_KEY = os.getenv("FOOTBALL_API_KEY")

API_BASE_URL = "https://v3.football.api-sports.io"

# حفظ أرقام المحادثات (chat_id) للمستخدمين الذين فعلوا /start
subscribers: set[int] = set()

# لتجنب إرسال نفس الإشارة لنفس المباراة بنفس الدقيقة والنتيجة أكثر من مرة
sent_signals: set[str] = set()


def api_get(endpoint: str, params: dict | None = None) -> dict:
    if not FOOTBALL_API_KEY:
        return {}

    headers = {"x-apisports-key": FOOTBALL_API_KEY}
    try:
        response = requests.get(
            f"{API_BASE_URL}/{endpoint.lstrip('/')}",
            headers=headers,
            params=params,
            timeout=15,
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"خطأ في طلب API ({endpoint}): {e}")
        return {}


def estimate_goal_probability(minute: int, home_goals: int, away_goals: int) -> float:
    score = 65.0
    if minute >= 30:
        score += 10.0
    if minute >= 60:
        score += 10.0
    if minute >= 75:
        score += 6.0
    if abs(home_goals - away_goals) <= 1:
        score += 5.0
    return round(min(99.5, max(50.0, score)), 1)


def get_live_signals() -> list[dict]:
    data = api_get("fixtures", params={"live": "all"})
    fixtures = data.get("response", [])
    signals = []

    for item in fixtures:
        fixture = item.get("fixture", {})
        teams = item.get("teams", {})
        goals = item.get("goals", {})

        fixture_id = fixture.get("id")
        minute = fixture.get("status", {}).get("elapsed")
        if minute is None:
            continue

        home_name = teams.get("home", {}).get("name", "Home")
        away_name = teams.get("away", {}).get("name", "Away")
        home_goals = goals.get("home") if goals.get("home") is not None else 0
        away_goals = goals.get("away") if goals.get("away") is not None else 0

        prob = estimate_goal_probability(minute, home_goals, away_goals)

        if prob >= 80.0:
            signals.append({
                "id": f"{fixture_id}_min_{minute}_{home_goals}_{away_goals}",
                "home_team": home_name,
                "away_team": away_name,
                "minute": minute,
                "score": f"{home_goals} - {away_goals}",
                "probability": prob,
                "note": "مباراة جارية حالياً؛ راقب ضغط اللعب والفرص.",
            })

    return signals


def get_today_fixtures() -> list[str]:
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    data = api_get("fixtures", params={"date": today_str})
    fixtures = data.get("response", [])
    lines = []

    for item in fixtures[:25]:
        teams = item.get("teams", {})
        fixture = item.get("fixture", {})
        home_name = teams.get("home", {}).get("name", "Home")
        away_name = teams.get("away", {}).get("name", "Away")
        status_short = fixture.get("status", {}).get("short", "")
        lines.append(f"• {home_name} vs {away_name} ({status_short})")

    return lines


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
        "🤖 البوت جاهز ومرتبط بـ API-Football!\n\n"
        "الأوامر المتاحة:\n"
        "/start - تفعيل استقبال الإشارات التلقائية\n"
        "/live - عرض إشارات المباريات المباشرة الآن\n"
        "/today - عرض مباريات اليوم"
    )


async def live(update: Update, context: ContextTypes.DEFAULT_TYPE):
    matches = get_live_signals()
    if not matches:
        await update.message.reply_text(
            "⚽ لا توجد مباريات مباشرة تحقق شروط الإشارة حالياً."
        )
        return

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
    matches = get_today_fixtures()
    if not matches:
        await update.message.reply_text("📅 لا توجد مباريات متاحة لليوم حالياً.")
        return

    await update.message.reply_text(
        "📅 مباريات اليوم (/today):\n" + "\n".join(matches)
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
    if not FOOTBALL_API_KEY:
        print("تنبيه: FOOTBALL_API_KEY غير موجود في متغيرات البيئة!")

    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("live", live))
    app.add_handler(CommandHandler("today", today))

    # فحص تلقائي كل 900 ثانية (15 دقيقة) لتقليل استهلاك حصة 100 طلب/يوم
    if app.job_queue:
        app.job_queue.run_repeating(auto_broadcast_signals, interval=900, first=15)
    else:
        print("تنبيه: JobQueue غير متوفر.")

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()

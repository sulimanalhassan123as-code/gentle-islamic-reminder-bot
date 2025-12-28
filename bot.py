import os, json, time, random, threading
from datetime import datetime, date
import pytz
import requests
import telebot

TOKEN = os.getenv("BOT_TOKEN", "8378917725:AAHKuvSphV_rCIsUCOxNYoK0J8Q4gUmQZiU")
bot = telebot.TeleBot(TOKEN, parse_mode="Markdown")

DB_FILE = "users.json"

DEFAULTS = {
    "subscribed": True,
    "city": "Accra",
    "country": "Ghana",
    "timezone": "Africa/Accra",
    "method": 2,  # AlAdhan calc method
}

# ----------------- storage -----------------
def load_users():
    if not os.path.exists(DB_FILE):
        return {}
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_users(users):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

def get_user(chat_id: int):
    users = load_users()
    u = users.get(str(chat_id), {})
    u = {**DEFAULTS, **u}
    users[str(chat_id)] = u
    save_users(users)
    return u

def set_user(chat_id: int, **updates):
    users = load_users()
    u = users.get(str(chat_id), DEFAULTS.copy())
    u.update(updates)
    users[str(chat_id)] = u
    save_users(users)

# ----------------- helpers -----------------
def card(title, body, footer=None):
    msg = f"✨ *{title}*\n\n{body}"
    if footer:
        msg += f"\n\n_{footer}_"
    return msg

def now_hm(tzname):
    tz = pytz.timezone(tzname)
    return datetime.now(tz).strftime("%H:%M")

# ----------------- sources -----------------
# Qur’an: AlQuranCloud random ayah (English)
QURAN_RANDOM = "https://api.alquran.cloud/v1/ayah/random/en.asad"

# Prayer times: AlAdhan timingsByCity
ALADHAN_BY_CITY = "https://api.aladhan.com/v1/timingsByCity"

def fetch_prayer_times(city, country, method):
    params = {"city": city, "country": country, "method": method}
    r = requests.get(ALADHAN_BY_CITY, params=params, timeout=15).json()
    t = r["data"]["timings"]
    def clean(x): return x.split(" ")[0].strip()
    return {
        "Fajr": clean(t["Fajr"]),
        "Dhuhr": clean(t["Dhuhr"]),
        "Asr": clean(t["Asr"]),
        "Maghrib": clean(t["Maghrib"]),
        "Isha": clean(t["Isha"]),
    }

def send_quran(chat_id):
    try:
        r = requests.get(QURAN_RANDOM, timeout=12).json()["data"]
        text = r["text"]
        ref = f"Qur’an {r['surah']['englishName']} {r['numberInSurah']}"
        bot.send_message(chat_id, card("Daily Qur’an Reminder", text, ref))
    except Exception:
        bot.send_message(chat_id, "📖 *Qur’an Reminder*\n\nCouldn’t fetch right now. Try again soon, in shā’ Allāh.")

# Hadith: curated authentic set (safe, no fake API)
HADITHS = [
    ("Actions are judged by intentions.", "Bukhari & Muslim"),
    ("Allah is gentle and loves gentleness in all matters.", "Muslim"),
    ("The best among you are those who learn the Qur’an and teach it.", "Bukhari"),
    ("Whoever believes in Allah and the Last Day should speak good or remain silent.", "Bukhari"),
]

def send_hadith(chat_id):
    text, src = random.choice(HADITHS)
    bot.send_message(chat_id, card("Hadith Reminder", f"*{text}*", src))

# ----------------- beginner Islam guide (commands) -----------------
ISLAM = card(
    "What is Islam?",
    "Islam means *submission to Allah* and worshipping Him alone.\n\n"
    "It teaches:\n"
    "• One God (Allah)\n"
    "• Muhammad ﷺ is His Messenger\n"
    "• Prayer, charity, fasting, good character",
    "Try /convert /pillars /belief /prayer"
)

CONVERT = card(
    "How to become Muslim",
    "Say the *Shahādah* with sincerity:\n\n"
    "Arabic: *Ashhadu an lā ilāha illa-llāh, wa ashhadu anna Muḥammadan rasūlu-llāh.*\n"
    "Meaning: *I testify none is worthy of worship except Allah, and Muhammad is the Messenger of Allah.*\n\n"
    "Then learn prayer step-by-step and keep good company.",
    "Next: /wudu then /prayer"
)

PILLARS = card(
    "The Five Pillars",
    "1) Shahādah\n2) Ṣalāh (5 daily prayers)\n3) Zakāh\n4) Fasting Ramadan\n5) Ḥajj (if able)"
)

BELIEF = card(
    "Core Beliefs (Īmān)",
    "Belief in:\n• Allah\n• Angels\n• Books\n• Messengers\n• Last Day\n• Divine Decree (Qadar)"
)

WUDU = card(
    "Wudū’ (Ablution) – simple steps",
    "1) Intention\n2) Wash hands\n3) Rinse mouth & nose\n4) Wash face\n5) Wash arms to elbows\n6) Wipe head\n7) Wash feet",
    "Ask: /prayer"
)

PRAYER = card(
    "Prayer basics (Ṣalāh)",
    "Muslims pray 5 times: Fajr, Dhuhr, Asr, Maghrib, Isha.\n\n"
    "Start small:\n• Learn Al-Fātiḥah\n• Learn basic movements\n• Pray on time as you learn",
    "Use /times to see today’s times"
)

HELP = card(
    "Commands",
    "🕋 *Reminders*\n"
    "/subscribe /unsubscribe\n"
    "/times\n/quran\n/hadith\n\n"
    "🌙 *Learn Islam*\n"
    "/islam /convert /pillars /belief\n"
    "/wudu /prayer\n\n"
    "⚙️ *Settings*\n"
    "/setcity Accra | Ghana\n"
    "/settz Africa/Accra\n"
    "/setmethod 2\n"
)

# ----------------- Telegram commands -----------------
@bot.message_handler(commands=["start"])
def cmd_start(m):
    get_user(m.chat.id)
    bot.reply_to(m, card("Gentle Islamic Reminder", "Assalamu ‘alaykum 🌿\n\nType /help to see commands."))

@bot.message_handler(commands=["help"])
def cmd_help(m): bot.reply_to(m, HELP)

@bot.message_handler(commands=["islam"])
def cmd_islam(m): bot.reply_to(m, ISLAM)

@bot.message_handler(commands=["convert"])
def cmd_convert(m): bot.reply_to(m, CONVERT)

@bot.message_handler(commands=["pillars"])
def cmd_pillars(m): bot.reply_to(m, PILLARS)

@bot.message_handler(commands=["belief"])
def cmd_belief(m): bot.reply_to(m, BELIEF)

@bot.message_handler(commands=["wudu"])
def cmd_wudu(m): bot.reply_to(m, WUDU)

@bot.message_handler(commands=["prayer"])
def cmd_prayer(m): bot.reply_to(m, PRAYER)

@bot.message_handler(commands=["quran"])
def cmd_quran(m): send_quran(m.chat.id)

@bot.message_handler(commands=["hadith"])
def cmd_hadith(m): send_hadith(m.chat.id)

@bot.message_handler(commands=["subscribe"])
def cmd_sub(m):
    set_user(m.chat.id, subscribed=True)
    bot.reply_to(m, "✅ Subscribed. You will receive reminders at exact prayer times (when hosted online 24/7).")

@bot.message_handler(commands=["unsubscribe"])
def cmd_unsub(m):
    set_user(m.chat.id, subscribed=False)
    bot.reply_to(m, "🛑 Unsubscribed. Scheduled reminders are off.")

@bot.message_handler(commands=["setcity"])
def cmd_setcity(m):
    text = m.text.replace("/setcity", "").strip()
    if "|" not in text:
        bot.reply_to(m, "Use: /setcity Accra | Ghana")
        return
    city, country = [x.strip() for x in text.split("|", 1)]
    set_user(m.chat.id, city=city, country=country)
    bot.reply_to(m, f"✅ Location updated: *{city}*, *{country}*")

@bot.message_handler(commands=["settz"])
def cmd_settz(m):
    tzname = m.text.replace("/settz", "").strip()
    try:
        pytz.timezone(tzname)
    except Exception:
        bot.reply_to(m, "❌ Invalid timezone. Example: /settz Africa/Accra")
        return
    set_user(m.chat.id, timezone=tzname)
    bot.reply_to(m, f"✅ Timezone set to: *{tzname}*")

@bot.message_handler(commands=["setmethod"])
def cmd_setmethod(m):
    v = m.text.replace("/setmethod", "").strip()
    if not v.isdigit():
        bot.reply_to(m, "Use: /setmethod 2")
        return
    set_user(m.chat.id, method=int(v))
    bot.reply_to(m, f"✅ Calculation method set to: *{v}*")

@bot.message_handler(commands=["times"])
def cmd_times(m):
    u = get_user(m.chat.id)
    try:
        times = fetch_prayer_times(u["city"], u["country"], u["method"])
        body = (
            f"*Fajr:* {times['Fajr']}\n"
            f"*Dhuhr:* {times['Dhuhr']}\n"
            f"*Asr:* {times['Asr']}\n"
            f"*Maghrib:* {times['Maghrib']}\n"
            f"*Isha:* {times['Isha']}\n"
        )
        bot.reply_to(m, card("Today’s Prayer Times", body, f"Timezone: {u['timezone']}"))
    except Exception:
        bot.reply_to(m, "⚠️ Could not fetch prayer times right now. Try again soon, in shā’ Allāh.")

# ✅ Unknown command handler
@bot.message_handler(func=lambda m: m.text and m.text.startswith("/"))
def unknown_command(m):
    bot.reply_to(m, "❌ No such command found.\n\nType /help to see available commands.")

# ----------------- exact-time scheduler loop -----------------
def scheduler_loop():
    sent = {}          # (chat_id, yyyy-mm-dd, prayer) -> True
    cached = {}        # chat_id -> {"date": today, "times": {...}}

    while True:
        users = load_users()
        today = str(date.today())

        for chat_id_str, u0 in users.items():
            chat_id = int(chat_id_str)
            u = {**DEFAULTS, **u0}
            if not u.get("subscribed", True):
                continue

            tzname = u["timezone"]
            hm = now_hm(tzname)

            cache = cached.get(chat_id)
            if not cache or cache["date"] != today:
                try:
                    times = fetch_prayer_times(u["city"], u["country"], u["method"])
                    cached[chat_id] = {"date": today, "times": times}
                except Exception:
                    continue

            times = cached[chat_id]["times"]

            schedule = {
                "Fajr": ("🌅 Fajr Reminder", "Time for Fajr. Begin your day with Allah."),
                "Dhuhr": ("☀️ Dhuhr Reminder", "Time for Dhuhr. Pause the dunya—return to Allah."),
                "Asr": ("🌤️ Asr Reminder", "Time for Asr. Ask Allah for steadfastness."),
                "Maghrib": ("🌇 Maghrib Reminder", "Time for Maghrib. Thank Allah for your day."),
                "Isha": ("🌙 Isha Reminder", "Time for Isha. End your day with worship and peace."),
            }

            for prayer, (title, body) in schedule.items():
                key = (chat_id, today, prayer)
                if hm == times[prayer] and not sent.get(key):
                    bot.send_message(chat_id, card(title, body))
                    # extra daily content after Maghrib (example)
                    if prayer == "Maghrib":
                        send_quran(chat_id)
                    sent[key] = True

            # Night reminder 30 minutes after Isha
            try:
                ih, im = map(int, times["Isha"].split(":"))
                night_mins = (ih * 60 + im + 30) % (24 * 60)
                night_hm = f"{night_mins // 60:02d}:{night_mins % 60:02d}"
                key = (chat_id, today, "Night")
                if hm == night_hm and not sent.get(key):
                    bot.send_message(chat_id, card("😴 Night Reminder", "Before sleeping: seek forgiveness, recite Ayat al-Kursi, and make du‘ā."))
                    send_hadith(chat_id)
                    sent[key] = True
            except Exception:
                pass

        time.sleep(20)

if __name__ == "__main__":
    print("🤖 Bot is running...")
    threading.Thread(target=scheduler_loop, daemon=True).start()
    bot.infinity_polling(timeout=60, long_polling_timeout=60)

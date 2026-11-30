import requests
import time
import os
from datetime import datetime

BOT_TOKEN = "8713309878:AAG3WlxUWINHC9ioMVBJCGgGndSl6bOSs6I"   
CHAT_ID   = "5688832303"   

# Cooldown: same alert baar baar na bheje (seconds)
last_sent_time = 0
COOLDOWN = 10  # 10 second me ek baar alert bhejega


def send_telegram_alert(message="🚨 Drone Detected!", image_path=None):
    """
    Telegram pe alert bhejega (text + optional image).
    Returns True agar successfully bheja, False agar fail ya cooldown.
    """
    global last_sent_time
    current_time = time.time()

    # ─── Configuration check ─────────────────────────────────────
    if not BOT_TOKEN or not CHAT_ID:
        print("⚠️  [Telegram] BOT_TOKEN ya CHAT_ID set nahi hai! "
              "telegram_alert.py me daalo.")
        return False

    # ─── Cooldown check - spam rokne ke liye ─────────────────────
    if current_time - last_sent_time < COOLDOWN:
        return False

    last_sent_time = current_time

    try:
        # ─── Text message bhejo ──────────────────────────────────
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        data = {
            "chat_id": CHAT_ID,
            "text": message,
            "parse_mode": "HTML"   # bold/italic HTML tags support
        }
        r = requests.post(url, data=data, timeout=5)

        if r.status_code != 200:
            print(f"❌ Telegram API Error: {r.status_code} - {r.text[:120]}")
            return False

        # ─── Agar image bhi bhejni ho ────────────────────────────
        if image_path and os.path.exists(image_path):
            url_photo = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
            with open(image_path, "rb") as photo:
                files = {"photo": photo}
                data = {
                    "chat_id": CHAT_ID,
                    "caption": f"UAV DETECTED! - {datetime.now().strftime('%H:%M:%S')}"
                }
                requests.post(url_photo, data=data, files=files, timeout=10)

        print("✅ Telegram alert sent!")
        return True

    except requests.exceptions.Timeout:
        print("❌ Telegram error: Request timeout (internet slow?)")
        return False
    except requests.exceptions.ConnectionError:
        print("❌ Telegram error: No internet connection")
        return False
    except Exception as e:
        print(f"❌ Telegram error: {e}")
        return False


# ═════════════════════════════════════════════════════════════════
#  STANDALONE TEST
#  Run this file directly to test Telegram setup:
#     python telegram_alert.py
# ═════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("🧪 Testing Telegram alert...")
    # Cooldown ko bypass karne ke liye reset
    last_sent_time = 0
    result = send_telegram_alert(
        message="✅ <b>Test Message</b>\nTelegram bot kaam kar raha hai! 🎉"
    )
    if result:
        print("\n🎯 SUCCESS! Apna Telegram check karo.")
    else:
        print("\n⚠️  FAILED! Token/Chat ID check karo.")
import hashlib
import re
import threading
import urllib.parse
import urllib.request
from datetime import date

from django.conf import settings
from django.db import connection
from django.utils import timezone


def norm_phone(s):
    d = re.sub(r"\D", "", s or "")
    return d[-9:] if d else ""


def notify(kind, text):
    from .models import Notification
    Notification.objects.create(kind=kind, text=text[:300])


def send_telegram(text):
    """True / False / None (sozlanmagan)."""
    token, chat = settings.TELEGRAM_BOT_TOKEN, settings.TELEGRAM_ADMIN_CHAT_ID
    if not token or not chat:
        return None
    try:
        data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
        urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=6).read()
        return True
    except Exception:
        return False


def telegram_async(text):
    def run():
        try:
            if send_telegram(text) is False:
                notify("telegram", "Telegram xabar yuborilmadi")
        finally:
            connection.close()
    threading.Thread(target=run, daemon=True).start()


def find_customer(phone="", telegram="", email=""):
    from .models import Customer
    c = None
    if email:
        c = Customer.objects.filter(email__iexact=email).first()
    if not c and telegram:
        c = Customer.objects.filter(telegram__iexact=telegram.lstrip("@")).first()
    if not c and norm_phone(phone):
        c = Customer.objects.filter(phone_norm=norm_phone(phone)).first()
    return c


def visitor_hash(request):
    ip = request.META.get("HTTP_X_FORWARDED_FOR", request.META.get("REMOTE_ADDR", "")).split(",")[0].strip()
    ua = request.META.get("HTTP_USER_AGENT", "")
    raw = f"{ip}|{ua}|{settings.SECRET_KEY}|{date.today().isoformat()}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def device_of(ua):
    ua = ua or ""
    if "iPad" in ua or "Tablet" in ua:
        return "tablet"
    return "mobile" if "Mobi" in ua or "Android" in ua else "desktop"


def abs_url(path):
    return settings.SITE_URL + path


def now():
    return timezone.now()

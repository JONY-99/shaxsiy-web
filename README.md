# Sardor Platform — shaxsiy raqamli platforma

Django + Django REST Framework + PostgreSQL (yoki SQLite) asosidagi shaxsiy sayt va boshqaruv platformasi.
Kodga kirmasdan **admin paneldan** boshqariladi. Sayt 3 tilda (uz / ru / en), dark/light rejimli.

> ⚠️ **Muhim:** bu loyiha men tomondan yozildi, lekin yozish paytida Django o‘rnatilmagan muhitda bo‘lganim sababli
> **ishga tushirib sinab ko‘rilmagan** (faqat Python sintaksisi va shablonlar balansi tekshirilgan).
> Birinchi ishga tushirishda kichik xatolar chiqishi mumkin — xato matnini yuborsangiz tuzatib beraman.

## 1. Ishga tushirish (kompyuteringizda)

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env              # Windows: copy .env.example .env
python manage.py makemigrations core
python manage.py migrate
python manage.py createsuperuser
python manage.py seed             # boshlang'ich kontent (profilingiz asosida)
python manage.py setup_roles      # Super Admin / Admin / Editor / Viewer rollari
python manage.py runserver
```

- Sayt: http://127.0.0.1:8000/  (avtomatik /uz/, /ru/, /en/ ga yo‘naltiradi)
- Admin: http://127.0.0.1:8000/admin/

`seed` buyruqi sayt, xizmatlar, loyihalar, sertifikatlar va namunaviy maqolani yaratadi — admin'da hammasini o‘zgartiring.

## 2. Nimalar bor (TZ bo‘yicha)

| TZ bo‘limi | Holat | Qayerda |
|---|---|---|
| Portfolio, 3 til, Dark/Light, loyihalar, sertifikatlar, buyurtma formasi, SEO | ✅ | public sayt |
| 17.1 Page Builder (slug, 3 til, cover, SEO, publish/draft, bloklar, tartib) | ✅ | Admin → Sahifalar (bloklar inline, `Tartib` raqami bilan) |
| 17.2 Navigation Manager (ichki menyu, tartib, yashirish, 3 til) | ✅ | Admin → Navigation Manager (`{lang}` belgisi: `/{lang}/blog/`) |
| 17.3 Blog (3 til, rich text, kategoriya, teg, cover, rejalashtirish, ko‘rishlar, SEO) | ✅ | Admin → Blog maqolalari; public `/uz/blog/` |
| 17.4 Services | ✅ | Admin → Xizmatlar |
| 18 Mini CRM: mijozlar bazasi, Sales Pipeline (8 bosqich), Kanban + drag-and-drop, Follow-up | ✅ | Admin → Mijozlar / Buyurtmalar; Kanban: `/panel/kanban/` |
| 19.1 Global Search | ✅ | admin bosh sahifasi / `/panel/search/` |
| 19.2 Notification Center | ✅ | yangi buyurtma, yangi mijoz, Telegram xatosi, backup xatosi, tizim muammosi |
| 19.3 Admin Activity Logs | ✅ (kim/nima/qachon/amal) | Admin → Log entries |
| 19.4 Content Versioning (ko‘rish, solishtirish, tiklash) | ✅ maqola, sahifa, loyiha uchun | Admin → Content Versioning |
| 19.5 Preview Mode | ✅ faqat staff uchun, haqiqiy dizaynda | maqola/sahifa/loyiha ro‘yxatidagi «Ko‘rish» |
| 19.6 Scheduled Publishing | ✅ `Rejalashtirilgan sana` — cron kerak emas | status=Published + kelajak sanasi |
| 20 Media Library (papka, qidiruv, nom o‘zgartirish, preview, hajm, ishlatilish soni, ishlatilmaganlar filtri, xavfsiz o‘chirish) | ✅ | Admin → Media Library |
| 21.1 SEO Manager (title, description, keywords, OG image, canonical, hreflang, robots) har til uchun | ✅ + sitemap.xml, robots.txt | har bir sahifa/loyiha/maqolada |
| 21.2 Analytics (haqiqiy ma’lumot, rozilik bilan) | ✅ | `/panel/analytics/` |
| 22 Backup (avto/qo‘lda, yuklab olish, sana/hajm, tiklash, log, tashqi nusxa, CSV/JSON eksport, import) | ✅ | pastga qarang |
| 23 RBAC (4 rol) + 2FA | ✅ | `setup_roles`; 2FA: `ENABLE_2FA=1` |
| 24 System Health | ✅ | `/panel/health/` |
| 25–27 Future / V2 / V3 | arxitektura tayyor | mijoz kabineti, booking va h.k. keyin |

## 3. Telegram bildirishnomalar
1. @BotFather orqali bot yarating, tokenni `.env` dagi `TELEGRAM_BOT_TOKEN` ga yozing.
2. Botga biror xabar yozing, so‘ng `https://api.telegram.org/bot<TOKEN>/getUpdates` dan `chat.id` ni oling → `TELEGRAM_ADMIN_CHAT_ID`.
3. Yangi buyurtma va backup xatosi Telegram'ga keladi. Yuborilmasa — Notification Center'da yozuv paydo bo‘ladi.

## 4. Backup va tiklash
```bash
python manage.py backup                       # backups/ ichida zip (DB + media)
python manage.py restore backups/xxx.zip --yes
python manage.py import_customers mijozlar.csv --dry-run   # ustunlar: name,phone,telegram,email,notes
```
- Admin bosh sahifasida «💾 Backup olish» tugmasi; ro‘yxat va yuklab olish: Admin → Backup va tiklash.
- Serverning o‘zida yagona nusxa bo‘lib qolmasligi uchun `.env` da `BACKUP_COPY_DIR` ni alohida diskka/sinxronlanadigan papkaga yo‘naltiring.
- Avtomatik backup (cron, har kuni 03:00): `0 3 * * * cd /yo/l && venv/bin/python manage.py backup --kind auto`
- Eksport: istalgan ro‘yxatda yozuvlarni belgilab «CSV / JSON ga eksport» amalini tanlang.

## 5. Rollar va 2FA
- `setup_roles` 4 ta guruh yaratadi. Foydalanuvchini admin'da **Staff status** ni yoqib, guruhga qo‘shing.
  Editor — loyiha/maqola/sahifa/media; Admin — + buyurtma, mijoz, xizmat, menyu; Viewer — faqat ko‘rish; Super Admin — hammasi.
- 2FA: `.env` da `ENABLE_2FA=1`. **Avval** `python manage.py shell` orqali o‘zingiz uchun TOTP qurilma yarating, aks holda admin'ga kira olmaysiz:
  ```python
  from django.contrib.auth import get_user_model
  from django_otp.plugins.otp_totp.models import TOTPDevice
  u = get_user_model().objects.get(username="admin"); d = TOTPDevice.objects.create(user=u, name="phone"); print(d.config_url)
  ```
  `config_url` ni QR kodga aylantirib Google Authenticator'ga qo‘shing.

## 6. Productionga chiqarish
1. `.env`: `DEBUG=0`, kuchli `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS=https://sizning-domen.uz`, `SITE_URL=https://sizning-domen.uz`, PostgreSQL (`DB_*`), `SSL_REDIRECT=1`.
2. `python manage.py collectstatic --noinput`
3. `gunicorn config.wsgi:application --bind 127.0.0.1:8000` (systemd xizmati sifatida) + Nginx.
4. Nginx'da `/media/` ni `media/` papkasidan bering (static fayllarni WhiteNoise beradi).

## 7. Cheklovlar (halol ro‘yxat)
- Frontend **React emas**, Django shablonlari + oddiy JS (SEO uchun yaxshi va Node kerak emas). Keyinchalik React'ga o‘tkazish uchun REST API tayyor: `/api/projects/`, `/api/articles/`, `/api/services/`, `/api/certificates/`, `/api/pages/<slug>/`, `POST /api/orders/` (`?lang=uz|ru|en`).
- Page Builder bloklarida tartib «Tartib» raqami bilan (sudrab tashlash yo‘q); Kanban'da sudrab tashlash bor.
- Media Library: ishlatilish soni faqat «Rasm» maydonlari bo‘yicha hisoblanadi (matn ichiga qo‘lda qo‘yilgan rasmlar hisobga olinmaydi).
- Content Versioning: maqola, sahifa va loyiha uchun (oxirgi 30 ta versiya).
- Analytics: unikal tashrif buyuruvchi — kunlik anonim hash; faqat foydalanuvchi roziligi bilan yig‘iladi.
- Import: faqat mijozlar (CSV). Tiklash — buyruq qatori orqali (xavfsizlik uchun).

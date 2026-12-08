from datetime import date

from django.core.management.base import BaseCommand

from core.models import Article, Category, Certificate, Project, Service, SiteSettings, TimelineItem


def t(uz, ru, en, base):
    return {f"{base}_uz": uz, f"{base}_ru": ru, f"{base}_en": en}


class Command(BaseCommand):
    help = "Boshlang'ich kontent (Sardor Karimjonov profili) bilan to'ldiradi. Admin'da hammasini o'zgartirish mumkin."

    def handle(self, *args, **o):
        ss = SiteSettings.get()
        for k, v in {
            **t("Backend dasturchi · Python / Django", "Backend-разработчик · Python / Django", "Backend Developer · Python / Django", "role"),
            **t("Python/Django’da veb-tizimlar, Telegram botlar va API yarataman. Toza arxitektura va ishonchli kod tarafdoriman.",
                "Создаю веб-системы, Telegram-ботов и API на Python/Django. За чистую архитектуру и надёжный код.",
                "I build web systems, Telegram bots and APIs with Python/Django. Clean architecture, reliable code.", "hero"),
            **t("Toshkentda yashayman. Real loyihalar ustida backend dasturchi sifatida ishlayman va junior lavozimda jamoaga qo‘shilishni xohlayman. Avval kassir, operator, mehmonxona reseptioni, kuryer va shaxsiy yordamchi bo‘lib ishlaganman — mijoz bilan muloqot qilishni yaxshi bilaman.",
                "Живу в Ташкенте. Работаю над реальными проектами как backend-разработчик и ищу позицию junior в команде. Раньше работал кассиром, оператором, на ресепшене отеля, курьером и личным ассистентом — умею общаться с клиентами.",
                "Based in Tashkent. I work on real projects as a backend developer and I’m looking for a junior role on a team. I previously worked as a cashier, operator, hotel receptionist, courier and personal assistant, so I’m comfortable working with clients.", "about"),
        }.items():
            setattr(ss, k, v)
        ss.full_name, ss.site_name = "Sardor Karimjonov", "Sardor Karimjonov"
        ss.skills = "Python, Django, PostgreSQL, SQL, Telegram bots, aiogram, DDD, Git, QA"
        ss.phone, ss.email, ss.github, ss.location = "+998 90 001 01 99", "s.karimjonov99@gmail.com", "https://github.com/JONY-99", "Toshkent, O‘zbekiston"
        ss.save()

        services = [
            ("🌐", "Web development", "Veb-sayt va veb-ilovalar", "Веб-сайты и веб-приложения", "Websites and web apps"),
            ("🤖", "Telegram bot development", "Telegram botlar yaratish", "Разработка Telegram-ботов", "Telegram bot development"),
            ("🔌", "Backend / API development", "Django asosida backend va API", "Backend и API на Django", "Django backend and APIs"),
            ("📊", "CRM va Admin panel", "Admin panel va mini CRM tizimlar", "Админ-панели и мини-CRM", "Admin panels and mini CRMs"),
            ("🧩", "Custom software solutions", "Buyurtma asosida dasturiy yechimlar", "Индивидуальные программные решения", "Custom software solutions"),
        ]
        for i, (ic, title, uz, ru, en) in enumerate(services):
            Service.objects.update_or_create(title_uz=title, defaults=dict(
                icon=ic, status="published", order=i, title_ru=title, title_en=title,
                description_uz=uz, description_ru=ru, description_en=en))

        projects = [
            ("megaparktaxi", "megaparktaxi.uz", "https://megaparktaxi.uz", True, "Django, PostgreSQL",
             "Taksopark ma’lumot va hamkorlik platformasi.", "Платформа информации и партнёрства для таксопарка.", "Taxi park information and partnership platform."),
            ("cristal-clean", "cristal-clean.uz", "https://cristal-clean.uz", True, "Django, PostgreSQL",
             "Tozalash xizmati kompaniyasi sayti.", "Сайт клининговой компании.", "Website for a cleaning services company."),
            ("online-market", "Online Market", "", False, "Django, DDD, PostgreSQL",
             "DDD arxitekturali Django e-commerce backend.", "E-commerce backend на Django (DDD).", "DDD-architected Django e-commerce backend."),
            ("bank-ddd", "Bank DDD", "", False, "Python, DDD",
             "Bank domeni: Accounts bounded context.", "Банковский домен: Accounts bounded context.", "Banking domain: Accounts bounded context."),
            ("uzum-btp-bot", "Uzum BTP Attendance Bot", "", False, "aiogram 3, PostgreSQL, Google Sheets",
             "Telegram davomat boti: PostgreSQL, Google Sheets va Excel hisobotlari.", "Telegram-бот посещаемости: PostgreSQL, Google Sheets и Excel.", "Telegram attendance bot with PostgreSQL, Google Sheets and Excel reports."),
            ("dars-tahlili", "Dars tahlili tizimi", "", False, "Python, Telegram bot",
             "Maktab uchun dars tahlili: mezonlar bo‘yicha baholash, avtomatik xulosa, arxiv.", "Анализ уроков для школ: оценка по критериям, авто-выводы, архив.", "Lesson observation system for schools: scoring, auto summaries, archive."),
        ]
        for i, (slug, title, url, live, tech, uz, ru, en) in enumerate(projects):
            Project.objects.update_or_create(slug=slug, defaults=dict(
                title_uz=title, title_ru=title, title_en=title, url=url, is_online=live, tech=tech,
                summary_uz=uz, summary_ru=ru, summary_en=en, description_uz=f"<p>{uz}</p>",
                description_ru=f"<p>{ru}</p>", description_en=f"<p>{en}</p>", status="published", order=i))

        certs = [
            ("Tech Academy sertifikati", "Сертификат Tech Academy", "Tech Academy certificate", "Bobir Akilkhanov Tech Academy", None, "80/100",
             "9 oylik fullstack Python kursi.", "9-месячный курс fullstack Python.", "9-month fullstack Python course."),
            ("Ilmiy maqola va “ILM-FAN A’LOCHISI” medali", "Научная статья и медаль «ILM-FAN A’LOCHISI»", "Research paper and “ILM-FAN A’LOCHISI” medal", "", date(2025, 12, 7), "",
             "Masofaviy ta’limda Face ID asosida autentifikatsiya va qatnashuvni monitoring qilish modellari tahlili.",
             "Анализ моделей аутентификации по Face ID и мониторинга посещаемости в дистанционном обучении.",
             "Analysis of Face ID authentication and attendance monitoring models in distance learning."),
            ("QA tajribasi: ChilikApp", "Опыт QA: ChilikApp", "QA experience: ChilikApp", "Chilik", None, "",
             "Mobil ilovada 3 ta funksional xatolik topilgan.", "Найдено 3 функциональных бага в мобильном приложении.", "Found 3 functional bugs in the mobile app."),
        ]
        for i, (u, r, e, issuer, d, score, tu, tr_, te) in enumerate(certs):
            Certificate.objects.update_or_create(title_uz=u, defaults=dict(
                title_ru=r, title_en=e, issuer=issuer, date=d, score=score, text_uz=tu, text_ru=tr_, text_en=te,
                status="published", order=i))

        TimelineItem.objects.all().delete()
        TimelineItem.objects.create(kind="edu", order=0, place="Toshkent Iqtisodiyot va Pedagogika Universiteti", period="3-kurs",
                                    title_uz="Kompyuter injiniringi (sirtqi)", title_ru="Компьютерная инженерия (заочно)", title_en="Computer engineering (part-time)")
        TimelineItem.objects.create(kind="course", order=1, place="Bobir Akilkhanov Tech Academy", period="9 oy",
                                    title_uz="Fullstack Python kursi", title_ru="Курс fullstack Python", title_en="Fullstack Python course")

        cat, _ = Category.objects.get_or_create(slug="news", defaults=dict(name_uz="Yangiliklar", name_ru="Новости", name_en="News"))
        Article.objects.get_or_create(slug="salom", defaults=dict(
            title_uz="Yangi saytim ishga tushdi", title_ru="Мой новый сайт запущен", title_en="My new site is live",
            excerpt_uz="Bu sayt admin paneldan to‘liq boshqariladi.", excerpt_ru="Этот сайт полностью управляется из админ-панели.",
            excerpt_en="This site is fully managed from the admin panel.",
            body_uz="<p>Bu birinchi maqola. Admin panelda tahrirlang yoki o‘chiring.</p>",
            body_ru="<p>Это первая статья. Измените или удалите её в админ-панели.</p>",
            body_en="<p>This is the first post. Edit or delete it in the admin panel.</p>",
            category=cat, status="published"))
        self.stdout.write(self.style.SUCCESS("Tayyor. /uz/ sahifasini oching."))

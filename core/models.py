import difflib
import os

from django.apps import apps
from django.core import serializers
from django.db import models
from django.db.models import Q
from django.utils import timezone
from tinymce.models import HTMLField

LANGS = ("uz", "ru", "en")
STATUS = [("draft", "Draft"), ("published", "Published"), ("archived", "Arxiv")]
STAGES = [
    ("new", "New Lead"), ("contacted", "Contacted"), ("discussion", "Discussion"),
    ("proposal", "Proposal Sent"), ("negotiation", "Negotiation"),
    ("progress", "In Progress"), ("completed", "Completed"), ("rejected", "Rejected"),
]


def L(base):
    """('title_uz','title_ru','title_en') — admin fieldsetlari uchun."""
    return tuple(f"{base}_{l}" for l in LANGS)


def tri(field_cls, base, req=False, **kw):
    """Bitta maydonni 3 tilda yaratadi: base_uz, base_ru, base_en."""
    out = {}
    for l in LANGS:
        k = dict(kw)
        k["blank"] = not (req and l == "uz")
        k["verbose_name"] = f"{base.replace('_', ' ').capitalize()} ({l.upper()})"
        out[f"{base}_{l}"] = field_cls(**k)
    return out


class Tr:
    def tr(self, name, lang="uz"):
        return getattr(self, f"{name}_{lang}", "") or getattr(self, f"{name}_uz", "") or ""


# ---------------------------------------------------------------- Media Library
class MediaFile(models.Model):
    file = models.FileField("Fayl", upload_to="library/%Y/%m/")
    name = models.CharField("Nomi", max_length=200, blank=True)
    folder = models.CharField("Papka", max_length=100, default="general")
    alt = models.CharField("Alt matn", max_length=200, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]
        verbose_name = "Media fayl"
        verbose_name_plural = "Media Library"

    def __str__(self):
        return f"{self.folder}/{self.name}"

    def save(self, *a, **k):
        if not self.name and self.file:
            self.name = os.path.basename(self.file.name)
        super().save(*a, **k)

    @property
    def size_kb(self):
        try:
            return self.file.size // 1024
        except Exception:
            return 0

    @property
    def is_image(self):
        return self.file.name.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"))

    def usages(self):
        """Bu fayl nechta kontentda ishlatilgan (FK bog'lanishlar bo'yicha)."""
        n = 0
        for rel in self._meta.related_objects:
            n += getattr(self, rel.get_accessor_name()).count()
        return n


def media_fk(related):
    return models.ForeignKey(MediaFile, null=True, blank=True, on_delete=models.PROTECT,
                             related_name=related, verbose_name="Rasm (Media Library)")


# ---------------------------------------------------------------- Abstract bases
class PubQuerySet(models.QuerySet):
    def live(self):
        return self.filter(status="published").filter(
            Q(publish_at__isnull=True) | Q(publish_at__lte=timezone.now()))


class Publishable(models.Model):
    status = models.CharField("Holati", max_length=10, choices=STATUS, default="draft")
    publish_at = models.DateTimeField(
        "Rejalashtirilgan sana", null=True, blank=True,
        help_text="Kelajakdagi sana qo'ysangiz va holat Published bo'lsa, o'sha vaqtda avtomatik e'lon qilinadi.")
    order = models.PositiveIntegerField("Tartib", default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    objects = PubQuerySet.as_manager()

    class Meta:
        abstract = True

    @property
    def is_live(self):
        return self.status == "published" and (self.publish_at is None or self.publish_at <= timezone.now())


class SEO(models.Model):
    locals().update(tri(models.CharField, "meta_title", max_length=70))
    locals().update(tri(models.CharField, "meta_description", max_length=170))
    keywords = models.CharField(max_length=250, blank=True)
    og_image = models.ForeignKey(MediaFile, null=True, blank=True, on_delete=models.PROTECT,
                                 related_name="%(class)s_og", verbose_name="Open Graph rasmi")
    canonical_url = models.URLField(blank=True)
    noindex = models.BooleanField("Robots: noindex", default=False)

    class Meta:
        abstract = True


# ---------------------------------------------------------------- Site settings
class SiteSettings(Tr, models.Model):
    full_name = models.CharField(max_length=120, default="Sardor Karimjonov")
    locals().update(tri(models.CharField, "role", max_length=160))
    locals().update(tri(models.TextField, "hero"))
    locals().update(tri(models.TextField, "about"))
    skills = models.CharField(max_length=400, blank=True, help_text="Vergul bilan ajrating")
    avatar = media_fk("settings_avatar")
    phone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    telegram = models.CharField(max_length=80, blank=True, help_text="@username")
    github = models.URLField(blank=True)
    linkedin = models.URLField(blank=True)
    location = models.CharField(max_length=100, blank=True)
    site_name = models.CharField(max_length=80, default="Sardor Karimjonov")
    default_og_image = media_fk("settings_og")

    class Meta:
        verbose_name = "Sayt sozlamalari"
        verbose_name_plural = "Sayt sozlamalari"

    def __str__(self):
        return "Sayt sozlamalari"

    @classmethod
    def get(cls):
        return cls.objects.first() or cls.objects.create()


class TimelineItem(Tr, models.Model):
    KINDS = [("edu", "Ta'lim"), ("course", "Kurs"), ("work", "Tajriba")]
    kind = models.CharField(max_length=10, choices=KINDS, default="edu")
    locals().update(tri(models.CharField, "title", req=True, max_length=200))
    place = models.CharField(max_length=200, blank=True)
    period = models.CharField(max_length=60, blank=True)
    locals().update(tri(models.TextField, "text"))
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order"]
        verbose_name = "Ta'lim / tajriba"
        verbose_name_plural = "Ta'lim va tajriba"

    def __str__(self):
        return self.title_uz


# ---------------------------------------------------------------- Content
class Service(Tr, Publishable):
    icon = models.CharField(max_length=8, default="⚙️", help_text="Emoji yoki belgi")
    locals().update(tri(models.CharField, "title", req=True, max_length=150))
    locals().update(tri(models.TextField, "description"))
    locals().update(tri(models.TextField, "benefits", help_text="Har bir afzallik yangi qatordan"))
    image = media_fk("service_images")
    price_from = models.CharField("Taxminiy narx (ixtiyoriy)", max_length=60, blank=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Xizmat"
        verbose_name_plural = "Xizmatlar"

    def __str__(self):
        return self.title_uz


class Project(Tr, Publishable, SEO):
    slug = models.SlugField(unique=True)
    locals().update(tri(models.CharField, "title", req=True, max_length=200))
    locals().update(tri(models.CharField, "summary", max_length=300))
    locals().update(tri(HTMLField, "description"))
    cover = media_fk("project_covers")
    url = models.URLField("Sayt havolasi", blank=True)
    repo_url = models.URLField("Repository", blank=True)
    tech = models.CharField(max_length=250, blank=True, help_text="Vergul bilan: Django, PostgreSQL")
    featured = models.BooleanField("Asosiy sahifada", default=True)
    is_online = models.BooleanField("Hozir ishlab turibdi (live)", default=False)
    views = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name = "Loyiha"
        verbose_name_plural = "Loyihalar"

    def __str__(self):
        return self.title_uz


class Certificate(Tr, Publishable):
    locals().update(tri(models.CharField, "title", req=True, max_length=200))
    issuer = models.CharField(max_length=200, blank=True)
    date = models.DateField(null=True, blank=True)
    score = models.CharField(max_length=40, blank=True)
    locals().update(tri(models.TextField, "text"))
    image = media_fk("certificate_images")

    class Meta:
        ordering = ["order", "-date"]
        verbose_name = "Sertifikat / yutuq"
        verbose_name_plural = "Sertifikatlar va yutuqlar"

    def __str__(self):
        return self.title_uz


class Page(Tr, Publishable, SEO):
    slug = models.SlugField(unique=True)
    locals().update(tri(models.CharField, "title", req=True, max_length=200))
    locals().update(tri(HTMLField, "content"))
    cover = media_fk("page_covers")
    show_in_menu = models.BooleanField(default=False)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Sahifa"
        verbose_name_plural = "Sahifalar (Page Builder)"

    def __str__(self):
        return self.title_uz


class PageBlock(Tr, models.Model):
    TYPES = [("text", "Matn"), ("image", "Rasm"), ("cta", "Tugmali blok (CTA)"), ("html", "HTML")]
    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name="blocks")
    kind = models.CharField(max_length=10, choices=TYPES, default="text")
    locals().update(tri(models.CharField, "title", max_length=200))
    locals().update(tri(HTMLField, "body"))
    image = media_fk("block_images")
    button_url = models.CharField(max_length=300, blank=True)
    locals().update(tri(models.CharField, "button_text", max_length=80))
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Blok"
        verbose_name_plural = "Bloklar"


class MenuItem(Tr, models.Model):
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="children")
    locals().update(tri(models.CharField, "title", req=True, max_length=80))
    url = models.CharField(max_length=300, help_text="Masalan: /{lang}/#about yoki /{lang}/blog/ yoki https://...")
    order = models.PositiveIntegerField(default=0)
    visible = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Menyu"
        verbose_name_plural = "Navigation Manager"

    def __str__(self):
        return self.title_uz


class Category(Tr, models.Model):
    slug = models.SlugField(unique=True)
    locals().update(tri(models.CharField, "name", req=True, max_length=80))

    class Meta:
        verbose_name = "Kategoriya"
        verbose_name_plural = "Kategoriyalar"

    def __str__(self):
        return self.name_uz


class Tag(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=60)

    class Meta:
        verbose_name = "Teg"
        verbose_name_plural = "Teglar"

    def __str__(self):
        return self.name


class Article(Tr, Publishable, SEO):
    slug = models.SlugField(unique=True)
    locals().update(tri(models.CharField, "title", req=True, max_length=220))
    locals().update(tri(models.TextField, "excerpt"))
    locals().update(tri(HTMLField, "body"))
    cover = media_fk("article_covers")
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL)
    tags = models.ManyToManyField(Tag, blank=True)
    views = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        ordering = ["-publish_at", "-created_at"]
        verbose_name = "Maqola"
        verbose_name_plural = "Blog maqolalari"

    def __str__(self):
        return self.title_uz

    @property
    def date(self):
        return self.publish_at or self.created_at


# ---------------------------------------------------------------- Mini CRM
class Customer(models.Model):
    name = models.CharField("Ism", max_length=150)
    phone = models.CharField(max_length=40, blank=True)
    phone_norm = models.CharField(max_length=20, blank=True, db_index=True, editable=False)
    telegram = models.CharField(max_length=80, blank=True)
    email = models.EmailField(blank=True)
    notes = models.TextField("Izohlar", blank=True)
    first_contact = models.DateTimeField("Birinchi murojaat", auto_now_add=True)
    last_contact = models.DateTimeField("Oxirgi bog'lanish", null=True, blank=True)

    class Meta:
        ordering = ["-first_contact"]
        verbose_name = "Mijoz"
        verbose_name_plural = "Mijozlar bazasi"

    def __str__(self):
        return self.name

    def save(self, *a, **k):
        from .utils import norm_phone
        self.phone_norm = norm_phone(self.phone)
        self.telegram = self.telegram.lstrip("@").strip()
        super().save(*a, **k)


class Order(models.Model):
    customer = models.ForeignKey(Customer, null=True, on_delete=models.SET_NULL, related_name="orders")
    service = models.ForeignKey(Service, null=True, blank=True, on_delete=models.SET_NULL, related_name="orders")
    message = models.TextField("Xabar", blank=True)
    stage = models.CharField("Bosqich", max_length=12, choices=STAGES, default="new", db_index=True)
    lang = models.CharField(max_length=2, default="uz")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Buyurtma"
        verbose_name_plural = "Buyurtmalar (Sales Pipeline)"

    def __str__(self):
        return f"#{self.pk} {self.customer}"


class FollowUp(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="followups")
    order = models.ForeignKey(Order, null=True, blank=True, on_delete=models.SET_NULL)
    due_at = models.DateTimeField("Eslatma sanasi va vaqti")
    note = models.CharField("Izoh", max_length=300, blank=True)
    done = models.BooleanField("Bajarildi", default=False)

    class Meta:
        ordering = ["done", "due_at"]
        verbose_name = "Eslatma"
        verbose_name_plural = "Follow-up eslatmalar"

    def __str__(self):
        return f"{self.customer} — {self.due_at:%d.%m.%Y %H:%M}"


class Notification(models.Model):
    kind = models.CharField(max_length=30)
    text = models.CharField(max_length=300)
    is_read = models.BooleanField("O'qilgan", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["is_read", "-created_at"]
        verbose_name = "Bildirishnoma"
        verbose_name_plural = "Notification Center"

    def __str__(self):
        return self.text


# ---------------------------------------------------------------- Analytics / versioning / backup
class PageView(models.Model):
    path = models.CharField(max_length=300, db_index=True)
    lang = models.CharField(max_length=2, blank=True)
    device = models.CharField(max_length=10, blank=True)
    visitor = models.CharField(max_length=32, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Tashrif"
        verbose_name_plural = "Tashriflar (xom ma'lumot)"


class ContentVersion(models.Model):
    model_label = models.CharField(max_length=100)
    object_id = models.PositiveIntegerField()
    snapshot = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Versiya"
        verbose_name_plural = "Content Versioning"

    def __str__(self):
        return f"{self.model_label}#{self.object_id} — {self.created_at:%d.%m.%Y %H:%M}"

    def current_json(self):
        obj = apps.get_model(self.model_label).objects.filter(pk=self.object_id).first()
        return serializers.serialize("json", [obj], indent=1) if obj else ""

    def diff(self):
        return list(difflib.unified_diff(self.snapshot.splitlines(), self.current_json().splitlines(),
                                         "versiya", "hozirgi", lineterm=""))

    def restore(self):
        for o in serializers.deserialize("json", self.snapshot):
            o.save()


class BackupLog(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    kind = models.CharField(max_length=10, default="manual")
    ok = models.BooleanField(default=True)
    file = models.CharField(max_length=300, blank=True)
    size = models.BigIntegerField(default=0)
    message = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Backup"
        verbose_name_plural = "Backup va tiklash"

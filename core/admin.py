import csv

from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin.models import LogEntry
from django.core import serializers
from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html

from .models import (L, Article, BackupLog, Category, Certificate, ContentVersion, Customer, FollowUp,
                     MediaFile, MenuItem, Notification, Order, Page, PageBlock, PageView, Project,
                     Service, SiteSettings, Tag, TimelineItem)

if settings.ENABLE_2FA:
    from django_otp.admin import OTPAdminSite
    admin.site.__class__ = OTPAdminSite

admin.site.site_header = "Sardor Platform — boshqaruv"
admin.site.site_title = "Sardor Platform"
admin.site.index_title = "Boshqaruv paneli"

SEO_FS = ("SEO", {"classes": ("collapse",), "fields": (
    *L("meta_title"), *L("meta_description"), "keywords", "og_image", "canonical_url", "noindex")})
STATE_FS = ("Holat va nashr", {"fields": ("status", "publish_at", "order")})


# ---------------------------------------------------------------- eksport
@admin.action(description="CSV ga eksport")
def export_csv(modeladmin, request, qs):
    meta = modeladmin.model._meta
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{meta.model_name}.csv"'
    resp.write("\ufeff")
    w = csv.writer(resp)
    w.writerow([f.name for f in meta.fields])
    for o in qs:
        w.writerow([getattr(o, f.attname) for f in meta.fields])
    return resp


@admin.action(description="JSON ga eksport")
def export_json(modeladmin, request, qs):
    resp = HttpResponse(serializers.serialize("json", qs, indent=1), content_type="application/json")
    resp["Content-Disposition"] = f'attachment; filename="{modeladmin.model._meta.model_name}.json"'
    return resp


def _set_status(status):
    def act(modeladmin, request, qs):
        n = qs.update(status=status)
        messages.success(request, f"{n} ta yozuv: {status}")
    act.short_description = f"Holatni «{status}» qilish"
    act.__name__ = f"set_{status}"
    return act


class PubAdmin(admin.ModelAdmin):
    list_filter = ("status",)
    save_on_top = True
    actions = [_set_status("published"), _set_status("draft"), _set_status("archived"), export_csv, export_json]

    @admin.display(description="Preview")
    def preview(self, obj):
        kind = self.model._meta.model_name
        if kind in ("article", "page", "project") and obj.pk:
            return format_html('<a href="{}" target="_blank">Ko‘rish</a>', reverse("preview", args=[kind, obj.slug]))
        return "—"


# ---------------------------------------------------------------- sozlamalar / kontent
@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    autocomplete_fields = ("avatar", "default_og_image")
    fieldsets = [
        ("Shaxsiy", {"fields": ("full_name", "site_name", *L("role"), "avatar", "skills")}),
        ("Matnlar", {"fields": (*L("hero"), *L("about"))}),
        ("Aloqa", {"fields": ("phone", "email", "telegram", "github", "linkedin", "location")}),
        ("SEO", {"fields": ("default_og_image",)}),
    ]

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(TimelineItem)
class TimelineAdmin(admin.ModelAdmin):
    list_display = ("title_uz", "kind", "place", "period", "order")
    list_editable = ("order",)
    list_filter = ("kind",)


@admin.register(Service)
class ServiceAdmin(PubAdmin):
    list_display = ("icon", "title_uz", "price_from", "status", "order")
    list_display_links = ("title_uz",)
    list_editable = ("order",)
    autocomplete_fields = ("image",)
    fieldsets = [("Asosiy", {"fields": ("icon", *L("title"), *L("description"), *L("benefits"), "image", "price_from")}),
                 STATE_FS]


@admin.register(Project)
class ProjectAdmin(PubAdmin):
    list_display = ("title_uz", "is_online", "featured", "status", "views", "order", "preview")
    list_editable = ("order",)
    search_fields = ("title_uz", "title_en", "slug", "tech")
    prepopulated_fields = {"slug": ("title_uz",)}
    autocomplete_fields = ("cover", "og_image")
    fieldsets = [
        ("Asosiy", {"fields": ("slug", *L("title"), *L("summary"), "cover", "url", "repo_url", "tech", "featured", "is_online")}),
        ("Tavsif", {"fields": L("description")}), STATE_FS, SEO_FS]


@admin.register(Certificate)
class CertificateAdmin(PubAdmin):
    list_display = ("title_uz", "issuer", "date", "score", "status")
    search_fields = ("title_uz", "issuer")
    autocomplete_fields = ("image",)
    fieldsets = [("Asosiy", {"fields": (*L("title"), "issuer", "date", "score", *L("text"), "image")}), STATE_FS]


class PageBlockInline(admin.StackedInline):
    model = PageBlock
    extra = 0
    ordering = ("order",)
    autocomplete_fields = ("image",)
    fields = ("kind", "order", *L("title"), *L("body"), "image", "button_url", *L("button_text"))


@admin.register(Page)
class PageAdmin(PubAdmin):
    list_display = ("title_uz", "slug", "show_in_menu", "status", "order", "updated_at", "preview")
    list_editable = ("order",)
    search_fields = ("title_uz", "slug")
    prepopulated_fields = {"slug": ("title_uz",)}
    autocomplete_fields = ("cover", "og_image")
    inlines = [PageBlockInline]
    fieldsets = [("Asosiy", {"fields": ("slug", *L("title"), "cover", "show_in_menu")}),
                 ("Asosiy matn", {"classes": ("collapse",), "fields": L("content")}), STATE_FS, SEO_FS]


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ("title_uz", "title_ru", "title_en", "url", "parent", "order", "visible")
    list_editable = ("order", "visible")
    fields = ("parent", *L("title"), "url", "order", "visible")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name_uz", "slug")
    prepopulated_fields = {"slug": ("name_uz",)}
    fields = ("slug", *L("name"))


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Article)
class ArticleAdmin(PubAdmin):
    list_display = ("title_uz", "category", "status", "publish_at", "views", "preview")
    list_filter = ("status", "category", "tags")
    search_fields = ("title_uz", "title_ru", "title_en", "slug")
    prepopulated_fields = {"slug": ("title_uz",)}
    autocomplete_fields = ("cover", "og_image")
    filter_horizontal = ("tags",)
    date_hierarchy = "created_at"
    fieldsets = [
        ("Asosiy", {"fields": ("slug", *L("title"), *L("excerpt"), "cover", "category", "tags")}),
        ("Matn (UZ)", {"fields": ("body_uz",)}), ("Matn (RU)", {"classes": ("collapse",), "fields": ("body_ru",)}),
        ("Matn (EN)", {"classes": ("collapse",), "fields": ("body_en",)}), STATE_FS, SEO_FS]


# ---------------------------------------------------------------- Media Library
class UnusedFilter(admin.SimpleListFilter):
    title = "ishlatilishi"
    parameter_name = "used"

    def lookups(self, request, model_admin):
        return [("no", "Ishlatilmayotgan"), ("yes", "Ishlatilayotgan")]

    def queryset(self, request, qs):
        if self.value() in ("no", "yes"):
            want_unused = self.value() == "no"
            ids = [m.pk for m in qs if (m.usages() == 0) == want_unused]
            return qs.filter(pk__in=ids)
        return qs


@admin.register(MediaFile)
class MediaFileAdmin(admin.ModelAdmin):
    list_display = ("thumb", "name", "folder", "size_kb", "usage", "uploaded_at")
    list_display_links = ("thumb",)
    list_editable = ("name", "folder")
    list_filter = ("folder", UnusedFilter)
    search_fields = ("name", "folder", "alt")
    fields = ("file", "name", "folder", "alt")

    @admin.display(description="Preview")
    def thumb(self, obj):
        if obj.is_image:
            return format_html('<img src="{}" style="height:44px;border-radius:6px">', obj.file.url)
        return "📄"

    @admin.display(description="Ishlatilgan (soni)")
    def usage(self, obj):
        return obj.usages()


# ---------------------------------------------------------------- CRM
class OrderInline(admin.TabularInline):
    model = Order
    extra = 0
    fields = ("service", "stage", "message", "created_at")
    readonly_fields = ("created_at",)


class FollowUpInline(admin.TabularInline):
    model = FollowUp
    extra = 0
    fields = ("due_at", "note", "done")


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "telegram", "email", "orders_count", "first_contact", "last_contact")
    search_fields = ("name", "phone", "telegram", "email", "notes")
    inlines = [OrderInline, FollowUpInline]
    actions = [export_csv, export_json]
    date_hierarchy = "first_contact"

    @admin.display(description="Murojaatlar")
    def orders_count(self, obj):
        return obj.orders.count()


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "service", "stage", "created_at")
    list_editable = ("stage",)
    list_filter = ("stage", "service")
    search_fields = ("customer__name", "customer__phone", "message")
    actions = [export_csv, export_json]
    date_hierarchy = "created_at"


@admin.register(FollowUp)
class FollowUpAdmin(admin.ModelAdmin):
    list_display = ("due_at", "customer", "note", "done")
    list_editable = ("done",)
    list_filter = ("done",)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("created_at", "kind", "text", "is_read")
    list_filter = ("is_read", "kind")
    actions = ["mark_read", "mark_unread"]

    @admin.action(description="O‘qilgan deb belgilash")
    def mark_read(self, request, qs):
        qs.update(is_read=True)

    @admin.action(description="O‘qilmagan deb belgilash")
    def mark_unread(self, request, qs):
        qs.update(is_read=False)


# ---------------------------------------------------------------- loglar, versiyalar, backup
class ReadOnly(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(LogEntry)
class ActivityLogAdmin(ReadOnly):
    list_display = ("action_time", "user", "content_type", "object_repr", "action_flag", "change_message")
    list_filter = ("action_flag", "user", "content_type")
    search_fields = ("object_repr", "change_message")
    date_hierarchy = "action_time"

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ContentVersion)
class ContentVersionAdmin(admin.ModelAdmin):
    list_display = ("model_label", "object_id", "created_at")
    list_filter = ("model_label",)
    fields = ("model_label", "object_id", "created_at", "diff_view")
    readonly_fields = fields
    actions = ["restore_version"]

    def has_add_permission(self, request):
        return False

    @admin.display(description="Hozirgi holat bilan farq (− eski, + hozirgi)")
    def diff_view(self, obj):
        return format_html('<pre style="white-space:pre-wrap;max-height:480px;overflow:auto">{}</pre>',
                           "\n".join(obj.diff()) or "Farq yo‘q")

    @admin.action(description="Tanlangan versiyani tiklash")
    def restore_version(self, request, qs):
        for v in qs:
            v.restore()
        messages.success(request, f"{qs.count()} ta versiya tiklandi (oldingi holat ham versiya sifatida saqlandi).")


@admin.register(BackupLog)
class BackupLogAdmin(ReadOnly):
    list_display = ("created_at", "kind", "ok", "size_mb", "message", "download")

    @admin.display(description="Hajmi (MB)")
    def size_mb(self, obj):
        return round(obj.size / 1048576, 2)

    @admin.display(description="Yuklab olish")
    def download(self, obj):
        if obj.ok and obj.file:
            return format_html('<a href="{}">⬇ yuklab olish</a>', reverse("panel_backup_download", args=[obj.pk]))
        return "—"


@admin.register(PageView)
class PageViewAdmin(ReadOnly):
    list_display = ("created_at", "path", "lang", "device")
    list_filter = ("lang", "device")
    search_fields = ("path",)

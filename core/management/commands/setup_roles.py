from django.apps import apps
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

CONTENT = {"project", "article", "category", "tag", "page", "pageblock", "mediafile"}
BUSINESS = {"service", "certificate", "menuitem", "timelineitem", "sitesettings", "customer", "order",
            "followup", "notification"}
READONLY = {"pageview", "backuplog", "contentversion"}


class Command(BaseCommand):
    help = "Rollarni yaratadi: Super Admin, Admin, Editor, Viewer"

    def perms(self, models, actions):
        codes = [f"{a}_{m}" for m in models for a in actions]
        return Permission.objects.filter(content_type__app_label="core", codename__in=codes)

    def handle(self, *args, **o):
        everything = {m._meta.model_name for m in apps.get_app_config("core").get_models()}
        roles = {
            "Viewer": self.perms(everything, ["view"]),
            "Editor": self.perms(CONTENT, ["add", "change", "view"]),
            "Admin": self.perms(CONTENT | BUSINESS, ["add", "change", "delete", "view"]) | self.perms(READONLY, ["view"]),
            "Super Admin": Permission.objects.filter(content_type__app_label__in=["core", "auth", "admin", "otp_totp"]),
        }
        for name, perms in roles.items():
            g, _ = Group.objects.get_or_create(name=name)
            g.permissions.set(perms)
            self.stdout.write(f"{name}: {perms.count()} ta ruxsat")
        self.stdout.write("Foydalanuvchini admin'da 'staff' qilib, kerakli guruhga qo'shing.")

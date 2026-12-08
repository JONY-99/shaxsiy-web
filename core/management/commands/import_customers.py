import csv

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand
from django.core.validators import validate_email

from core.models import Customer
from core.utils import find_customer


class Command(BaseCommand):
    help = "Mijozlarni CSV dan import: ustunlar name,phone,telegram,email,notes. Dublikatlar o'tkazib yuboriladi."

    def add_arguments(self, parser):
        parser.add_argument("csvfile")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **o):
        added = dup = bad = 0
        with open(o["csvfile"], encoding="utf-8-sig", newline="") as f:
            for i, r in enumerate(csv.DictReader(f), start=2):
                name = (r.get("name") or "").strip()
                email = (r.get("email") or "").strip()
                phone, tg = (r.get("phone") or "").strip(), (r.get("telegram") or "").strip()
                try:
                    if not name or not (phone or tg or email):
                        raise ValidationError("bo'sh")
                    if email:
                        validate_email(email)
                except ValidationError:
                    bad += 1
                    self.stderr.write(f"Qator {i}: noto'g'ri ma'lumot")
                    continue
                if find_customer(phone, tg, email):
                    dup += 1
                    continue
                if not o["dry_run"]:
                    Customer.objects.create(name=name, phone=phone, telegram=tg, email=email,
                                            notes=(r.get("notes") or "").strip())
                added += 1
        self.stdout.write(f"Qo'shildi: {added}, dublikat: {dup}, xato: {bad}" + (" (dry-run)" if o["dry_run"] else ""))

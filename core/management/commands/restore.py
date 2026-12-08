import shutil
import tempfile
import zipfile
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Backup zip'dan tiklash: python manage.py restore backups/backup_XXXX.zip --yes"

    def add_arguments(self, parser):
        parser.add_argument("zipfile")
        parser.add_argument("--yes", action="store_true", help="Tasdiqlash (mavjud ma'lumotlar ustiga yoziladi)")

    def handle(self, *args, **o):
        if not o["yes"]:
            raise CommandError("Mavjud ma'lumotlar ustiga yoziladi. Davom etish uchun --yes qo'shing.")
        src = Path(o["zipfile"])
        if not src.exists():
            raise CommandError("Fayl topilmadi")
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(src) as z:
            z.extractall(tmp)
            call_command("loaddata", str(Path(tmp) / "db.json"))
            media_src = Path(tmp) / "media"
            if media_src.exists():
                shutil.copytree(media_src, settings.MEDIA_ROOT, dirs_exist_ok=True)
        self.stdout.write(self.style.SUCCESS("Tiklandi."))

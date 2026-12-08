import io
import shutil
import zipfile
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

from core.models import BackupLog
from core.utils import notify, telegram_async


class Command(BaseCommand):
    help = "Database (JSON) va media fayllarning zip backup'ini oladi."

    def add_arguments(self, parser):
        parser.add_argument("--kind", default="auto")

    def handle(self, *args, **o):
        kind = o["kind"]
        try:
            out = Path(settings.BACKUP_DIR)
            out.mkdir(exist_ok=True)
            path = out / f"backup_{datetime.now():%Y%m%d_%H%M%S}.zip"
            buf = io.StringIO()
            call_command("dumpdata", "--natural-foreign", "--natural-primary", "--indent", "1",
                         "-e", "contenttypes", "-e", "auth.permission", "-e", "sessions",
                         "-e", "admin.logentry", stdout=buf)
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("db.json", buf.getvalue())
                media = Path(settings.MEDIA_ROOT)
                if media.exists():
                    for f in media.rglob("*"):
                        if f.is_file():
                            z.write(f, "media/" + f.relative_to(media).as_posix())
            msg = "OK"
            if settings.BACKUP_COPY_DIR:
                copy_dir = Path(settings.BACKUP_COPY_DIR)
                copy_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, copy_dir / path.name)
                msg = "OK + tashqi nusxa"
            BackupLog.objects.create(kind=kind, ok=True, file=str(path), size=path.stat().st_size, message=msg)
            self.stdout.write(self.style.SUCCESS(f"Backup: {path}"))
        except Exception as e:
            BackupLog.objects.create(kind=kind, ok=False, message=str(e)[:290])
            notify("backup", "Backup muvaffaqiyatsiz tugadi")
            telegram_async("⚠️ Backup muvaffaqiyatsiz tugadi: " + str(e)[:200])
            raise

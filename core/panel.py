import json
import shutil
from datetime import timedelta
from functools import wraps
from pathlib import Path

from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.db import connection
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import (STAGES, Article, BackupLog, Certificate, Customer, FollowUp, Notification, Order,
                     Page, PageView, Project)
from .utils import notify


def panel(perm=None):
    def deco(fn):
        @wraps(fn)
        def wrapper(request, *a, **k):
            if perm and not request.user.has_perm(perm):
                raise PermissionDenied
            return fn(request, *a, **k)
        return staff_member_required(wrapper)
    return deco


def pctx(request, title, **kw):
    return {**admin.site.each_context(request), "title": title, **kw}


def admin_url(obj):
    m = obj._meta
    return reverse(f"admin:{m.app_label}_{m.model_name}_change", args=[obj.pk])


# ------------------------------------------------------------------ Kanban
@panel("core.change_order")
def kanban(request):
    orders = Order.objects.select_related("customer", "service")
    cols = [{"key": k, "label": l, "orders": [o for o in orders if o.stage == k]} for k, l in STAGES]
    return render(request, "panel/kanban.html", pctx(request, "Sales Pipeline — Kanban", cols=cols))


@panel("core.change_order")
@require_POST
def kanban_move(request):
    try:
        data = json.loads(request.body)
        stage = data["stage"]
        if stage not in dict(STAGES):
            raise ValueError
        o = Order.objects.get(pk=int(data["id"]))
    except Exception:
        return JsonResponse({"ok": False}, status=400)
    o.stage = stage
    o.save(update_fields=["stage", "updated_at"])
    if o.customer:
        o.customer.last_contact = timezone.now()
        o.customer.save()
    return JsonResponse({"ok": True})


# ------------------------------------------------------------------ Global search
@panel()
def search(request):
    q = request.GET.get("q", "").strip()
    groups = []
    if len(q) >= 2:
        def add(label, qs, text):
            rows = [(text(o), admin_url(o)) for o in qs[:15]]
            if rows:
                groups.append((label, rows))
        add("Loyihalar", Project.objects.filter(Q(title_uz__icontains=q) | Q(title_en__icontains=q) | Q(tech__icontains=q)), str)
        add("Buyurtmalar", Order.objects.filter(Q(message__icontains=q) | Q(customer__name__icontains=q) | Q(customer__phone__icontains=q)), lambda o: f"{o} — {o.get_stage_display()}")
        add("Mijozlar", Customer.objects.filter(Q(name__icontains=q) | Q(phone__icontains=q) | Q(telegram__icontains=q) | Q(email__icontains=q)), str)
        add("Sertifikatlar", Certificate.objects.filter(Q(title_uz__icontains=q) | Q(issuer__icontains=q)), str)
        add("Maqolalar", Article.objects.filter(Q(title_uz__icontains=q) | Q(title_en__icontains=q) | Q(title_ru__icontains=q)), str)
        add("Sahifalar", Page.objects.filter(Q(title_uz__icontains=q) | Q(slug__icontains=q)), str)
    return render(request, "panel/search.html", pctx(request, "Global qidiruv", q=q, groups=groups))


# ------------------------------------------------------------------ Analytics
@panel("core.view_pageview")
def analytics(request):
    now = timezone.now()
    periods = []
    for label, days in (("Bugun", 1), ("Hafta", 7), ("Oy", 30)):
        since = now - timedelta(days=days)
        qs = PageView.objects.filter(created_at__gte=since)
        uniq = qs.values("visitor").distinct().count()
        orders = Order.objects.filter(created_at__gte=since).count()
        periods.append({"label": label, "views": qs.count(), "uniq": uniq, "orders": orders,
                        "conv": round(orders / uniq * 100, 1) if uniq else None})
    since = now - timedelta(days=30)
    qs = PageView.objects.filter(created_at__gte=since)
    daily = list(qs.annotate(d=TruncDate("created_at")).values("d").annotate(n=Count("id")).order_by("d"))
    top = max([x["n"] for x in daily], default=1)
    for x in daily:
        x["w"] = int(x["n"] / top * 100)
    ctx = pctx(
        request, "Analytics (oxirgi 30 kun)", periods=periods, daily=daily,
        top_pages=qs.values("path").annotate(n=Count("id")).order_by("-n")[:10],
        top_projects=qs.filter(path__contains="/projects/").values("path").annotate(n=Count("id")).order_by("-n")[:10],
        langs=qs.exclude(lang="").values("lang").annotate(n=Count("id")).order_by("-n"),
        devices=qs.values("device").annotate(n=Count("id")).order_by("-n"),
        articles=Article.objects.filter(views__gt=0).order_by("-views")[:10],
        has_data=qs.exists())
    return render(request, "panel/analytics.html", ctx)


# ------------------------------------------------------------------ System health
@panel()
def health(request):
    checks = []

    def add(name, ok, info):
        checks.append({"name": name, "ok": ok, "info": info})
        return ok

    try:
        connection.ensure_connection()
        add("Database ulanishi", True, connection.vendor)
    except Exception as e:
        add("Database ulanishi", False, str(e)[:120])
    add("Backend API", True, "Django ishlayapti")
    du = shutil.disk_usage(settings.BASE_DIR)
    pct = round(du.used / du.total * 100)
    add("Disk xotirasi", pct < 90, f"{pct}% band, {du.free // 2**30} GB bo‘sh")
    media = Path(settings.MEDIA_ROOT)
    msize = sum(f.stat().st_size for f in media.rglob("*") if f.is_file()) if media.exists() else 0
    add("Media storage", media.exists(), f"{round(msize / 1048576, 1)} MB")
    last = BackupLog.objects.filter(ok=True).first()
    fresh = bool(last) and last.created_at > timezone.now() - timedelta(days=2)
    add("Oxirgi backup", fresh, f"{last.created_at:%d.%m.%Y %H:%M}" if last else "hali olinmagan")
    add("Telegram bot", bool(settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_ADMIN_CHAT_ID),
        "sozlangan" if settings.TELEGRAM_BOT_TOKEN else ".env da TELEGRAM_BOT_TOKEN yo‘q")
    log = Path(settings.BASE_DIR) / "logs" / "errors.log"
    tail = log.read_text(encoding="utf-8", errors="ignore").splitlines()[-25:] if log.exists() else []
    add("Xatoliklar jurnali", not tail, f"{len(tail)} ta yozuv" if tail else "toza")
    for c in checks:
        if not c["ok"] and c["name"] in ("Database ulanishi", "Disk xotirasi", "Oxirgi backup"):
            text = f"Tizim muammosi: {c['name']} — {c['info']}"
            if not Notification.objects.filter(text=text, is_read=False).exists():
                notify("health", text)
    return render(request, "panel/health.html", pctx(request, "System Health", checks=checks, tail=tail))


# ------------------------------------------------------------------ Backup
@panel("core.view_backuplog")
@require_POST
def backup_run(request):
    call_command("backup", kind="manual")
    messages.info(request, "Backup bajarildi — natijani ro‘yxatdan ko‘ring.")
    return redirect("admin:core_backuplog_changelist")


@panel("core.view_backuplog")
def backup_download(request, pk):
    b = get_object_or_404(BackupLog, pk=pk, ok=True)
    p = Path(b.file).resolve()
    if not p.exists() or Path(settings.BACKUP_DIR).resolve() not in p.parents:
        raise Http404
    return FileResponse(open(p, "rb"), as_attachment=True, filename=p.name)

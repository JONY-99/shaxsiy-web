from django.core import serializers
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import ContentVersion, Customer, Order
from .utils import notify, telegram_async

VERSIONED = ("core.article", "core.page", "core.project")
KEEP_VERSIONS = 30


@receiver(pre_save)
def snapshot_before_save(sender, instance, raw=False, **kw):
    label = sender._meta.label_lower
    if raw or label not in VERSIONED or not instance.pk:
        return
    old = sender.objects.filter(pk=instance.pk).first()
    if not old:
        return
    ContentVersion.objects.create(model_label=label, object_id=old.pk,
                                  snapshot=serializers.serialize("json", [old], indent=1))
    ids = list(ContentVersion.objects.filter(model_label=label, object_id=old.pk)
               .values_list("pk", flat=True)[KEEP_VERSIONS:])
    if ids:
        ContentVersion.objects.filter(pk__in=ids).delete()


@receiver(post_save, sender=Customer)
def customer_created(sender, instance, created, raw=False, **kw):
    if created and not raw:
        notify("customer", f"Yangi mijoz: {instance.name}")


@receiver(post_save, sender=Order)
def order_created(sender, instance, created, raw=False, **kw):
    if created and not raw:
        customer = instance.customer
        who = customer.name if customer else "—"
        svc = instance.service.title_uz if instance.service else "xizmat tanlanmagan"
        notify("order", f"Yangi buyurtma: {who} ({svc})")
        telegram_async("\n".join([
            f"🆕 Yangi buyurtma #{instance.pk}",
            f"Ism: {who}",
            f"Telefon: {customer.phone or 'ko‘rsatilmagan' if customer else 'ko‘rsatilmagan'}",
            f"Telegram: @{customer.telegram.lstrip('@')}" if customer and customer.telegram else "Telegram: ko‘rsatilmagan",
            f"Email: {customer.email or 'ko‘rsatilmagan' if customer else 'ko‘rsatilmagan'}",
            f"Xizmat: {svc}",
            f"Til: {instance.lang}",
            f"Xabar: {instance.message or 'ko‘rsatilmagan'}",
        ]))

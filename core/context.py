from django.utils import timezone


def admin_extras(request):
    if not request.path.startswith("/admin") or not getattr(request.user, "is_staff", False):
        return {}
    from .models import FollowUp, Notification
    return {
        "unread_notifications": Notification.objects.filter(is_read=False).count(),
        "due_followups": FollowUp.objects.filter(done=False, due_at__lte=timezone.now()).count(),
    }

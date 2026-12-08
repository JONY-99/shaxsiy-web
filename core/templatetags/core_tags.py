from django import template

from core.i18n import UI

register = template.Library()


@register.simple_tag(takes_context=True)
def ui(context, key):
    return UI.get(key, {}).get(context.get("lang", "uz"), key)


@register.simple_tag(takes_context=True)
def tr(context, obj, name):
    return obj.tr(name, context.get("lang", "uz")) if obj else ""


@register.filter
def media(m):
    try:
        return m.file.url if m else ""
    except Exception:
        return ""


@register.filter
def lines(s):
    return [x.strip() for x in (s or "").splitlines() if x.strip()]


@register.filter
def items(s):
    return [x.strip() for x in (s or "").split(",") if x.strip()]


@register.filter
def initials(s):
    return "".join(w[0] for w in (s or "").split()[:2]).upper()

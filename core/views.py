from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import F
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.html import escape

from .i18n import UI
from .models import (LANGS, Article, Category, Certificate, MenuItem, Page, Project, Service,
                     SiteSettings, Tag, TimelineItem)
from .utils import abs_url

MODELS = {"article": Article, "project": Project, "page": Page}


def ui(lang, key):
    return UI[key][lang]


def build_menu(lang):
    items = MenuItem.objects.filter(visible=True, parent=None).prefetch_related("children")
    if not items:
        keys = [("nav_about", "#about"), ("nav_services", "#services"), ("nav_projects", "#projects"),
                ("nav_certs", "#certs"), ("nav_blog", "blog/"), ("nav_contact", "#contact")]
        out = [{"title": ui(lang, k), "url": f"/{lang}/{u}", "children": []} for k, u in keys]
        for p in Page.objects.live().filter(show_in_menu=True):
            out.insert(-1, {"title": p.tr("title", lang), "url": f"/{lang}/p/{p.slug}/", "children": []})
        return out
    return [{"title": i.tr("title", lang), "url": i.url.replace("{lang}", lang),
             "children": [{"title": c.tr("title", lang), "url": c.url.replace("{lang}", lang)}
                          for c in i.children.all() if c.visible]} for i in items]


def seo_for(request, lang, obj=None, title="", desc="", preview=False):
    ss = SiteSettings.get()
    path = request.path
    alts = []
    if not preview and path[1:3] in LANGS:
        alts = [(l, abs_url("/" + l + path[3:])) for l in LANGS]
    img = ""
    og = (getattr(obj, "og_image", None) or getattr(obj, "cover", None)) if obj else None
    og = og or ss.default_og_image
    if og:
        img = abs_url(og.file.url)
    robots = "noindex,nofollow" if (preview or (obj is not None and getattr(obj, "noindex", False))) else "index,follow"
    return {
        "title": (obj.tr("meta_title", lang) if obj else "") or title or ss.site_name,
        "description": (obj.tr("meta_description", lang) if obj else "") or desc or ss.tr("hero", lang)[:160],
        "keywords": getattr(obj, "keywords", "") if obj else "",
        "canonical": (getattr(obj, "canonical_url", "") if obj else "") or abs_url(path),
        "alternates": alts, "image": img, "robots": robots,
    }


def base_ctx(request, lang, seo, preview=False):
    path = request.path
    langs = [(l, "/" + l + path[3:]) for l in LANGS] if (not preview and path[1:3] in LANGS) else \
            [(l, f"?lang={l}") for l in LANGS]
    return {"lang": lang, "ss": SiteSettings.get(), "menu": build_menu(lang), "langs": langs,
            "seo": seo, "preview": preview, "track": not preview}


def root(request):
    pref = request.META.get("HTTP_ACCEPT_LANGUAGE", "uz")[:2].lower()
    return redirect(f"/{pref if pref in LANGS else 'uz'}/")


def home(request, lang):
    ss = SiteSettings.get()
    projects = Project.objects.live().filter(featured=True)
    certs = Certificate.objects.live()
    articles = Article.objects.live().select_related("cover")[:3]
    ctx = base_ctx(request, lang, seo_for(request, lang, title=f"{ss.full_name} — {ss.tr('role', lang)}"))
    ctx.update(services=Service.objects.live(), projects=projects, certs=certs, articles=articles,
               timeline=TimelineItem.objects.all(), posts_count=Article.objects.live().count())
    return render(request, "core/home.html", ctx)


def blog_list(request, lang):
    qs = Article.objects.live().select_related("cover", "category")
    cat, tag = request.GET.get("cat"), request.GET.get("tag")
    if cat:
        qs = qs.filter(category__slug=cat)
    if tag:
        qs = qs.filter(tags__slug=tag)
    page = Paginator(qs, 9).get_page(request.GET.get("page"))
    ctx = base_ctx(request, lang, seo_for(request, lang, title=ui(lang, "nav_blog"), desc=ui(lang, "blog_sub")))
    ctx.update(page=page, cats=Category.objects.all(), cat=cat, tag=tag)
    return render(request, "core/blog_list.html", ctx)


def _article(request, lang, obj, preview):
    if not preview:
        Article.objects.filter(pk=obj.pk).update(views=F("views") + 1)
    ctx = base_ctx(request, lang, seo_for(request, lang, obj, preview=preview), preview)
    ctx.update(a=obj, related=Article.objects.live().exclude(pk=obj.pk)[:3])
    return render(request, "core/article_detail.html", ctx)


def _project(request, lang, obj, preview):
    if not preview:
        Project.objects.filter(pk=obj.pk).update(views=F("views") + 1)
    ctx = base_ctx(request, lang, seo_for(request, lang, obj, preview=preview), preview)
    ctx.update(p=obj)
    return render(request, "core/project_detail.html", ctx)


def _page(request, lang, obj, preview):
    ctx = base_ctx(request, lang, seo_for(request, lang, obj, preview=preview), preview)
    ctx.update(pg=obj, blocks=obj.blocks.select_related("image"))
    return render(request, "core/page_detail.html", ctx)


def article_detail(request, lang, slug):
    return _article(request, lang, get_object_or_404(Article.objects.live(), slug=slug), False)


def project_detail(request, lang, slug):
    return _project(request, lang, get_object_or_404(Project.objects.live(), slug=slug), False)


def page_detail(request, lang, slug):
    return _page(request, lang, get_object_or_404(Page.objects.live(), slug=slug), False)


@staff_member_required
def preview(request, kind, slug):
    model = MODELS.get(kind)
    if not model:
        raise Http404
    obj = get_object_or_404(model, slug=slug)
    lang = request.GET.get("lang", "uz")
    lang = lang if lang in LANGS else "uz"
    return {"article": _article, "project": _project, "page": _page}[kind](request, lang, obj, True)


def robots(request):
    return HttpResponse(f"User-agent: *\nDisallow: /admin/\nDisallow: /panel/\nDisallow: /preview/\n"
                        f"Sitemap: {abs_url('/sitemap.xml')}\n", content_type="text/plain")


def sitemap(request):
    def entry(suffix):
        urls = {l: escape(abs_url("/" + l + suffix)) for l in LANGS}
        links = "".join('<xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (l, urls[l]) for l in LANGS)
        return "".join("<url><loc>%s</loc>%s</url>" % (urls[l], links) for l in LANGS)

    body = entry("/") + entry("/blog/")
    body += "".join(entry(f"/blog/{a.slug}/") for a in Article.objects.live().filter(noindex=False))
    body += "".join(entry(f"/projects/{p.slug}/") for p in Project.objects.live().filter(noindex=False))
    body += "".join(entry(f"/p/{p.slug}/") for p in Page.objects.live().filter(noindex=False))
    xml = ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
           f'xmlns:xhtml="http://www.w3.org/1999/xhtml">{body}</urlset>')
    return HttpResponse(xml, content_type="application/xml")
